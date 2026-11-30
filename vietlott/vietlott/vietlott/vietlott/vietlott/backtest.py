"""Kiểm thử ngược (backtest) chiến lược sinh số trên dữ liệu lịch sử 5/35."""

from dataclasses import dataclass
from typing import List, Sequence

from vietlott.generator import generate_candidates
from vietlott.parser import DrawRecord


@dataclass
class BacktestResult:
    """Kết quả kiểm thử ngược qua các kỳ quay."""

    evaluated_draws: int
    picks_per_draw: int
    total_picks: int
    best_main_hits: int
    special_hits: int
    avg_main_matches: float


def run_backtest(
    draws: Sequence[DrawRecord],
    lookback_window: int = 200,
    picks_per_draw: int = 1,
    seed: int = 42,
) -> BacktestResult:
    """
    Với mỗi kỳ từ `start_idx` đến cuối danh sách, dùng dữ liệu các kỳ trước đó
    để sinh bộ số và so sánh số lượng trùng khớp với kỳ thực tế.
    """
    total_draws = len(draws)
    if total_draws < 2:
        return BacktestResult(
            evaluated_draws=0,
            picks_per_draw=picks_per_draw,
            total_picks=0,
            best_main_hits=0,
            special_hits=0,
            avg_main_matches=0.0,
        )

    start_idx = max(1, total_draws - lookback_window)
    evaluated = 0
    total_picks = 0
    best_main_hits = 0
    special_hits = 0
    sum_matches = 0

    for idx in range(start_idx, total_draws):
        history_slice = draws[:idx]
        target = draws[idx]
        target_main_set = set(target.main_numbers)

        candidates = generate_candidates(
            history_slice,
            count=picks_per_draw,
            seed=seed + idx,
        )

        evaluated += 1
        for cand_main, cand_special in candidates:
            total_picks += 1
            matched = len(target_main_set.intersection(cand_main))
            sum_matches += matched
            if matched > best_main_hits:
                best_main_hits = matched
            if cand_special == target.special_number:
                special_hits += 1

    avg_matches = round(sum_matches / total_picks, 4) if total_picks > 0 else 0.0

    return BacktestResult(
        evaluated_draws=evaluated,
        picks_per_draw=picks_per_draw,
        total_picks=total_picks,
        best_main_hits=best_main_hits,
        special_hits=special_hits,
        avg_main_matches=avg_matches,
    )
