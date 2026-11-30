"""Đọc và chuẩn hóa dữ liệu kết quả Vietlott Lotto 5/35 từ file văn bản thô."""

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
import re
from typing import List


@dataclass(frozen=True)
class DrawRecord:
    """Đại diện cho một kỳ quay số Vietlott 5/35."""

    draw_date: date
    draw_id: str
    main_numbers: List[int]  # 5 số chính (1..35)
    special_number: int      # Số đặc biệt (1..12)


_DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_DRAW_ID_RE = re.compile(r"^\d{5}$")
_NUMBERS_RE = re.compile(r"^(\d{10})\|(\d{1,2})$")


def _parse_numbers_line(line: str, line_no: int) -> tuple[List[int], int]:
    """Tách chuỗi dạng '0104080910|11' thành 5 số chính và 1 số đặc biệt."""
    match = _NUMBERS_RE.match(line)
    if not match:
        raise ValueError(
            f"Dòng {line_no}: định dạng bộ số không hợp lệ '{line}' "
            f"(mong đợi dạng '0104080910|11')."
        )

    raw_main, raw_special = match.group(1), match.group(2)
    main_nums = [int(raw_main[i : i + 2]) for i in range(0, 10, 2)]
    special_num = int(raw_special)

    for num in main_nums:
        if not (1 <= num <= 35):
            raise ValueError(
                f"Dòng {line_no}: số chính {num} nằm ngoài khoảng 1..35."
            )

    if len(set(main_nums)) != 5:
        raise ValueError(
            f"Dòng {line_no}: 5 số chính không được trùng nhau ({main_nums})."
        )

    if not (1 <= special_num <= 12):
        raise ValueError(
            f"Dòng {line_no}: số đặc biệt {special_num} nằm ngoài khoảng 1..12."
        )

    return sorted(main_nums), special_num


def parse_draws(file_path: str | Path) -> List[DrawRecord]:
    """Đọc toàn bộ file data/raw.txt và trả về danh sách DrawRecord."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {path}")

    raw_lines = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if len(raw_lines) % 3 != 0:
        raise ValueError(
            f"Tổng số dòng hợp lệ ({len(raw_lines)}) không chia hết cho 3 "
            f"(mỗi kỳ gồm 3 dòng: ngày, mã kỳ, bộ số)."
        )

    records: List[DrawRecord] = []
    for idx in range(0, len(raw_lines), 3):
        date_str = raw_lines[idx]
        draw_id = raw_lines[idx + 1]
        numbers_str = raw_lines[idx + 2]

        if not _DATE_RE.match(date_str):
            raise ValueError(
                f"Dòng {idx + 1}: ngày không đúng định dạng dd/mm/yyyy ('{date_str}')."
            )
        draw_date = datetime.strptime(date_str, "%d/%m/%Y").date()

        if not _DRAW_ID_RE.match(draw_id):
            raise ValueError(
                f"Dòng {idx + 2}: mã kỳ phải là 5 chữ số ('{draw_id}')."
            )

        main_nums, special_num = _parse_numbers_line(numbers_str, idx + 3)
        records.append(
            DrawRecord(
                draw_date=draw_date,
                draw_id=draw_id,
                main_numbers=main_nums,
                special_number=special_num,
            )
        )

    return records
