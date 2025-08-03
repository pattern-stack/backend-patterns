"""Example usage of the event system."""

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict

from pattern_stack.atoms.shared.events import Event, EventBus, get_event_bus


@dataclass(frozen=True)
class UserRegisteredEvent(Event):
    """Event fired when a user registers."""
    user_id: str
    email: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def event_type(self) -> str:
        return "user.registered"


@dataclass(frozen=True)
class OrderPlacedEvent(Event):
    """Event fired when an order is placed."""
    order_id: str
    user_id: str
    total_amount: float
    
    @property
    def event_type(self) -> str:
        return "order.placed"


# Event handlers
def send_welcome_email(event: UserRegisteredEvent):
    """Send welcome email to new users."""
    print(f"📧 Sending welcome email to {event.email}")
    # Email sending logic here
    return f"Welcome email sent to {event.email}"


async def update_user_analytics(event: UserRegisteredEvent):
    """Update analytics for new user registrations."""
    print(f"📊 Updating analytics for user {event.user_id}")
    await asyncio.sleep(0.1)  # Simulate async operation
    return f"Analytics updated for {event.user_id}"


def process_order_payment(event: OrderPlacedEvent):
    """Process payment for orders."""
    print(f"💳 Processing payment of ${event.total_amount} for order {event.order_id}")
    return f"Payment processed for order {event.order_id}"


def log_all_events(event: Event):
    """Log all events for auditing."""
    print(f"🔍 Audit log: {event.event_type} - {event.event_id}")
    return f"Logged event {event.event_id}"


# Middleware example
def event_timing_middleware(event: Event):
    """Add timing information to events."""
    print(f"⏱️  Processing event {event.event_type} at {event.timestamp}")
    return event


async def main():
    """Demonstrate event system usage."""
    print("🚀 Event System Example")
    print("=" * 50)
    
    # Get the event bus
    bus = get_event_bus()
    
    # Subscribe handlers to specific events
    bus.subscribe("user.registered", send_welcome_email, priority=2)
    bus.subscribe("user.registered", update_user_analytics, priority=1)
    bus.subscribe("order.placed", process_order_payment)
    
    # Subscribe to all events (global handler)
    bus.subscribe_all(log_all_events, priority=10)  # High priority for logging
    
    # Add middleware
    bus.add_middleware(event_timing_middleware)
    
    print(f"📋 Registered {bus.get_handler_count()} total handlers")
    print(f"👥 User registration handlers: {bus.get_handler_count('user.registered')}")
    print(f"🛒 Order handlers: {bus.get_handler_count('order.placed')}")
    print()
    
    # Publish user registration event
    print("1️⃣  Publishing user registration event...")
    user_event = UserRegisteredEvent(
        user_id="user-123",
        email="john@example.com",
        metadata={"source": "web", "campaign": "summer2024"}
    )
    
    results = await bus.publish(user_event)
    print(f"✅ Event handled by {len(results)} handlers")
    print("Results:", results)
    print()
    
    # Publish order event
    print("2️⃣  Publishing order placed event...")
    order_event = OrderPlacedEvent(
        order_id="order-456", 
        user_id="user-123",
        total_amount=99.99
    )
    
    results = await bus.publish(order_event)
    print(f"✅ Event handled by {len(results)} handlers")
    print("Results:", results)
    print()
    
    # Demonstrate error handling
    print("3️⃣  Demonstrating error handling...")
    
    def failing_handler(event):
        raise ValueError("Simulated handler error")
    
    bus.subscribe("user.registered", failing_handler)
    
    # This should handle the error gracefully
    results = await bus.publish(user_event)
    print(f"✅ Event still handled by {len(results)} working handlers despite one failure")
    print()
    
    # Clean up
    bus.clear()
    print("🧹 Event bus cleared")


if __name__ == "__main__":
    asyncio.run(main())