"""Sinh bộ số gợi ý Vietlott Lotto 5/35 dựa trên điểm thống kê và cân bằng cấu trúc."""

import random
from typing import Dict, List, Sequence, Tuple

from vietlott.analysis import compute_frequencies, compute_number_scores
from vietlott.parser import DrawRecord


def _is_balanced_set(nums: List[int]) -> bool:
    """Kiểm tra bộ 5 số có cân bằng chẵn/lẻ và tổng nằm trong vùng phổ biến."""
    odd_count = sum(1 for n in nums if n % 2 == 1)
    total = sum(nums)
    # Ưu tiên bộ có 2 hoặc 3 số lẻ, tổng 5 số nằm trong [45..135]
    return odd_count in (2, 3) and 45 <= total <= 135


def generate_candidates(
    draws: Sequence[DrawRecord],
    count: int = 5,
    seed: int | None = None,
) -> List[Tuple[List[int], int]]:
    """
    Sinh `count` bộ số gợi ý gồm (5 số chính đã sắp xếp, 1 số đặc biệt).
    Sử dụng lấy mẫu có trọng số theo điểm số chính và tần suất số đặc biệt.
    """
    if count <= 0:
        return []

    rng = random.Random(seed)
    scores: Dict[int, float] = compute_number_scores(draws)
    special_freq: Dict[int, int] = compute_frequencies(draws)["special"]

    main_pool = list(range(1, 36))
    # Cộng thêm nền 0.05 để mọi số đều có xác suất được chọn
    main_weights = [max(0.05, scores.get(n, 0.05)) for n in main_pool]

    special_pool = list(range(1, 13))
    special_weights = [max(1, special_freq.get(n, 1)) for n in special_pool]

    results: List[Tuple[List[int], int]] = []
    seen_sets = set()
    attempts = 0
    max_attempts = count * 500

    while len(results) < count and attempts < max_attempts:
        attempts += 1
        picked_main: List[int] = []
        available_pool = list(main_pool)
        available_weights = list(main_weights)

        for _ in range(5):
            chosen = rng.choices(available_pool, weights=available_weights, k=1)[0]
            picked_main.append(chosen)
            idx = available_pool.index(chosen)
            available_pool.pop(idx)
            available_weights.pop(idx)

        picked_main.sort()
        key = tuple(picked_main)
        if key in seen_sets:
            continue

        if attempts < max_attempts // 2 and not _is_balanced_set(picked_main):
            continue

        picked_special = rng.choices(special_pool, weights=special_weights, k=1)[0]
        seen_sets.add(key)
        results.append((picked_main, picked_special))

    return results
