"""Thống kê tần suất, số gan, cấu trúc bộ số và kiểm tra lịch sử trúng số."""

from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence

from vietlott.parser import DrawRecord


@dataclass
class MatchHit:
    """Thông tin một kỳ có trùng khớp với bộ số cần kiểm tra."""

    draw_id: str
    draw_date_str: str
    matched_main: List[int]
    main_count: int
    special_matched: bool
    draw_main: List[int]
    draw_special: int


def compute_frequencies(draws: Sequence[DrawRecord]) -> Dict[str, Dict[int, int]]:
    """Tính tần suất xuất hiện của số chính (1..35) và số đặc biệt (1..12)."""
    main_freq: Dict[int, int] = {n: 0 for n in range(1, 36)}
    special_freq: Dict[int, int] = {n: 0 for n in range(1, 13)}

    for draw in draws:
        for num in draw.main_numbers:
            main_freq[num] += 1
        special_freq[draw.special_number] += 1

    return {"main": main_freq, "special": special_freq}


def compute_overdue(draws: Sequence[DrawRecord]) -> Dict[str, Dict[int, int]]:
    """
    Tính số kỳ gan (số kỳ chưa xuất hiện tính từ kỳ mới nhất trở về trước).
    Nếu số xuất hiện ở kỳ cuối cùng thì số kỳ gan là 0;
    nếu chưa từng xuất hiện thì trả về len(draws).
    """
    total = len(draws)
    main_overdue: Dict[int, int] = {}
    special_overdue: Dict[int, int] = {}

    for n in range(1, 36):
        gap = 0
        found = False
        for draw in reversed(draws):
            if n in draw.main_numbers:
                found = True
                break
            gap += 1
        main_overdue[n] = gap if found else total

    for n in range(1, 13):
        gap = 0
        found = False
        for draw in reversed(draws):
            if draw.special_number == n:
                found = True
                break
            gap += 1
        special_overdue[n] = gap if found else total

    return {"main": main_overdue, "special": special_overdue}


def compute_structure_stats(draws: Sequence[DrawRecord]) -> Dict[str, object]:
    """Thống kê chẵn/lẻ, cao/thấp (1-17 vs 18-35), tổng 5 số chính và cặp số đi kèm."""
    odd_counts: Counter[int] = Counter()
    high_counts: Counter[int] = Counter()
    sum_values: List[int] = []
    pair_counts: Counter[tuple[int, int]] = Counter()

    for draw in draws:
        nums = draw.main_numbers
        odd = sum(1 for x in nums if x % 2 == 1)
        high = sum(1 for x in nums if x >= 18)
        odd_counts[odd] += 1
        high_counts[high] += 1
        sum_values.append(sum(nums))

        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                pair_counts[(nums[i], nums[j])] += 1

    avg_sum = round(sum(sum_values) / len(sum_values), 2) if sum_values else 0.0
    min_sum = min(sum_values) if sum_values else 0
    max_sum = max(sum_values) if sum_values else 0

    return {
        "odd_distribution": dict(sorted(odd_counts.items())),
        "high_distribution": dict(sorted(high_counts.items())),
        "sum_min": min_sum,
        "sum_max": max_sum,
        "sum_avg": avg_sum,
        "top_pairs": pair_counts.most_common(10),
    }


def compute_number_scores(draws: Sequence[DrawRecord]) -> Dict[int, float]:
    """
    Tính điểm ưu tiên cho từng số chính (1..35) dựa trên:
    - Tần suất chuẩn hóa (trọng số 0.60)
    - Độ gan chuẩn hóa (trọng số 0.40)
    """
    if not draws:
        return {n: 0.0 for n in range(1, 36)}

    freqs = compute_frequencies(draws)["main"]
    overdue = compute_overdue(draws)["main"]

    max_freq = max(freqs.values()) or 1
    max_gap = max(overdue.values()) or 1

    scores: Dict[int, float] = {}
    for n in range(1, 36):
        norm_freq = freqs[n] / max_freq
        norm_gap = overdue[n] / max_gap
        score = round(0.60 * norm_freq + 0.40 * norm_gap, 4)
        scores[n] = score

    return scores


def check_ticket_history(
    draws: Sequence[DrawRecord],
    user_main: Iterable[int],
    user_special: int,
    min_main_match: int = 2,
) -> List[MatchHit]:
    """
    Kiểm tra bộ số người dùng đã xuất hiện / khớp bao nhiêu số chính và số đặc biệt
    trong lịch sử các kỳ quay.
    """
    target_main = sorted({int(x) for x in user_main})
    if len(target_main) != 5 or any(not (1 <= x <= 35) for x in target_main):
        raise ValueError("Bộ số chính kiểm tra phải gồm 5 số khác nhau trong khoảng 1..35.")
    if not (1 <= int(user_special) <= 12):
        raise ValueError("Số đặc biệt kiểm tra phải nằm trong khoảng 1..12.")

    target_set = set(target_main)
    hits: List[MatchHit] = []

    for draw in draws:
        matched = sorted(target_set.intersection(draw.main_numbers))
        sp_match = draw.special_number == int(user_special)
        if len(matched) >= min_main_match or (len(matched) >= 1 and sp_match):
            hits.append(
                MatchHit(
                    draw_id=draw.draw_id,
                    draw_date_str=draw.draw_date.strftime("%d/%m/%Y"),
                    matched_main=matched,
                    main_count=len(matched),
                    special_matched=sp_match,
                    draw_main=draw.main_numbers,
                    draw_special=draw.special_number,
                )
            )

    return hits
