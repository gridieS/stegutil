"""Which carrier positions hold the payload bits, and in what order."""

from dataclasses import dataclass

import numpy as np

from stegutil.exceptions import LayoutError


# ---- steps ----


@dataclass(frozen=True)
class Offset:
    start: int

    def __post_init__(self):
        if self.start < 0:
            raise LayoutError(f"offset must be >= 0, got {self.start}")

    def apply(self, positions: np.ndarray) -> np.ndarray:
        return positions[self.start :]

    def __str__(self) -> str:
        return f"offset={self.start}"


@dataclass(frozen=True)
class Gap:
    take: int
    skip: int

    def __post_init__(self):
        if self.take < 1 or self.skip < 0:
            raise LayoutError(f"gap needs take >= 1 and skip >= 0, got {self}")

    def apply(self, positions: np.ndarray) -> np.ndarray:
        keep = np.arange(positions.size) % (self.take + self.skip) < self.take
        return positions[keep]

    def __str__(self) -> str:
        return f"gap={self.take}:{self.skip}"


_STEPS = {"offset": Offset, "gap": Gap}


# ---- layout ----


@dataclass(frozen=True)
class Layout:
    steps: tuple[Offset | Gap, ...] = ()

    def positions(self, capacity: int) -> np.ndarray:
        positions = np.arange(capacity)
        for step in self.steps:
            positions = step.apply(positions)
        return positions

    def __str__(self) -> str:
        return ", ".join(map(str, self.steps)) or "sequential"


SEQUENTIAL = Layout()


def parse(spec: str) -> Layout:
    """Parse e.g. "offset=1000, gap=8:4" into a Layout."""
    steps = []
    for part in filter(None, (p.strip() for p in spec.split(","))):
        name, _, args = part.partition("=")
        step = _STEPS.get(name.strip())
        if step is None:
            raise LayoutError(f"unknown layout step '{name}', use one of {sorted(_STEPS)}")
        try:
            values = [int(a) for a in args.split(":")]
            steps.append(step(*values))
        except (ValueError, TypeError) as e:
            raise LayoutError(f"bad arguments in '{part}'") from e
    return Layout(tuple(steps))
