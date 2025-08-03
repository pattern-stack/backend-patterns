"""Core exceptions for Pattern Stack framework."""


class PatternStackError(Exception):
    """Base exception for all Pattern Stack errors."""



class ComponentNotFoundError(PatternStackError):
    """Raised when a required component cannot be found."""

    def __init__(self, component_name: str, layer: str | None = None) -> None:
        """Initialize the exception.

        Args:
            component_name: Name of the component that wasn't found
            layer: Optional layer where the component was expected
        """
        self.component_name = component_name
        self.layer = layer
        if layer:
            message = f"Component '{component_name}' not found in layer '{layer}'"
        else:
            message = f"Component '{component_name}' not found"
        super().__init__(message)


class InvalidLayerError(PatternStackError):
    """Raised when an invalid layer is specified or accessed."""

    def __init__(self, layer: str, valid_layers: list[str] | None = None) -> None:
        """Initialize the exception.

        Args:
            layer: The invalid layer name
            valid_layers: Optional list of valid layer names
        """
        self.layer = layer
        self.valid_layers = valid_layers or []
        message = f"Invalid layer: '{layer}'"
        if valid_layers:
            message += f". Valid layers are: {', '.join(valid_layers)}"
        super().__init__(message)


class DomainConflictError(PatternStackError):
    """Raised when there's a conflict between domains."""

    def __init__(
        self,
        domain_name: str,
        conflict_type: str = "registration",
        details: str = "",
    ) -> None:
        """Initialize the exception.

        Args:
            domain_name: Name of the domain causing conflict
            conflict_type: Type of conflict (e.g., "registration", "dependency")
            details: Additional details about the conflict
        """
        self.domain_name = domain_name
        self.conflict_type = conflict_type
        self.details = details
        message = f"Domain conflict in '{domain_name}' ({conflict_type})"
        if details:
            message += f": {details}"
        super().__init__(message)


class ValidationError(PatternStackError):
    """Raised when validation fails."""

    def __init__(
        self,
        message: str,
        file_path: str | None = None,
        line_number: int | None = None,
    ) -> None:
        """Initialize the exception.

        Args:
            message: Validation error message
            file_path: Optional file path where error occurred
            line_number: Optional line number where error occurred
        """
        self.file_path = file_path
        self.line_number = line_number
        if file_path:
            if line_number:
                full_message = f"{file_path}:{line_number} - {message}"
            else:
                full_message = f"{file_path} - {message}"
        else:
            full_message = message
        super().__init__(full_message)


class LoaderError(PatternStackError):
    """Raised when the AtomicLoader encounters an error."""

    def __init__(self, message: str, module_path: str | None = None) -> None:
        """Initialize the exception.

        Args:
            message: Error message
            module_path: Optional module path that caused the error
        """
        self.module_path = module_path
        if module_path:
            full_message = f"Loader error in '{module_path}': {message}"
        else:
            full_message = f"Loader error: {message}"
        super().__init__(full_message)


class RegistryError(PatternStackError):
    """Raised when the DomainRegistry encounters an error."""

    def __init__(self, message: str, domain: str | None = None) -> None:
        """Initialize the exception.

        Args:
            message: Error message
            domain: Optional domain name related to the error
        """
        self.domain = domain
        if domain:
            full_message = f"Registry error for domain '{domain}': {message}"
        else:
            full_message = f"Registry error: {message}"
        super().__init__(full_message)
