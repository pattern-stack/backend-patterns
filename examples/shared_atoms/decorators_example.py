"""Example usage of decorators."""

import asyncio
import time
from typing import List

from pattern_stack.atoms.shared.decorators import (
    cached,
    retry,
    timed,
    validate,
    DecoratorChain,
    compose,
    CacheStore,
    set_cache_store,
)


# Example validators
def positive_number(x: int) -> bool:
    """Validate that number is positive."""
    return x > 0


def valid_email(email: str) -> bool:
    """Simple email validation."""
    return "@" in email and "." in email


def max_length(text: str, max_len: int = 100) -> bool:
    """Validate text length."""
    return len(text) <= max_len


# Example functions using decorators
@cached(ttl=30)  # Cache for 30 seconds
def expensive_calculation(n: int) -> int:
    """Simulate an expensive calculation."""
    print(f"🔢 Computing factorial of {n}...")
    time.sleep(0.1)  # Simulate work
    result = 1
    for i in range(1, n + 1):
        result *= i
    return result


@retry(max_attempts=3, delay=0.5, backoff=2.0, exceptions=(ConnectionError, TimeoutError))
def unreliable_network_call(url: str) -> str:
    """Simulate an unreliable network call."""
    import random
    
    print(f"🌐 Making network call to {url}")
    
    # Simulate network issues
    if random.random() < 0.6:  # 60% failure rate
        raise ConnectionError(f"Failed to connect to {url}")
    
    return f"Success: Data from {url}"


@timed(include_args=True, threshold=0.05)
def process_data(data: List[int]) -> int:
    """Process a list of numbers."""
    print(f"📊 Processing {len(data)} numbers")
    time.sleep(0.1)  # Simulate processing time
    return sum(data)


@validate(positive_number, error_message="Number must be positive")
def calculate_square_root(x: int) -> float:
    """Calculate square root of positive number."""
    return x ** 0.5


@validate(valid_email, lambda email: max_length(email, 50))
def send_notification(email: str, message: str) -> str:
    """Send notification to email."""
    return f"📧 Sent '{message}' to {email}"


# Async decorator examples
@cached(ttl=60)
async def async_fetch_user_data(user_id: str) -> dict:
    """Fetch user data from database."""
    print(f"👤 Fetching user data for {user_id}")
    await asyncio.sleep(0.2)  # Simulate async database call
    return {
        "id": user_id,
        "name": f"User {user_id}",
        "email": f"user{user_id}@example.com"
    }


@retry(max_attempts=3, delay=0.1)
async def async_unreliable_service(service: str) -> str:
    """Simulate unreliable async service."""
    import random
    
    print(f"🔄 Calling async service: {service}")
    await asyncio.sleep(0.1)
    
    if random.random() < 0.7:  # 70% failure rate
        raise TimeoutError(f"Service {service} timed out")
    
    return f"✅ {service} completed successfully"


# Decorator composition examples
def demonstrate_basic_decorators():
    """Demonstrate basic decorator usage."""
    print("1️⃣  Basic Decorators")
    print("-" * 40)
    
    # Caching example
    print("🗄️  Caching Example:")
    result1 = expensive_calculation(5)
    print(f"   Result: {result1}")
    
    result2 = expensive_calculation(5)  # Should use cache
    print(f"   Cached result: {result2}")
    
    result3 = expensive_calculation(6)  # Different input, won't use cache
    print(f"   New calculation: {result3}")
    print()
    
    # Retry example
    print("🔄 Retry Example:")
    try:
        result = unreliable_network_call("https://api.example.com/data")
        print(f"   Success: {result}")
    except Exception as e:
        print(f"   Final failure: {e}")
    print()
    
    # Timing example
    print("⏱️  Timing Example:")
    result = process_data(list(range(100)))
    print(f"   Processing result: {result}")
    print()
    
    # Validation example
    print("✅ Validation Example:")
    try:
        result = calculate_square_root(16)
        print(f"   Square root of 16: {result}")
        
        result = calculate_square_root(-5)  # Should fail validation
    except Exception as e:
        print(f"   Validation error: {e}")
    
    try:
        result = send_notification("john@example.com", "Hello!")
        print(f"   {result}")
        
        result = send_notification("invalid-email", "Hello!")  # Should fail
    except Exception as e:
        print(f"   Validation error: {e}")
    
    print()


async def demonstrate_async_decorators():
    """Demonstrate async decorator usage."""
    print("2️⃣  Async Decorators")
    print("-" * 40)
    
    # Async caching
    print("🗄️  Async Caching:")
    user1 = await async_fetch_user_data("123")
    print(f"   First call: {user1['name']}")
    
    user2 = await async_fetch_user_data("123")  # Should use cache
    print(f"   Cached call: {user2['name']}")
    print()
    
    # Async retry
    print("🔄 Async Retry:")
    try:
        result = await async_unreliable_service("payment-processor")
        print(f"   {result}")
    except Exception as e:
        print(f"   Final failure: {e}")
    print()


def demonstrate_decorator_chain():
    """Demonstrate decorator chaining."""
    print("3️⃣  Decorator Chain")
    print("-" * 40)
    
    def positive_validator(x: int) -> bool:
        return x > 0
    
    def even_validator(x: int) -> bool:
        return x % 2 == 0
    
    # Create a function and chain decorators
    def compute_expensive_even(x: int) -> int:
        print(f"💰 Expensive computation for {x}")
        time.sleep(0.1)
        return x * x
    
    # Chain decorators using DecoratorChain
    decorated_func = (DecoratorChain(compute_expensive_even)
                     .validate(positive_validator, even_validator, 
                              error_message="Number must be positive and even")
                     .cached(ttl=30)
                     .timed(threshold=0.05)
                     .retry(max_attempts=2)
                     .build())
    
    print("🔗 Testing chained decorators:")
    
    # Valid input
    try:
        result1 = decorated_func(4)
        print(f"   Result for 4: {result1}")
        
        result2 = decorated_func(4)  # Should use cache
        print(f"   Cached result for 4: {result2}")
        
    except Exception as e:
        print(f"   Error: {e}")
    
    # Invalid input (odd number)
    try:
        result = decorated_func(5)
    except Exception as e:
        print(f"   Validation error for 5: {e}")
    
    # Invalid input (negative)
    try:
        result = decorated_func(-2)
    except Exception as e:
        print(f"   Validation error for -2: {e}")
    
    print()


def demonstrate_compose_function():
    """Demonstrate the compose function."""
    print("4️⃣  Compose Function")
    print("-" * 40)
    
    def multiply_result(multiplier: int):
        """Decorator that multiplies function result."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                result = func(*args, **kwargs)
                return result * multiplier
            return wrapper
        return decorator
    
    def add_to_result(addition: int):
        """Decorator that adds to function result."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                result = func(*args, **kwargs)
                return result + addition
            return wrapper
        return decorator
    
    # Create a simple function
    def base_calculation(x: int) -> int:
        return x
    
    # Compose decorators: (x * 2) + 10
    composed_func = compose(
        multiply_result(2),
        add_to_result(10),
        timed()
    )(base_calculation)
    
    print("🎭 Composed decorators:")
    result = composed_func(5)
    print(f"   Input: 5, Output: {result}")  # Should be (5 * 2) + 10 = 20
    print()


def demonstrate_custom_cache():
    """Demonstrate custom cache configuration."""
    print("5️⃣  Custom Cache Configuration")
    print("-" * 40)
    
    # Create custom cache store
    custom_cache = CacheStore()
    set_cache_store(custom_cache)
    
    @cached(ttl=5)
    def cached_function(x: int) -> str:
        print(f"🔄 Computing result for {x}")
        return f"Result: {x}"
    
    print("🗄️  Using custom cache:")
    result1 = cached_function(10)
    print(f"   First call: {result1}")
    
    result2 = cached_function(10)  # Should use cache
    print(f"   Second call (cached): {result2}")
    
    print(f"   Cache size: {custom_cache.size()}")
    
    # Clear cache
    custom_cache.clear()
    print(f"   Cache size after clear: {custom_cache.size()}")
    
    result3 = cached_function(10)  # Should recompute
    print(f"   After cache clear: {result3}")
    print()


def demonstrate_retry_callbacks():
    """Demonstrate retry with callbacks."""
    print("6️⃣  Retry with Callbacks")
    print("-" * 40)
    
    retry_attempts = []
    
    def on_retry_callback(attempt: int, exception: Exception):
        retry_attempts.append((attempt, str(exception)))
        print(f"   🔄 Retry attempt {attempt}: {exception}")
    
    @retry(
        max_attempts=3,
        delay=0.1,
        on_retry=on_retry_callback,
        exceptions=(ValueError,)
    )
    def failing_function(fail_count: int):
        if len(retry_attempts) < fail_count:
            raise ValueError(f"Simulated failure {len(retry_attempts) + 1}")
        return "Success!"
    
    print("📞 Retry with callback:")
    
    # Function that succeeds on second attempt
    retry_attempts.clear()
    try:
        result = failing_function(1)
        print(f"   Final result: {result}")
        print(f"   Total retry attempts: {len(retry_attempts)}")
    except Exception as e:
        print(f"   Final failure: {e}")
    
    print()


async def main():
    """Run all decorator examples."""
    print("🎨 Decorators Examples")
    print("=" * 50)
    print()
    
    demonstrate_basic_decorators()
    await demonstrate_async_decorators()
    demonstrate_decorator_chain()
    demonstrate_compose_function()
    demonstrate_custom_cache()
    demonstrate_retry_callbacks()
    
    print("✨ All decorator examples completed!")


if __name__ == "__main__":
    asyncio.run(main())