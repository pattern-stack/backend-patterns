"""Schema-level UI configuration for Pattern Stack fields.

Provides FieldUIConfig for centralizing UI metadata in the Pattern class
instead of inline on each Field definition.

Example:
    class Product(CatalogPattern):
        name = Field(str, required=True)
        price = Field(Decimal, required=True)

        class Pattern:
            entity = "product"
            field_ui = {
                "name": FieldUIConfig(
                    label="Product Name",
                    type="text",
                    importance="primary"
                ),
                "price": FieldUIConfig(
                    type="money",
                    format={"currency": "USD", "decimals": 2}
                )
            }
"""

from dataclasses import dataclass, field
from typing import Any, Literal

# Match UIType and UIImportance from fields.py
UIType = Literal[
    "text",
    "password",
    "number",
    "money",
    "percent",
    "date",
    "datetime",
    "email",
    "url",
    "phone",
    "boolean",
    "badge",
    "status",
    "entity",
    "user",
    "json",
    "image",
    "rating",
    "color",
    "file",
]

UIImportance = Literal["primary", "secondary", "tertiary"]


@dataclass
class FieldUIConfig:
    """Schema-level UI configuration for a single field.

    Use in Pattern.field_ui to centralize UI metadata configuration
    instead of inline on each Field definition.

    Attributes:
        label: Display label for the field (business domain name)
        type: Semantic UI type (text, money, date, etc.)
        importance: Business importance (primary/secondary/tertiary)
        group: Business grouping for forms
        sortable: Whether field is sortable in lists
        filterable: Whether field is filterable in lists
        format: Semantic format hints (e.g., {"currency": "USD", "decimals": 2})
        visible: Whether field is visible in UI (default: True)
        help: Help text for the field
        placeholder: Placeholder text for input fields
    """

    label: str | None = None
    type: UIType | str | None = None
    importance: UIImportance | str = "tertiary"
    group: str | None = None
    sortable: bool | None = None
    filterable: bool | None = None
    format: dict[str, Any] | None = field(default=None)
    visible: bool = True
    help: str | None = None
    placeholder: str | None = None

    def __post_init__(self) -> None:
        """Copy mutable format dict to prevent shared state between instances."""
        if self.format is not None:
            self.format = self.format.copy()

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for merging with Column.info["ui"].

        Only includes non-None/non-default values.
        Maps 'help' to 'ui_help' for consistency with Field attributes.
        """
        result: dict[str, Any] = {}
        if self.label is not None:
            result["ui_label"] = self.label
        if self.type is not None:
            result["ui_type"] = self.type
        if self.importance != "tertiary":
            result["ui_importance"] = self.importance
        if self.group is not None:
            result["ui_group"] = self.group
        if self.sortable is not None:
            result["ui_sortable"] = self.sortable
        if self.filterable is not None:
            result["ui_filterable"] = self.filterable
        if self.format is not None:
            result["ui_format"] = self.format.copy()  # Prevent shared state
        if not self.visible:  # Only store if False (True is default)
            result["ui_visible"] = self.visible
        if self.help is not None:
            result["ui_help"] = self.help
        if self.placeholder is not None:
            result["ui_placeholder"] = self.placeholder
        return result
