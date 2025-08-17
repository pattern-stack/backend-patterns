"""Security audit logging for tracking sensitive operations.

This module provides audit logging functionality for security-relevant events
like permission checks, authentication attempts, and data access.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class AuditEventType(Enum):
    """Types of audit events."""

    # Authentication events
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    TOKEN_REFRESH = "token_refresh"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"

    # Authorization events
    PERMISSION_CHECK = "permission_check"
    PERMISSION_DENIED = "permission_denied"
    PERMISSION_GRANTED = "permission_granted"

    # Data access events
    DATA_READ = "data_read"
    DATA_WRITE = "data_write"
    DATA_DELETE = "data_delete"

    # User management events
    USER_CREATED = "user_created"
    USER_UPDATED = "user_updated"
    USER_DELETED = "user_deleted"
    USER_SUSPENDED = "user_suspended"
    USER_ACTIVATED = "user_activated"

    # Security events
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    SECURITY_VIOLATION = "security_violation"


class SecurityAuditor:
    """Handles security audit logging."""

    def __init__(self, enabled: bool = True):
        """Initialize the security auditor.

        Args:
            enabled: Whether audit logging is enabled
        """
        self.enabled = enabled

    def log_event(
        self,
        event_type: AuditEventType,
        user_id: UUID | str | None = None,
        target_id: UUID | str | None = None,
        operation: str | None = None,
        resource_type: str | None = None,
        success: bool = True,
        reason: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log a security audit event.

        Args:
            event_type: Type of audit event
            user_id: ID of the user performing the action
            target_id: ID of the target resource (if applicable)
            operation: The operation being performed
            resource_type: Type of resource being accessed
            success: Whether the operation was successful
            reason: Reason for failure (if applicable)
            metadata: Additional metadata for the event
        """
        if not self.enabled:
            return

        audit_data: dict[str, Any] = {
            "event_type": event_type.value,
            "timestamp": datetime.now(UTC).isoformat(),
            "success": success,
        }

        if user_id:
            audit_data["user_id"] = str(user_id)
        if target_id:
            audit_data["target_id"] = str(target_id)
        if operation:
            audit_data["operation"] = operation
        if resource_type:
            audit_data["resource_type"] = resource_type
        if reason:
            audit_data["reason"] = reason
        if metadata:
            audit_data["metadata"] = metadata

        # Log at appropriate level based on event type and success
        if not success:
            if event_type in [
                AuditEventType.SECURITY_VIOLATION,
                AuditEventType.SUSPICIOUS_ACTIVITY,
            ]:
                logger.error("Security audit event", extra={"audit": audit_data})
            else:
                logger.warning("Security audit event", extra={"audit": audit_data})
        else:
            logger.info("Security audit event", extra={"audit": audit_data})

    def log_permission_check(
        self,
        user_id: UUID | str | None,
        operation: str,
        resource_type: str,
        resource_id: UUID | str | None = None,
        granted: bool = False,
        reason: str | None = None,
    ) -> None:
        """Log a permission check event.

        Args:
            user_id: ID of the user being checked
            operation: The operation being attempted
            resource_type: Type of resource being accessed
            resource_id: ID of the specific resource (if applicable)
            granted: Whether permission was granted
            reason: Reason for denial (if applicable)
        """
        event_type = (
            AuditEventType.PERMISSION_GRANTED
            if granted
            else AuditEventType.PERMISSION_DENIED
        )

        self.log_event(
            event_type=event_type,
            user_id=user_id,
            target_id=resource_id,
            operation=operation,
            resource_type=resource_type,
            success=granted,
            reason=reason,
        )

    def log_data_access(
        self,
        user_id: UUID | str | None,
        operation: str,
        resource_type: str,
        resource_id: UUID | str | None = None,
        fields: list[str] | None = None,
        success: bool = True,
    ) -> None:
        """Log a data access event.

        Args:
            user_id: ID of the user accessing data
            operation: The operation being performed (read/write/delete)
            resource_type: Type of resource being accessed
            resource_id: ID of the specific resource
            fields: Specific fields being accessed
            success: Whether the access was successful
        """
        event_map = {
            "read": AuditEventType.DATA_READ,
            "write": AuditEventType.DATA_WRITE,
            "delete": AuditEventType.DATA_DELETE,
        }

        event_type = event_map.get(operation, AuditEventType.DATA_READ)
        metadata = {"fields": fields} if fields else None

        self.log_event(
            event_type=event_type,
            user_id=user_id,
            target_id=resource_id,
            operation=operation,
            resource_type=resource_type,
            success=success,
            metadata=metadata,
        )

    def log_user_management(
        self,
        admin_id: UUID | str | None,
        action: str,
        target_user_id: UUID | str,
        changes: dict[str, Any] | None = None,
        success: bool = True,
        reason: str | None = None,
    ) -> None:
        """Log a user management event.

        Args:
            admin_id: ID of the admin performing the action
            action: The action being performed
            target_user_id: ID of the user being managed
            changes: Changes being made (if applicable)
            success: Whether the action was successful
            reason: Reason for failure (if applicable)
        """
        event_map = {
            "create": AuditEventType.USER_CREATED,
            "update": AuditEventType.USER_UPDATED,
            "delete": AuditEventType.USER_DELETED,
            "suspend": AuditEventType.USER_SUSPENDED,
            "activate": AuditEventType.USER_ACTIVATED,
        }

        event_type = event_map.get(action, AuditEventType.USER_UPDATED)

        self.log_event(
            event_type=event_type,
            user_id=admin_id,
            target_id=target_user_id,
            operation=action,
            resource_type="user",
            success=success,
            reason=reason,
            metadata={"changes": changes} if changes else None,
        )

    def log_rate_limit(
        self,
        user_id: UUID | str | None,
        endpoint: str,
        limit: int,
        window: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log a rate limit exceeded event.

        Args:
            user_id: ID of the user who exceeded the rate limit
            endpoint: The endpoint that was rate limited
            limit: The rate limit that was exceeded
            window: The time window for the rate limit
            metadata: Additional metadata
        """
        self.log_event(
            event_type=AuditEventType.RATE_LIMIT_EXCEEDED,
            user_id=user_id,
            operation=endpoint,
            success=False,
            reason=f"Rate limit exceeded: {limit} requests per {window}",
            metadata=metadata,
        )


# Global auditor instance
auditor = SecurityAuditor()
