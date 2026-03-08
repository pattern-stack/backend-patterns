# Mypy Plugin Gap Analysis — Implementation Worklist

**Date:** 2026-03-08
**Plugin location:** `pattern_stack/mypy_plugin/`
**Tests:** `pattern_stack/__tests__/mypy_plugin/`
**Current state:** 55 passing, 4 skipped (known limitations), typecheck passes on 214 files

---

## Architecture Context

The mypy plugin transforms `Field()` declarations into proper types for IDE/type checker support.

**Pipeline:**
```
Field(int, default=0)  →  transformer.py (extracts type)  →  init_hook.py (builds __init__)
                                                            →  attribute_hook.py (class vs instance access)
                                                            →  validators.py (error detection)
```

**Root cause of biggest gap:** Transformer converts `Field(int, default=0)` to just the type `int`. Init_hook only sees `int` — can't tell if original Field had a default. Fix requires storing metadata during transformation.

---

## Priority 1: Breaking Issues (false errors on valid code)

### Gap 1: `default=` not recognized in `__init__` signatures

**File:** `pattern_stack/mypy_plugin/init_hook.py:191-221`
**Method:** `_is_required_field()`

**Problem:** Only checks type nullability (Union with None). Ignores `default=` argument entirely.

```python
# This is valid at runtime but mypy reports error:
class Product(CatalogPattern):
    status = Field(str, default="draft", required=True)

Product(name="Widget", sku="P001")  # mypy error: missing 'status'
```

**Affected patterns and fields:**
- CatalogPattern: `stock_quantity`, `reserved_quantity`, `minimum_stock`, `tags`, `version` (5 fields)
- ActorPattern: `profile_data`, `integration_metadata`, `activity_count` (3 fields)
- RelationalPattern: `relationship_metadata`, `is_active`, `started_at` (3 fields)
- CategoricalPattern: `is_active`, `sort_order` (2 fields)

**Fix approach:**
1. In `transformer.py` `_process_assignment()`: After extracting type, also check if Field() call has `default=` argument. Store this info in the Var's metadata (e.g., via `var.type` annotation or a side dict).
2. In `init_hook.py` `_is_required_field()`: Check stored metadata. If `has_default=True`, return `False` (field is optional).
3. In `init_hook.py` `_build_arguments()`: For optional fields with defaults, create `Argument` with `ARG_OPT` kind.

**Key code to modify:**

`transformer.py` — add to `_process_assignment()` after type extraction:
```python
# Check for default= argument
has_default = self._has_arg(call, "default") or self._has_arg(call, "server_default")
# Store in symbol table for init_hook to read
# Option A: Use Var.info dict
# Option B: Class-level dict stored on TypeInfo
```

`init_hook.py` — update `_is_required_field()`:
```python
def _is_required_field(self, field_name: str, var: Var) -> bool:
    # Check if type contains None (existing logic)
    # NEW: Also check if Field had default= argument
    # If has_default → return False (optional)
```

### Gap 2: Callable defaults ignored (same root cause as #1)

`Field(list, default=list)` and `Field(dict, default=dict)` — same fix as Gap 1. The `_has_arg(call, "default")` check covers both value defaults and callable defaults.

### Gap 3: Literal types resolve to `Any`

**File:** `pattern_stack/mypy_plugin/transformer.py:337`
**Method:** `_resolve_generic_type()`

**Problem:** Returns `AnyType` for Literal types instead of proper `LiteralType`.

```python
# Plugin returns Any for this:
severity = Field(Literal["low", "medium", "high"], required=True)
```

**Fix approach:**
In `_resolve_generic_type()`, add special handling before the Any fallback:
```python
# Check if base is Literal
if isinstance(base, NameExpr) and base.fullname == "typing.Literal":
    # Extract literal values from index expression
    # Build LiteralType from mypy.types
    ...
```

Or alternatively, if the generic resolution pipeline already identifies the base as a `RefExpr` pointing to `typing.Literal`, intercept there and construct the proper `UnionType` of `LiteralType` instances.

### Gap 4: Missing pattern types in `PATTERN_BASE_CLASSES`

**File:** `pattern_stack/mypy_plugin/plugin.py:23-32`

**Problem:** `HierarchicalPattern` (and potentially `TemporalPattern`) not listed.

**Fix:** Add missing patterns to the frozenset. Check which pattern classes exist:
```bash
grep -rn "class.*Pattern.*BasePattern" pattern_stack/atoms/patterns/
```

Add any found to:
```python
PATTERN_BASE_CLASSES: frozenset[str] = frozenset({
    "BasePattern",
    "CatalogPattern",
    "ActorPattern",
    "EventPattern",
    "CategoricalPattern",
    "RelationalPattern",
    "HierarchicalPattern",  # ADD
    # "TemporalPattern",    # ADD if exists
})
```

---

## Priority 2: Type Accuracy

### Gap 5: Nested generics fail

**File:** `pattern_stack/mypy_plugin/transformer.py:316-381`
**Method:** `_resolve_generic_type()`

**Problem:** `dict[str, list[int]]` may resolve to `dict[str, Any]` or fail entirely. The generic type resolver doesn't recurse for nested type arguments.

**Fix:** Make `_resolve_type_expr()` recursive — when resolving generic args, call back into the same resolution pipeline for each arg.

### Gap 6: 4 skipped tests need unskipping

**File:** `pattern_stack/__tests__/mypy_plugin/test_inheritance_edge_cases.py`
- Line 319: Union types with `|` syntax
- Line 379: Literal types in Field
- Lines 450, 519: Dict/List generic types

**Fix:** After fixing Gaps 3 and 5, unskip these tests and verify they pass.

### Gap 7: `bytes` type not in TYPE_QUALNAMES

**File:** `pattern_stack/mypy_plugin/transformer.py:43-54`

**Problem:** `Field(bytes)` → Any because `bytes` not in the type mapping.

**Fix:** Add `"builtins.bytes": "builtins.bytes"` to TYPE_QUALNAMES dict.

---

## Priority 3: Validation & Polish

### Gap 8: No warning for `required=True` + `default=`

**File:** `pattern_stack/mypy_plugin/validators.py:99`

Confusing semantics: `required=True` means non-nullable, but `default=` means optional in __init__. Should emit a note/warning.

### Gap 9: Aliased imports unreliable

**File:** `pattern_stack/mypy_plugin/transformer.py:200-262`

`from decimal import Decimal as Dec` then `Field(Dec)` may fail to resolve. Need better `fullname` resolution via mypy's symbol table lookup.

### Gap 10: 27 `type: ignore` suppressions in patterns code

Locations:
- `atoms/patterns/event_services.py` (7)
- `atoms/patterns/services/polymorphic.py` (7)
- `atoms/patterns/services/base.py` (9)
- `atoms/patterns/context.py` (1)
- `atoms/patterns/base.py` (1)
- `atoms/patterns/decorators.py` (1)

Audit each — some may be fixable with better plugin support or type stubs.

### Gap 11: Indirect inheritance silently skipped

**File:** `pattern_stack/mypy_plugin/plugin.py:70-80`

`try/except KeyError, AssertionError` for indirect inheritance — silently skips. Add logging so failures are visible.

### Gap 12: Test coverage at 41%

Below 80% threshold. Add tests after completing the fixes above.

---

## Implementation Status (2026-03-08)

### Completed (Phase 1 PR)

| Gap | Description | Resolution |
|-----|-------------|------------|
| **Gap 1+2** | `default=`/`server_default=` not recognized in `__init__` | Fixed — transformer stores default metadata on `TypeInfo.metadata["pattern_stack"]`, init_hook reads it via `_field_has_default()` |
| **Gap 3** | Literal types resolve to `Any` | Fixed — added `_resolve_literal_type()` with `LiteralType` construction. Note: mypy still emits `var-annotated` without explicit type annotation due to `@dataclass_transform` interaction |
| **Gap 4** | Missing pattern types in `PATTERN_BASE_CLASSES` | N/A — `HierarchicalPattern`/`TemporalPattern` don't exist yet; add when created |
| **Gap 5** | Nested generics fail | Already worked — recursive `IndexExpr` handling was in place |
| **Gap 7** | `bytes` type not in TYPE_QUALNAMES | Fixed — added `"bytes": "builtins.bytes"` |
| **Gap 8** | No warning for `required=True` + `default=` | Deferred — mypy plugin API only exposes `fail()`, no `note()`/`warn()` |

### Remaining (Phase 2)

| Gap | Description | Notes |
|-----|-------------|-------|
| **Gap 6** | 4 skipped tests need unskipping | Union `\|` syntax and Literal tests skip due to upstream mypy `arg-type` errors on Field() signature, not plugin logic. Requires Field() runtime signature to accept `typing.Literal` and union forms |
| **Gap 9** | Aliased imports unreliable | `from decimal import Decimal as Dec` then `Field(Dec)` may fail. Need better `fullname` resolution via symbol table |
| **Gap 10** | 27 `type: ignore` suppressions in patterns code | Audit each — some may be fixable with better plugin support or stubs |
| **Gap 11** | Indirect inheritance silently skipped | `try/except` in `plugin.py:70-80` catches `KeyError`/`AssertionError` silently. Could add `logging.debug()` |
| **Gap 12** | Test coverage at 41% | Below 80% threshold. Add tests for new `_resolve_literal_type`, `_has_default`, `_store_field_default`, `_field_has_default` |

### Key Discovery: `@dataclass_transform` Interaction

The `BasePattern` class uses `@dataclass_transform(field_specifiers=(Field,))`. This means mypy's built-in dataclass_transform support handles basic type inference (e.g., `Field(str)` → `str`). Our plugin augments this with:
- Literal type resolution
- `default=` metadata for __init__ optionality
- Class-level `InstrumentedAttribute[T]` access
- Field validation errors

The `var-annotated` errors on Literal fields come from dataclass_transform not understanding `Literal[...]` as a type argument. A future fix could involve updating the runtime `Field()` signature to accept `type[T] | typing._SpecialForm`.

## Testing Strategy

After each fix:
```bash
# Run plugin tests
python -m pytest pattern_stack/__tests__/mypy_plugin/ -v

# Run full typecheck
make typecheck

# Run full CI
make ci
```

## Key Files

1. `pattern_stack/mypy_plugin/transformer.py` — Field type extraction (the core)
2. `pattern_stack/mypy_plugin/init_hook.py` — __init__ signature generation
3. `pattern_stack/mypy_plugin/plugin.py` — Hook registration and pattern class list
4. `pattern_stack/atoms/patterns/fields.py` — Runtime Field implementation (truth source)
5. `pattern_stack/atoms/patterns/base.py` — How BasePattern processes Fields in `__init_subclass__`
