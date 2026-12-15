import math
from statistics import NormalDist


def wilson_interval(successes, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    if not 0 <= successes <= n:
        raise ValueError("successes must be between 0 and n")
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def wilson_lower_bound(successes, n, z=1.96):
    return wilson_interval(successes, n, z)[0]


def z_for_confidence(confidence):
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    return NormalDist().inv_cdf((1 + confidence) / 2)


def sample_size_for_margin(p, margin, z=1.96):
    if not 0 < margin < 1:
        raise ValueError("margin must be between 0 and 1")
    return math.ceil(z * z * p * (1 - p) / (margin * margin))


def min_cases_for_gate(min_pass_rate, confidence=0.95):
    """Smallest n at which n/n passes still has a Wilson lower bound >= min_pass_rate."""
    if not 0 < min_pass_rate < 1:
        raise ValueError("min_pass_rate must be between 0 and 1 (exclusive)")
    z = z_for_confidence(confidence)
    n = math.ceil(min_pass_rate * z * z / (1 - min_pass_rate))  # closed form for n/n
    while wilson_lower_bound(n, n, z) < min_pass_rate:  # guard against float rounding
        n += 1
    return n
