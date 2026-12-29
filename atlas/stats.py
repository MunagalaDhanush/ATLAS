"""The statistics ATLAS needs, with nothing to install."""

from __future__ import annotations

import math
from collections.abc import Sequence
from statistics import NormalDist, fmean, stdev

Z = NormalDist()


def wilson(hits: float, n: float, level: float = 0.95) -> tuple[float, float]:
    """The range that a share could really have, given how many were counted."""
    if n <= 0:
        return 0.0, 1.0
    z = Z.inv_cdf(0.5 + level / 2)
    p, d = hits / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def newcombe(a: float, n: float, b: float, m: float, level: float = 0.95) -> tuple[float, float]:
    """The range for the difference between two shares (Newcombe's method)."""
    p, q = a / n, b / m
    (l1, u1), (l2, u2) = wilson(a, n, level), wilson(b, m, level)
    d = p - q
    return d - math.hypot(p - l1, u2 - q), d + math.hypot(u1 - p, q - l2)


def higher(a: float, n: float, b: float, m: float) -> float:
    """How likely a gap this large is by chance alone, when only 'higher' counts."""
    p = (a + b) / (n + m)
    if not 0 < p < 1 or not n or not m:
        return 1.0
    return 1 - Z.cdf((a / n - b / m) / math.sqrt(p * (1 - p) * (1 / n + 1 / m)))


def keep_true(chances: Sequence[float], rate: float) -> float:
    """Benjamini and Hochberg: the cut-off that limits false alarms among everything that was looked at."""
    ranked, best = sorted(chances), 0.0
    for i, p in enumerate(ranked, 1):
        if p <= rate * i / len(ranked):
            best = p
    return best


def _beta(a: float, b: float, x: float) -> float:
    """The regularized incomplete beta function, by continued fraction."""
    if x <= 0 or x >= 1:
        return float(x >= 1)
    if x > (a + 1) / (a + b + 2):
        return 1 - _beta(b, a, 1 - x)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)) / a
    f, c, d = 1.0, 1.0, 0.0
    for i in range(300):
        m = i // 2
        if i == 0:
            top = 1.0
        elif i % 2 == 0:
            top = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        else:
            top = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1 / (1 + top * d or 1e-30)
        c = 1 + top / c or 1e-30
        f *= c * d
        if abs(1 - c * d) < 1e-10:
            break
    return front * (f - 1)


def t_cdf(t: float, df: float) -> float:
    tail = 0.5 * _beta(df / 2, 0.5, df / (df + t * t))
    return 1 - tail if t > 0 else tail


def t_value(level: float, df: float) -> float:
    """The multiplier for a range at this level, for small samples."""
    low, high, want = 0.0, 700.0, 0.5 + level / 2
    for _ in range(80):
        mid = (low + high) / 2
        low, high = (mid, high) if t_cdf(mid, df) < want else (low, mid)
    return (low + high) / 2


def welch(x: Sequence[float], y: Sequence[float], level: float = 0.95) -> tuple[float, float, float, float]:
    """The difference between two averages (y minus x): value, low, high, and the chance of seeing it by luck."""
    a, b = stdev(x) ** 2 / len(x), stdev(y) ** 2 / len(y)
    gap, se = fmean(y) - fmean(x), math.sqrt(a + b)
    if se == 0:
        return gap, gap, gap, float(gap == 0)
    df = (a + b) ** 2 / (a * a / (len(x) - 1) + b * b / (len(y) - 1))
    half = t_value(level, df) * se
    return gap, gap - half, gap + half, 2 * (1 - t_cdf(abs(gap / se), df))


def slope(values: Sequence[float]) -> tuple[float, float]:
    """The straight-line change per step, and the chance of seeing it by luck."""
    n = len(values)
    if n < 4:
        return 0.0, 1.0
    mx, my = (n - 1) / 2, fmean(values)
    sxx = sum((i - mx) ** 2 for i in range(n))
    b = sum((i - mx) * (v - my) for i, v in enumerate(values)) / sxx
    left = sum((v - my - b * (i - mx)) ** 2 for i, v in enumerate(values))
    if left <= 1e-18:
        return b, float(abs(b) < 1e-12)
    return b, 2 * (1 - t_cdf(abs(b) / math.sqrt(left / (n - 2) / sxx), n - 2))
