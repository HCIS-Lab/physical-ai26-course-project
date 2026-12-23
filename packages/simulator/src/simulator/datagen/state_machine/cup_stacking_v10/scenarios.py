"""Fixed ordered scenarios. Never use the held-out schedule for collection."""

from .recovery import Intervention

# Distances in metres and azimuths in radians. Slip magnitude is lift before release.
SUITES = {
    "development": (
        100,
        (
            Intervention("miss"),
            Intervention("approach", 0.04, 0.5, 4),
            Intervention("displace", 0.032, -1.57, 2),
            Intervention("place", 0.045, 1.57),
            Intervention("slip", 0.04),
        ),
    ),
    "heldout": (
        81073,
        (
            Intervention("miss", 0.067, delay=3),
            Intervention("approach", 0.035, -0.6, 7),
            Intervention("displace", 0.035, 2.6, 5),
            Intervention("place", 0.04, -1.2, 6),
            Intervention("slip", 0.05, delay=3),
        ),
    ),
}
