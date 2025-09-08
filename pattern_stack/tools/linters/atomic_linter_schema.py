"""JSON Schema definition for atomic linter configuration."""

ATOMIC_LINTER_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "rules": {
            "type": "object",
            "properties": {
                "enforce_layer_hierarchy": {
                    "type": "boolean",
                    "description": "Enforce that imports only flow downward in the layer hierarchy",
                },
                "check_cross_feature_imports": {
                    "type": "boolean",
                    "description": "Prevent direct imports between different features",
                },
                "validate_model_methods": {
                    "type": "boolean",
                    "description": "Validate that models only contain data and properties",
                },
                "check_service_api_separation": {
                    "type": "boolean",
                    "description": "Check for proper separation of concerns between services and API facades",
                },
                "check_business_logic_in_models": {
                    "type": "boolean",
                    "description": "Detect business logic keywords in model methods",
                },
                "check_pattern_usage": {
                    "type": "boolean",
                    "description": "Check for proper usage of pattern-stack patterns",
                },
            },
            "additionalProperties": False,
        },
        "allowed_model_methods": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Methods allowed in model classes",
            "uniqueItems": True,
        },
        "exclude_patterns": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Patterns to exclude from linting",
            "uniqueItems": True,
        },
        "privileged_modules": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Modules that can import from anywhere",
            "uniqueItems": True,
        },
    },
    "additionalProperties": False,
}
