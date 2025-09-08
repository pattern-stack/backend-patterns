"""Rule definitions and configurations for the atomic linter."""

from dataclasses import dataclass
from typing import ClassVar


@dataclass
class LintRule:
    """Definition of a linting rule."""

    name: str
    description: str
    severity: str  # "error" or "warning"
    enabled: bool = True


class AtomicLinterRules:
    """Collection of all linting rules for atomic architecture."""

    RULES: ClassVar[dict[str, LintRule]] = {
        "layer_hierarchy": LintRule(
            name="layer_hierarchy",
            description="Enforce that dependencies only flow downward in the layer hierarchy",
            severity="error",
        ),
        "cross_feature_import": LintRule(
            name="cross_feature_import",
            description="Prevent direct imports between different features",
            severity="error",
        ),
        "model_method": LintRule(
            name="model_method",
            description="Ensure models only contain properties and allowed special methods",
            severity="warning",
        ),
        "business_logic_in_model": LintRule(
            name="business_logic_in_model",
            description="Detect business logic in model methods",
            severity="error",
        ),
        "permission_in_service": LintRule(
            name="permission_in_service",
            description="Detect permission/authorization checks in service layer",
            severity="error",
        ),
        "pattern_inheritance": LintRule(
            name="pattern_inheritance",
            description="Ensure pattern classes properly inherit from base patterns",
            severity="warning",
        ),
        "parse_error": LintRule(
            name="parse_error", description="File could not be parsed", severity="error"
        ),
        "file_access_error": LintRule(
            name="file_access_error",
            description="File could not be accessed",
            severity="error",
        ),
        "unexpected_error": LintRule(
            name="unexpected_error",
            description="Unexpected error during analysis",
            severity="error",
        ),
    }

    @classmethod
    def get_rule(cls, rule_name: str) -> LintRule | None:
        """Get a rule by name."""
        return cls.RULES.get(rule_name)

    @classmethod
    def get_enabled_rules(cls) -> list[LintRule]:
        """Get all enabled rules."""
        return [rule for rule in cls.RULES.values() if rule.enabled]
