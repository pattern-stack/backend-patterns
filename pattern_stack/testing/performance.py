"""Performance testing utilities for Pattern Stack.

This module provides utilities for performance testing that adapt to different
execution environments (local vs CI) and focus on detecting regressions rather
than enforcing absolute thresholds.
"""

import logging
import os
import time
import warnings
from contextlib import contextmanager

logger = logging.getLogger(__name__)


def get_performance_threshold_multiplier() -> float:
    """Get the performance threshold multiplier based on environment.

    Returns a multiplier to adjust performance thresholds based on the
    execution environment. CI environments typically need more lenient
    thresholds due to resource constraints and virtualization overhead.

    Returns:
        float: Multiplier for performance thresholds (1.0 for local, higher for CI)
    """
    # Check common CI environment variables
    ci_env_vars = [
        "CI",
        "CONTINUOUS_INTEGRATION",
        "GITHUB_ACTIONS",
        "JENKINS",
        "TRAVIS",
        "CIRCLECI",
        "GITLAB_CI",
        "BUILDKITE",
    ]

    is_ci = any(os.environ.get(var) for var in ci_env_vars)

    if is_ci:
        # CI environments typically need 3-5x more time
        return 5.0
    # Local development environment
    return 1.0


def assert_performance(
    elapsed_time: float,
    base_threshold: float,
    operation: str,
    warn_only: bool = False,
    log_metrics: bool = True,
) -> None:
    """Assert that a performance metric meets expectations.

    Args:
        elapsed_time: The actual elapsed time in seconds
        base_threshold: The base performance threshold in seconds
        operation: Description of the operation being tested
        warn_only: If True, issue a warning instead of failing the test
        log_metrics: If True, log the performance metrics

    Raises:
        AssertionError: If elapsed_time exceeds adjusted threshold and warn_only=False
    """
    multiplier = get_performance_threshold_multiplier()
    adjusted_threshold = base_threshold * multiplier

    if log_metrics:
        logger.info(
            f"Performance: {operation} took {elapsed_time:.3f}s "
            f"(threshold: {adjusted_threshold:.3f}s, base: {base_threshold:.3f}s, "
            f"multiplier: {multiplier}x)"
        )

    if elapsed_time > adjusted_threshold:
        message = (
            f"{operation} took {elapsed_time:.3f}s, "
            f"expected < {adjusted_threshold:.3f}s "
            f"(base threshold: {base_threshold:.3f}s, multiplier: {multiplier}x)"
        )

        if warn_only:
            warnings.warn(f"Performance warning: {message}", UserWarning, stacklevel=2)
        else:
            raise AssertionError(f"Performance assertion failed: {message}")


@contextmanager
def measure_performance(operation: str, log_metrics: bool = True):
    """Context manager to measure operation performance.

    Args:
        operation: Description of the operation being measured
        log_metrics: If True, log the performance metrics

    Yields:
        PerformanceContext: Object with elapsed_time attribute after execution
    """

    class PerformanceContext:
        elapsed_time: float | None = None

    ctx = PerformanceContext()
    start_time = time.time()

    try:
        yield ctx
    finally:
        ctx.elapsed_time = time.time() - start_time
        if log_metrics:
            logger.info(
                f"Performance: {operation} completed in {ctx.elapsed_time:.3f}s"
            )


class PerformanceBaseline:
    """Track performance baselines for regression testing.

    This class helps establish and compare against performance baselines,
    useful for detecting performance regressions over time.
    """

    def __init__(self, name: str, baseline: float | None = None):
        """Initialize a performance baseline.

        Args:
            name: Name of the operation being baselined
            baseline: Optional baseline value in seconds
        """
        self.name = name
        self.baseline = baseline
        self.measurements = []

    def record(self, elapsed_time: float) -> None:
        """Record a measurement.

        Args:
            elapsed_time: The elapsed time in seconds
        """
        self.measurements.append(elapsed_time)
        logger.info(f"Baseline {self.name}: recorded {elapsed_time:.3f}s")

    def check_regression(
        self,
        elapsed_time: float,
        regression_threshold: float = 1.5,
        warn_only: bool = True,
    ) -> None:
        """Check if current performance shows regression.

        Args:
            elapsed_time: The current elapsed time
            regression_threshold: Multiplier for regression detection (default 1.5 = 50% slower)
            warn_only: If True, warn instead of failing
        """
        self.record(elapsed_time)

        if self.baseline is not None:
            regression_limit = self.baseline * regression_threshold

            if elapsed_time > regression_limit:
                message = (
                    f"Performance regression detected for {self.name}: "
                    f"{elapsed_time:.3f}s vs baseline {self.baseline:.3f}s "
                    f"(>{regression_threshold}x slower)"
                )

                if warn_only:
                    warnings.warn(message, UserWarning, stacklevel=2)
                else:
                    raise AssertionError(message)

    def get_average(self) -> float | None:
        """Get the average of recorded measurements.

        Returns:
            Average elapsed time or None if no measurements
        """
        if not self.measurements:
            return None
        return sum(self.measurements) / len(self.measurements)
