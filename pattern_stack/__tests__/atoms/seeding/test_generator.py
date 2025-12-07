"""Tests for seed schema generator module."""

from datetime import date, datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import UUID

from pattern_stack.atoms.seeding.generator import (
    FieldInfo,
    SeedSchemaInfo,
    _column_to_field_info,
    _python_type_to_str,
    _sqlalchemy_type_to_python,
    _table_name_to_class_name,
    _to_snake_case,
    generate_json_schema,
    generate_seed_spec_code,
    introspect_model,
)


class TestFieldInfo:
    """Tests for FieldInfo dataclass."""

    def test_field_info_defaults(self):
        """Test FieldInfo with default values."""
        info = FieldInfo(name="test_field", python_type=str)

        assert info.name == "test_field"
        assert info.python_type is str
        assert info.is_required is False
        assert info.is_reference is False
        assert info.reference_entity is None
        assert info.default is None
        assert info.description == ""

    def test_field_info_all_values(self):
        """Test FieldInfo with all values specified."""
        info = FieldInfo(
            name="account_id",
            python_type=UUID,
            is_required=True,
            is_reference=True,
            reference_entity="Account",
            default=None,
            description="Foreign key to accounts",
        )

        assert info.name == "account_id"
        assert info.python_type is UUID
        assert info.is_required is True
        assert info.is_reference is True
        assert info.reference_entity == "Account"
        assert info.description == "Foreign key to accounts"


class TestSeedSchemaInfo:
    """Tests for SeedSchemaInfo dataclass."""

    def test_seed_schema_info_defaults(self):
        """Test SeedSchemaInfo with default values."""
        info = SeedSchemaInfo(model_name="Transaction", entity_type="Transaction")

        assert info.model_name == "Transaction"
        assert info.entity_type == "Transaction"
        assert info.fields == []
        assert info.api_facade == ""
        assert info.create_method == "create"
        assert info.create_schema == ""

    def test_seed_schema_info_with_fields(self):
        """Test SeedSchemaInfo with fields."""
        field1 = FieldInfo(name="amount", python_type=Decimal, is_required=True)
        field2 = FieldInfo(name="description", python_type=str)

        info = SeedSchemaInfo(
            model_name="Transaction",
            entity_type="Transaction",
            fields=[field1, field2],
            api_facade="TransactionApi",
            create_schema="TransactionCreate",
        )

        assert len(info.fields) == 2
        assert info.fields[0].name == "amount"
        assert info.api_facade == "TransactionApi"


class TestTableNameToClassName:
    """Tests for _table_name_to_class_name function."""

    def test_simple_table_name(self):
        """Test simple table name conversion."""
        assert _table_name_to_class_name("users") == "User"

    def test_table_name_with_underscore(self):
        """Test table name with underscores."""
        assert _table_name_to_class_name("financial_accounts") == "FinancialAccount"

    def test_table_name_multiple_underscores(self):
        """Test table name with multiple underscores."""
        assert _table_name_to_class_name("user_payment_methods") == "UserPaymentMethod"

    def test_singular_table_name(self):
        """Test singular table name (no trailing s)."""
        assert _table_name_to_class_name("category") == "Category"

    def test_table_name_ending_in_es(self):
        """Test table name ending in 'es'."""
        # Note: this is a simple implementation, just strips 's'
        assert _table_name_to_class_name("statuses") == "Statuse"


class TestPythonTypeToStr:
    """Tests for _python_type_to_str function."""

    def test_str_type(self):
        """Test string type conversion."""
        assert _python_type_to_str(str) == "str"

    def test_int_type(self):
        """Test int type conversion."""
        assert _python_type_to_str(int) == "int"

    def test_bool_type(self):
        """Test bool type conversion."""
        assert _python_type_to_str(bool) == "bool"

    def test_float_type(self):
        """Test float type conversion."""
        assert _python_type_to_str(float) == "float"

    def test_decimal_type(self):
        """Test Decimal type conversion."""
        assert _python_type_to_str(Decimal) == "Decimal"

    def test_date_type(self):
        """Test date type conversion."""
        assert _python_type_to_str(date) == "date"

    def test_datetime_type(self):
        """Test datetime type conversion."""
        assert _python_type_to_str(datetime) == "datetime"

    def test_uuid_type(self):
        """Test UUID type conversion."""
        assert _python_type_to_str(UUID) == "UUID"

    def test_dict_type(self):
        """Test dict type conversion."""
        assert _python_type_to_str(dict) == "dict[str, Any]"

    def test_unknown_type(self):
        """Test unknown type defaults to Any."""
        assert _python_type_to_str(list) == "Any"


class TestToSnakeCase:
    """Tests for _to_snake_case function."""

    def test_simple_pascal_case(self):
        """Test simple PascalCase conversion."""
        assert _to_snake_case("Transaction") == "transaction"

    def test_multi_word_pascal_case(self):
        """Test multi-word PascalCase conversion."""
        assert _to_snake_case("FinancialAccount") == "financial_account"

    def test_with_acronym(self):
        """Test PascalCase with acronym-like sequences."""
        assert _to_snake_case("HTTPRequest") == "http_request"

    def test_already_lowercase(self):
        """Test already lowercase string."""
        assert _to_snake_case("transaction") == "transaction"


class TestSqlalchemyTypeToPython:
    """Tests for _sqlalchemy_type_to_python function."""

    def test_string_type(self):
        """Test String type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "String"
        assert _sqlalchemy_type_to_python(mock_type) is str

    def test_text_type(self):
        """Test Text type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "Text"
        assert _sqlalchemy_type_to_python(mock_type) is str

    def test_integer_type(self):
        """Test Integer type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "Integer"
        assert _sqlalchemy_type_to_python(mock_type) is int

    def test_biginteger_type(self):
        """Test BigInteger type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "BigInteger"
        assert _sqlalchemy_type_to_python(mock_type) is int

    def test_smallinteger_type(self):
        """Test SmallInteger type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "SmallInteger"
        assert _sqlalchemy_type_to_python(mock_type) is int

    def test_boolean_type(self):
        """Test Boolean type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "Boolean"
        assert _sqlalchemy_type_to_python(mock_type) is bool

    def test_numeric_type(self):
        """Test Numeric type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "Numeric"
        assert _sqlalchemy_type_to_python(mock_type) is Decimal

    def test_float_type(self):
        """Test Float type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "Float"
        assert _sqlalchemy_type_to_python(mock_type) is float

    def test_date_type(self):
        """Test Date type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "Date"
        assert _sqlalchemy_type_to_python(mock_type) is date

    def test_datetime_type(self):
        """Test DateTime type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "DateTime"
        assert _sqlalchemy_type_to_python(mock_type) is datetime

    def test_uuid_type(self):
        """Test UUID type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "UUID"
        assert _sqlalchemy_type_to_python(mock_type) is UUID

    def test_json_type(self):
        """Test JSON type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "JSON"
        assert _sqlalchemy_type_to_python(mock_type) is dict

    def test_jsonb_type(self):
        """Test JSONB type mapping."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "JSONB"
        assert _sqlalchemy_type_to_python(mock_type) is dict

    def test_unknown_type(self):
        """Test unknown type defaults to str."""
        mock_type = MagicMock()
        mock_type.__class__.__name__ = "UnknownType"
        assert _sqlalchemy_type_to_python(mock_type) is str


class TestColumnToFieldInfo:
    """Tests for _column_to_field_info function."""

    def test_simple_string_column(self):
        """Test simple string column conversion."""
        column = MagicMock()
        column.name = "name"
        column.type.__class__.__name__ = "String"
        column.foreign_keys = set()
        column.nullable = True
        column.default = None

        result = _column_to_field_info(column)

        assert result is not None
        assert result.name == "name"
        assert result.python_type is str
        assert result.is_required is False
        assert result.is_reference is False

    def test_required_column(self):
        """Test required (not nullable, no default) column."""
        column = MagicMock()
        column.name = "amount"
        column.type.__class__.__name__ = "Numeric"
        column.foreign_keys = set()
        column.nullable = False
        column.default = None

        result = _column_to_field_info(column)

        assert result is not None
        assert result.is_required is True

    def test_column_with_default(self):
        """Test column with scalar default value."""
        column = MagicMock()
        column.name = "status"
        column.type.__class__.__name__ = "String"
        column.foreign_keys = set()
        column.nullable = False
        column.default = MagicMock()
        column.default.is_scalar = True
        column.default.arg = "pending"

        result = _column_to_field_info(column)

        assert result is not None
        assert result.default == "pending"
        assert result.is_required is False  # has default

    def test_column_with_callable_default(self):
        """Test column with callable default."""
        column = MagicMock()
        column.name = "code"
        column.type.__class__.__name__ = "String"
        column.foreign_keys = set()
        column.nullable = True
        column.default = MagicMock()
        column.default.is_scalar = False
        column.default.is_callable = True

        result = _column_to_field_info(column)

        assert result is not None
        assert result.default is None

    def test_foreign_key_column(self):
        """Test foreign key column becomes reference."""
        fk = MagicMock()
        fk.column.table.name = "accounts"

        column = MagicMock()
        column.name = "account_id"
        column.type.__class__.__name__ = "UUID"
        column.foreign_keys = {fk}
        column.nullable = False
        column.default = None

        result = _column_to_field_info(column)

        assert result is not None
        assert result.is_reference is True
        assert result.reference_entity == "Account"


class TestIntrospectModel:
    """Tests for introspect_model function."""

    def test_introspect_model_basic(self):
        """Test introspecting a mock model."""
        mock_model = MagicMock()
        mock_model.__name__ = "Transaction"

        mock_column = MagicMock()
        mock_column.name = "description"
        mock_column.type.__class__.__name__ = "String"
        mock_column.foreign_keys = set()
        mock_column.nullable = True
        mock_column.default = None

        mock_mapper = MagicMock()
        mock_mapper.columns = [mock_column]

        with patch(
            "pattern_stack.atoms.seeding.generator.sa_inspect",
            return_value=mock_mapper,
        ):
            result = introspect_model(mock_model)

        assert result.model_name == "Transaction"
        assert result.entity_type == "Transaction"
        assert result.create_schema == "TransactionCreate"
        assert len(result.fields) == 1
        assert result.fields[0].name == "description"

    def test_introspect_model_skips_special_fields(self):
        """Test that id, created_at, etc. are skipped."""
        mock_model = MagicMock()
        mock_model.__name__ = "User"

        columns = []
        for name in ["id", "created_at", "updated_at", "state", "version", "email"]:
            col = MagicMock()
            col.name = name
            col.type.__class__.__name__ = "String"
            col.foreign_keys = set()
            col.nullable = True
            col.default = None
            columns.append(col)

        mock_mapper = MagicMock()
        mock_mapper.columns = columns

        with patch(
            "pattern_stack.atoms.seeding.generator.sa_inspect",
            return_value=mock_mapper,
        ):
            result = introspect_model(mock_model)

        # Only 'email' should remain
        assert len(result.fields) == 1
        assert result.fields[0].name == "email"

    def test_introspect_model_sorts_fields(self):
        """Test that fields are sorted (required first, then alphabetically)."""
        mock_model = MagicMock()
        mock_model.__name__ = "Item"

        columns = []
        for name, nullable in [("zebra", False), ("apple", True), ("banana", False)]:
            col = MagicMock()
            col.name = name
            col.type.__class__.__name__ = "String"
            col.foreign_keys = set()
            col.nullable = nullable
            col.default = None
            columns.append(col)

        mock_mapper = MagicMock()
        mock_mapper.columns = columns

        with patch(
            "pattern_stack.atoms.seeding.generator.sa_inspect",
            return_value=mock_mapper,
        ):
            result = introspect_model(mock_model)

        # Required (banana, zebra) first alphabetically, then optional (apple)
        field_names = [f.name for f in result.fields]
        assert field_names == ["banana", "zebra", "apple"]

    def test_introspect_model_not_mapped(self):
        """Test handling of unmapped model."""
        mock_model = MagicMock()
        mock_model.__name__ = "Unmapped"

        with patch(
            "pattern_stack.atoms.seeding.generator.sa_inspect",
            side_effect=Exception("Not mapped"),
        ):
            result = introspect_model(mock_model)

        assert result.model_name == "Unmapped"
        assert result.fields == []


class TestGenerateSeedSpecCode:
    """Tests for generate_seed_spec_code function."""

    def test_generate_basic_seed_spec(self):
        """Test generating code for basic seed spec."""
        info = SeedSchemaInfo(
            model_name="Product",
            entity_type="Product",
            fields=[
                FieldInfo(name="name", python_type=str, is_required=True),
                FieldInfo(name="price", python_type=Decimal, is_required=True),
                FieldInfo(name="description", python_type=str, is_required=False),
            ],
            create_schema="ProductCreate",
        )

        code = generate_seed_spec_code(info)

        assert "class ProductSeed(SeedSpec):" in code
        assert 'entity_type: ClassVar[str] = "Product"' in code
        assert "name: str" in code
        assert "price: Decimal" in code
        assert "description: str | None = None" in code
        assert "async def create(self, ctx: SeedContext) -> UUID:" in code

    def test_generate_seed_spec_with_reference(self):
        """Test generating code with reference fields."""
        info = SeedSchemaInfo(
            model_name="Transaction",
            entity_type="Transaction",
            fields=[
                FieldInfo(
                    name="account_id",
                    python_type=UUID,
                    is_required=True,
                    is_reference=True,
                    reference_entity="Account",
                ),
            ],
            create_schema="TransactionCreate",
        )

        code = generate_seed_spec_code(info)

        assert "account_id: str | UUID" in code
        assert "resolve_ref(ctx, self.account_id)" in code

    def test_generate_seed_spec_with_default(self):
        """Test generating code with default values."""
        info = SeedSchemaInfo(
            model_name="Order",
            entity_type="Order",
            fields=[
                FieldInfo(
                    name="status",
                    python_type=str,
                    is_required=False,
                    default="pending",
                ),
            ],
            create_schema="OrderCreate",
        )

        code = generate_seed_spec_code(info)

        assert "status: str | None = 'pending'" in code

    def test_generate_seed_spec_imports(self):
        """Test that generated code has proper imports."""
        info = SeedSchemaInfo(
            model_name="Test",
            entity_type="Test",
            fields=[],
        )

        code = generate_seed_spec_code(info)

        assert "from dataclasses import dataclass" in code
        assert "from datetime import date, datetime" in code
        assert "from decimal import Decimal" in code
        assert "from typing import Any, ClassVar" in code
        assert "from uuid import UUID" in code
        assert "from pattern_stack.atoms.seeding import SeedSpec, SeedContext" in code


class TestGenerateJsonSchema:
    """Tests for generate_json_schema function."""

    def test_generate_basic_schema(self):
        """Test generating basic JSON schema."""
        info = SeedSchemaInfo(
            model_name="Product",
            entity_type="Product",
            fields=[
                FieldInfo(name="name", python_type=str, is_required=True),
            ],
        )

        schema = generate_json_schema(info)

        assert schema["$schema"] == "http://json-schema.org/draft-07/schema#"
        assert schema["title"] == "ProductSeed"
        assert schema["type"] == "object"
        assert "seed_key" in schema["required"]
        assert "name" in schema["required"]
        assert schema["properties"]["name"]["type"] == "string"

    def test_generate_schema_with_types(self):
        """Test JSON schema type mappings."""
        info = SeedSchemaInfo(
            model_name="Test",
            entity_type="Test",
            fields=[
                FieldInfo(name="text", python_type=str, is_required=False),
                FieldInfo(name="count", python_type=int, is_required=False),
                FieldInfo(name="amount", python_type=Decimal, is_required=False),
                FieldInfo(name="rate", python_type=float, is_required=False),
                FieldInfo(name="active", python_type=bool, is_required=False),
                FieldInfo(name="birthday", python_type=date, is_required=False),
                FieldInfo(name="timestamp", python_type=datetime, is_required=False),
                FieldInfo(name="uuid", python_type=UUID, is_required=False),
                FieldInfo(name="data", python_type=dict, is_required=False),
            ],
        )

        schema = generate_json_schema(info)

        assert schema["properties"]["text"]["type"] == "string"
        assert schema["properties"]["count"]["type"] == "integer"
        assert schema["properties"]["amount"]["type"] == "number"
        assert schema["properties"]["rate"]["type"] == "number"
        assert schema["properties"]["active"]["type"] == "boolean"
        assert schema["properties"]["birthday"]["type"] == "string"
        assert schema["properties"]["birthday"]["format"] == "date"
        assert schema["properties"]["timestamp"]["type"] == "string"
        assert schema["properties"]["timestamp"]["format"] == "date-time"
        assert schema["properties"]["uuid"]["type"] == "string"
        assert schema["properties"]["uuid"]["format"] == "uuid"
        assert schema["properties"]["data"]["type"] == "object"

    def test_generate_schema_with_reference(self):
        """Test JSON schema for reference fields."""
        info = SeedSchemaInfo(
            model_name="Transaction",
            entity_type="Transaction",
            fields=[
                FieldInfo(
                    name="account_id",
                    python_type=UUID,
                    is_required=True,
                    is_reference=True,
                    reference_entity="Account",
                ),
            ],
        )

        schema = generate_json_schema(info)

        assert (
            "Reference to Account" in schema["properties"]["account_id"]["description"]
        )

    def test_generate_schema_with_default(self):
        """Test JSON schema with default values."""
        info = SeedSchemaInfo(
            model_name="Order",
            entity_type="Order",
            fields=[
                FieldInfo(
                    name="status",
                    python_type=str,
                    is_required=False,
                    default="pending",
                ),
            ],
        )

        schema = generate_json_schema(info)

        assert schema["properties"]["status"]["default"] == "pending"

    def test_generate_schema_no_additional_properties(self):
        """Test JSON schema disallows additional properties."""
        info = SeedSchemaInfo(model_name="Test", entity_type="Test", fields=[])

        schema = generate_json_schema(info)

        assert schema["additionalProperties"] is False

    def test_generate_schema_unknown_type(self):
        """Test JSON schema for unknown type defaults to string."""
        info = SeedSchemaInfo(
            model_name="Test",
            entity_type="Test",
            fields=[
                FieldInfo(name="unknown", python_type=list, is_required=False),
            ],
        )

        schema = generate_json_schema(info)

        assert schema["properties"]["unknown"]["type"] == "string"
