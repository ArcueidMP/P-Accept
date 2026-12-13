"""Minimal schema and loop-control scaffold for architecture autoresearch."""

from .schema import (
    ARCH_DOMAINS,
    DEFAULT_VENUES_PATH,
    ArchVenueSpec,
    AutoresearchSession,
    IterationRecord,
    compute_iteration_delta,
    load_arch_venues,
    should_stop_loop,
)

__all__ = [
    "ARCH_DOMAINS",
    "DEFAULT_VENUES_PATH",
    "ArchVenueSpec",
    "AutoresearchSession",
    "IterationRecord",
    "compute_iteration_delta",
    "load_arch_venues",
    "should_stop_loop",
]
