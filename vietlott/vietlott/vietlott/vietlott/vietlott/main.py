"""CLI chính cho project vietlott-535 (parse, stats, generate, backtest, check)."""

import argparse
from pathlib import Path
import sys
from typing import List

from vietlott.analysis import (
    check_ticket_history,
    compute_frequencies,
    compute_number_scores,
    compute_overdue,
    compute_structure_stats,
)
from vietlott.backtest import run_backtest
from vietlott.generator import generate_candidates
from vietlott.parser import parse_draws


def _format_nums(nums: List[int]) -> str:
    """Định dạng danh sách số thành chuỗi 2 chữ số cách nhau bởi dấu phẩy."""
    return ", ".join(f"{n:02d}" for n in nums)


def _parse_user_main_str(raw: str) -> List[int]:
    """Chuyển chuỗi '1,4,8,9,10' hoặc '01 04 08 09 10' thành list 5 số nguyên."""
    parts = [p.strip() for p in raw.replace("-", ",").replace(" ", ",").split(",") if p.strip()]
    if len(parts) != 5:
        raise ValueError("Vui lòng nhập đúng 5 số chính (ví dụ: 01,04,08,09,10).")
    return [int(p) for p in parts]


def cmd_parse(file_path: Path) -> None:
    """Kiểm tra đọc file dữ liệu và tóm tắt số kỳ."""
    draws = parse_draws(file_path)
    print(f"Đọc thành công {len(draws)} kỳ từ '{file_path}'.")
    if draws:
        first, last = draws[0], draws[-1]
        print(
            f"Kỳ đầu: #{first.draw_id} ({first.draw_date.strftime('%d/%m/%Y')}) -> "
            f"[{_format_nums(first.main_numbers)}] | ĐB: {first.special_number:02d}"
        )
        print(
            f"Kỳ cuối: #{last.draw_id} ({last.draw_date.strftime('%d/%m/%Y')}) -> "
            f"[{_format_nums(last.main_numbers)}] | ĐB: {last.special_number:02d}"
        )


def cmd_stats(file_path: Path) -> None:
    """In thống kê tần suất, số gan, điểm ưu tiên và cấu trúc bộ số."""
    draws = parse_draws(file_path)
    freqs = compute_frequencies(draws)
    overdue = compute_overdue(draws)
    scores = compute_number_scores(draws)
    structure = compute_structure_stats(draws)

    print(f"=== THỐNG KÊ {len(draws)} KỲ VIETLOT 5/35 ===")

    top_hot = sorted(freqs["main"].items(), key=lambda x: (-x[1], x[0]))[:10]
    print("Top 10 số chính xuất hiện nhiều nhất:", ", ".join(f"{n:02d} ({c} lần)" for n, c in top_hot))

    top_gap = sorted(overdue["main"].items(), key=lambda x: (-x[1], x[0]))[:10]
    print("Top 10 số chính gan nhiều kỳ nhất:", ", ".join(f"{n:02d} ({g} kỳ)" for n, g in top_gap))

    top_special = sorted(freqs["special"].items(), key=lambda x: (-x[1], x[0]))[:5]
    print("Top 5 số đặc biệt xuất hiện nhiều nhất:", ", ".join(f"{n:02d} ({c} lần)" for n, c in top_special))

    top_score = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:10]
    print("Top 10 số điểm tổng hợp cao nhất:", ", ".join(f"{n:02d} ({s:.4f})" for n, s in top_score))

    print(
        f"Tổng 5 số chính: min={structure['sum_min']}, "
        f"max={structure['sum_max']}, trung bình={structure['sum_avg']}"
    )
    print("Phân bố số lẻ (trong 5 số):", structure["odd_distribution"])
    print("Phân bố số cao >=18 (trong 5 số):", structure["high_distribution"])
    print(
        "Top 5 cặp số chính hay đi cùng nhau:",
        ", ".join(f"{a:02d}-{b:02d} ({cnt})" for (a, b), cnt in structure["top_pairs"][:5]),
    )


def cmd_generate(file_path: Path, count: int, seed: int | None) -> None:
    """Sinh bộ số gợi ý theo thuật toán thống kê."""
    draws = parse_draws(file_path)
    candidates = generate_candidates(draws, count=count, seed=seed)
    print(f"=== GỢI Ý {len(candidates)} BỘ SỐ (DỰA TRÊN {len(draws)} KỲ) ===")
    for idx, (main_nums, special_num) in enumerate(candidates, start=1):
        print(
            f"Bộ {idx:02d}: [{_format_nums(main_nums)}] | ĐB: {special_num:02d} "
            f"(Tổng 5 số: {sum(main_nums)})"
        )
    print("Lưu ý: Thống kê lịch sử chỉ mang tính tham khảo/mô phỏng, không đảm bảo kết quả tương lai.")


def cmd_backtest(file_path: Path, window: int, picks: int, seed: int) -> None:
    """Chạy kiểm thử ngược trên dữ liệu lịch sử."""
    draws = parse_draws(file_path)
    res = run_backtest(draws, lookback_window=window, picks_per_draw=picks, seed=seed)
    print("=== KẾT QUẢ BACKTEST ===")
    print(f"Số kỳ đánh giá: {res.evaluated_draws}")
    print(f"Số bộ sinh mỗi kỳ: {res.picks_per_draw} (Tổng bộ đã kiểm thử: {res.total_picks})")
    print(f"Số lượng trùng số chính cao nhất trong 1 bộ: {res.best_main_hits}/5")
    print(f"Số lần trùng số đặc biệt: {res.special_hits}")
    print(f"Trung bình số chính khớp mỗi bộ: {res.avg_main_matches}")


def cmd_check(file_path: Path, main_str: str, special_num: int, min_match: int) -> None:
    """Kiểm tra lịch sử trùng khớp của một bộ số cụ thể."""
    draws = parse_draws(file_path)
    user_main = _parse_user_main_str(main_str)
    hits = check_ticket_history(
        draws,
        user_main=user_main,
        user_special=special_num,
        min_main_match=min_match,
    )
    print(
        f"Kiểm tra bộ số [{_format_nums(sorted(user_main))}] | ĐB: {special_num:02d} "
        f"qua {len(draws)} kỳ -> Tìm thấy {len(hits)} kỳ đạt điều kiện:"
    )
    for hit in hits:
        sp_text = "CÓ" if hit.special_matched else "Không"
        print(
            f"  - Kỳ #{hit.draw_id} ({hit.draw_date_str}): khớp {hit.main_count} số chính "
            f"[{_format_nums(hit.matched_main)}] | Trùng ĐB: {sp_text} "
            f"(KQ kỳ: [{_format_nums(hit.draw_main)}] | ĐB: {hit.draw_special:02d})"
        )


def build_parser() -> argparse.ArgumentParser:
    """Khởi tạo bộ phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        prog="vietlott-535",
        description="Công cụ phân tích, sinh số và kiểm thử Vietlott Lotto 5/35.",
    )
    parser.add_argument(
        "--file",
        default="data/raw.txt",
        help="Đường dẫn file dữ liệu thô (mặc định: data/raw.txt)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("parse", help="Kiểm tra dữ liệu đầu vào")
    subparsers.add_parser("stats", help="Thống kê tần suất, số gan và cấu trúc")

    gen_parser = subparsers.add_parser("generate", help="Sinh bộ số gợi ý")
    gen_parser.add_argument("-n", "--count", type=int, default=5, help="Số bộ số cần sinh")
    gen_parser.add_argument("--seed", type=int, default=None, help="Seed cố định để tái lập kết quả")

    bt_parser = subparsers.add_parser("backtest", help="Kiểm thử ngược thuật toán")
    bt_parser.add_argument("-w", "--window", type=int, default=200, help="Số kỳ gần nhất để backtest")
    bt_parser.add_argument("-p", "--picks", type=int, default=1, help="Số bộ số sinh mỗi kỳ")
    bt_parser.add_argument("--seed", type=int, default=42, help="Seed cố định cho backtest")

    chk_parser = subparsers.add_parser("check", help="Kiểm tra bộ số cá nhân trong lịch sử")
    chk_parser.add_argument("--main", required=True, help="5 số chính, ví dụ: 01,04,08,09,10")
    chk_parser.add_argument("--special", type=int, required=True, help="Số đặc biệt (1..12)")
    chk_parser.add_argument(
        "--min-match",
        type=int,
        default=2,
        help="Số lượng trùng số chính tối thiểu để liệt kê (mặc định: 2)",
    )

    return parser


def main(argv: List[str] | None = None) -> int:
    """Điểm vào chính của chương trình."""
    parser = build_parser()
    args = parser.parse_args(argv)
    data_path = Path(args.file)

    try:
        if args.command == "parse":
            cmd_parse(data_path)
        elif args.command == "stats":
            cmd_stats(data_path)
        elif args.command == "generate":
            cmd_generate(data_path, count=args.count, seed=args.seed)
        elif args.command == "backtest":
            cmd_backtest(data_path, window=args.window, picks=args.picks, seed=args.seed)
        elif args.command == "check":
            cmd_check(
                data_path,
                main_str=args.main,
                special_num=args.special,
                min_match=args.min_match,
            )
    except Exception as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
