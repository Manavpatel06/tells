import math
from collections.abc import Iterator, Sequence


def _candidate_pairs(
    points: Sequence[tuple[float, float]], max_distance: float
) -> Iterator[tuple[int, int]]:
    if max_distance < 0:
        raise ValueError("maximum distance cannot be negative")
    cell_size = max_distance or 1
    cells: dict[tuple[int, int], list[int]] = {}
    for index, (x, y) in enumerate(points):
        cell = (math.floor(x / cell_size), math.floor(y / cell_size))
        for offset_x in (-1, 0, 1):
            for offset_y in (-1, 0, 1):
                for other in cells.get((cell[0] + offset_x, cell[1] + offset_y), []):
                    yield other, index
        cells.setdefault(cell, []).append(index)


def cluster_points(
    points: Sequence[tuple[float, float]], max_distance: float
) -> list[list[int]]:
    parents = list(range(len(points)))

    def find(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for left, right in _candidate_pairs(points, max_distance):
        if math.dist(points[left], points[right]) <= max_distance:
            left_root = find(left)
            right_root = find(right)
            if left_root != right_root:
                parents[right_root] = left_root

    groups: dict[int, list[int]] = {}
    for index in range(len(points)):
        groups.setdefault(find(index), []).append(index)
    return list(groups.values())


def cluster_aim_points(
    points: Sequence[tuple[float, float, float, float]],
    max_distance: float,
    max_angle_degrees: float,
) -> list[list[int]]:
    parents = list(range(len(points)))
    directions = [
        math.hypot(view_x, view_y) or None
        for _, _, view_x, view_y in points
    ]

    def find(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    minimum_dot = math.cos(math.radians(max_angle_degrees))
    for left, right in _candidate_pairs(
        [(point[0], point[1]) for point in points], max_distance
    ):
        left_point = points[left]
        right_point = points[right]
        left_length = directions[left]
        right_length = directions[right]
        if left_length is None or right_length is None:
            continue
        dot = (
            left_point[2] * right_point[2] + left_point[3] * right_point[3]
        ) / (left_length * right_length)
        if (
            math.dist(left_point[:2], right_point[:2]) <= max_distance
            and dot >= minimum_dot
        ):
            left_root = find(left)
            right_root = find(right)
            if left_root != right_root:
                parents[right_root] = left_root

    groups: dict[int, list[int]] = {}
    for index in range(len(points)):
        groups.setdefault(find(index), []).append(index)
    return list(groups.values())


def footprint_grid(
    bounds: tuple[float, float, float, float],
    positions: Sequence[tuple[float, float]],
    width: int = 96,
    height: int = 96,
) -> list[int]:
    min_x, min_y, max_x, max_y = bounds
    if width < 1 or height < 1 or min_x >= max_x or min_y >= max_y:
        raise ValueError("grid dimensions and map bounds must be positive")
    counts = [0] * (width * height)
    for x, y in positions:
        if not (min_x <= x <= max_x and min_y <= y <= max_y):
            continue
        column = min(width - 1, int((x - min_x) / (max_x - min_x) * width))
        row = min(height - 1, int((y - min_y) / (max_y - min_y) * height))
        counts[row * width + column] += 1
    peak = max(counts, default=0)
    if peak == 0:
        return counts
    scale = 255 / math.log1p(peak)
    return [round(math.log1p(count) * scale) for count in counts]