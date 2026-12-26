"""Wheel and arch datums for a two-axle car in the game frame. All distances in metres."""

from dataclasses import dataclass
from math import atan2, cos, hypot, isfinite, pi, sin


@dataclass(frozen=True)
class RunningGear:
    wheelbase: float
    track: float
    section_mm: int
    aspect: int
    rim_inches: int
    rim_width: float
    axle_height: float
    body_width: float
    arch_radius: float

    def __post_init__(self):
        if any(not isfinite(n) or n <= 0 for n in vars(self).values()):
            raise ValueError("Running gear needs finite positive dimensions")
        if not self.rim_width <= self.section < self.track:
            raise ValueError("Check rim width, section and track")
        if not self.rim_radius < self.axle_height <= self.radius < self.arch_radius:
            raise ValueError("Tyre must meet the ground and clear its arch at rest")
        if self.track + self.section > self.body_width or 2 * self.arch_radius >= self.wheelbase:
            raise ValueError("Wheel envelopes outside the body or overlapping")

    @property
    def section(self):
        return self.section_mm * 0.001

    @property
    def rim_radius(self):
        return self.rim_inches * 0.0127

    @property
    def radius(self):
        return self.rim_radius + self.section * self.aspect / 100

    @property
    def stations(self):
        half = self.wheelbase / 2
        return {"f": -half, "r": half}

    def pivot(self, end, side):
        return ({"l": -1, "r": 1}[side] * self.track / 2, self.axle_height, self.stations[end])

    def inner_wall(self, lock, margin):
        """Maximum X of the inside of the right wheel housing for either turn.

        Sweep the full tyre section, including its shoulders, about the hub.
        Use the inside wheel angle in radians. The extreme can occur before
        full lock. The margin accommodates liner thickness and tolerances.
        """
        if not 0 <= lock <= pi / 2 or not isfinite(margin) or margin < 0:
            raise ValueError("Invalid steering angle or clearance")
        angle = min(lock, atan2(self.radius, self.section / 2))
        sweep = (self.section / 2) * cos(angle) + self.radius * sin(angle)
        wall = self.track / 2 - sweep - margin
        if wall <= 0:
            raise ValueError("Steering envelope crosses the center plane")
        return wall

    def check_marks(self, marks, tolerance):
        """A photographed hub is on the wheel face, so constrain its height and station only."""
        if not isfinite(tolerance) or tolerance < 0:
            raise ValueError("Invalid measurement tolerance")
        for end, z in self.stations.items():
            for side in ("l", "r"):
                _, y0, z0 = marks[end + side]
                if not hypot(y0 - self.axle_height, z0 - z) <= tolerance:
                    raise ValueError(f"Wheel center {end}{side} misses its reference")
