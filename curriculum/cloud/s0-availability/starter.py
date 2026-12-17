"""S0 · Availability is arithmetic.

Availabilities are fractions: 99.9% is 0.999. Press ▶ Run tests to grade your work.
"""
import math


def downtime_minutes(availability, days=30):
    """Expected minutes of downtime over `days`. downtime_minutes(0.999) -> 43.2"""
    raise NotImplementedError


def in_series(parts):
    """Availability when every part is required. parts: list of availabilities."""
    raise NotImplementedError


def in_parallel(a, n):
    """Availability of n independent copies when any one is enough."""
    raise NotImplementedError


def stack_availability(layers):
    """Availability of a whole stack.

    layers: list of (availability_of_one_copy, number_of_copies). Every layer is required.
    """
    raise NotImplementedError


def cheapest_dr(options, rto, rpo):
    """Name of the cheapest option whose rto AND rpo are within the limits, else None.

    options: list of {"name": str, "rto": minutes, "rpo": minutes, "cost": number}
    """
    raise NotImplementedError
