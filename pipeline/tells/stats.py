import math


def wilson(successes: int, trials: int, z: float = 1.645) -> tuple[float, float]:
    """Return the two-sided Wilson score interval as proportions."""
    if trials < 0 or successes < 0 or successes > trials:
        raise ValueError("counts must satisfy 0 <= successes <= trials")
    if trials == 0:
        return 0.0, 0.0
    proportion = successes / trials
    z_squared = z * z
    denominator = 1 + z_squared / trials
    centre = (proportion + z_squared / (2 * trials)) / denominator
    margin = (
        z
        * math.sqrt(
            proportion * (1 - proportion) / trials
            + z_squared / (4 * trials * trials)
        )
        / denominator
    )
    return max(0.0, centre - margin), min(1.0, centre + margin)


def wilson_interval(
    successes: int, trials: int, z: float = 1.645
) -> tuple[float, float]:
    return wilson(successes, trials, z)