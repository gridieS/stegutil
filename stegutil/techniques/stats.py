import math
from collections.abc import Iterator

import numpy as np


def doubling(start: int, total: int) -> Iterator[int]:
    n = start
    while n < total:
        yield n
        n *= 2
    yield total


def chi2_sf(x: float, df: int) -> float:
    if x <= 0:
        return 1.0
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 0.5 * math.erfc(z / math.sqrt(2))


def logistic(x: float, midpoint: float, spread: float) -> float:
    return 1 / (1 + math.exp(-(x - midpoint) / spread))


def spa_rate(grid: np.ndarray) -> float:
    """Sample pairs analysis (Dumitrescu et al., 2003): estimated LSB-replacement rate"""
    g = grid.astype(np.int64)
    u = np.concatenate([g[:, :-1].ravel(), g[:-1, :].ravel()])
    v = np.concatenate([g[:, 1:].ravel(), g[1:, :].ravel()])
    v_even = v % 2 == 0
    x = int(((v_even & (u < v)) | (~v_even & (u > v))).sum())
    y = int(((v_even & (u > v)) | (~v_even & (u < v))).sum())
    z = u == v
    w = int(((u // 2 == v // 2) & ~z).sum())
    a, b, c = (w + int(z.sum())) / 2, 2 * x - u.size, y - x
    if a == 0:
        return 0.0
    disc = b * b - 4 * a * c
    if disc < 0:
        return 1.0
    roots = ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a))
    return min(roots, key=abs)


def chi2_pairs_p(samples: np.ndarray, min_expected: float = 5) -> float:
    """Chisquare attack for probability check using numpy"""
    samples = samples - (int(samples.min()) & ~1)
    hist = np.bincount(samples, minlength=2).astype(np.float64)
    if hist.size % 2:
        hist = np.append(hist, 0.0)
    even, odd = hist[0::2], hist[1::2]
    expected = (even + odd) / 2
    mask = expected >= min_expected
    df = int(mask.sum()) - 1
    if df < 1:
        return 0.0
    stat = float(((even[mask] - expected[mask]) ** 2 / expected[mask]).sum())
    return chi2_sf(stat, df)
