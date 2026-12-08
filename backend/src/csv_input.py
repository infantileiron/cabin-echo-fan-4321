import csv
import io
import json
import math
from hashlib import sha256

from src.business.profile import PROFILE
from src.business.units import normalize_radial

MAX_BYTES = 1024 * 1024
MAX_ROWS = 5000
FIELDS = {"case_id": "category", "cohort": "category", **PROFILE["fields"]}


def _parse_cell(value, kind):
    value = value.strip()
    if not value and kind.startswith("optional_"):
        return None
    if kind.endswith("number"):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("nonfinite number")
        return 0.0 if number == 0 else number
    if not value or len(value) > 150:
        raise ValueError("expected 1–150 characters")
    return value


def parse_csv(raw):
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    keys = reader.fieldnames or []
    required = {key for key, kind in FIELDS.items() if not kind.startswith("optional_")}
    if len(set(keys)) != len(keys) or set(keys) - FIELDS.keys() or required - set(keys):
        raise ValueError(f"unexpected or missing CSV columns; schema: {', '.join(FIELDS)}")
    records, ids = [], set()
    for row in reader:
        if len(records) == MAX_ROWS:
            raise ValueError(f"at most {MAX_ROWS} data rows are accepted")
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"line {reader.line_num}: wrong number of cells")
        cells = {}
        for key, kind in FIELDS.items():
            try:
                cells[key] = _parse_cell(row.get(key, ""), kind)
            except ValueError as error:
                raise ValueError(f"line {reader.line_num}, {key}: {error}") from error
        if cells["case_id"] in ids or cells["cohort"] not in {"history", "candidate"}:
            raise ValueError(f"line {reader.line_num}: duplicate case_id or invalid cohort")
        try:
            reading = normalize_radial(cells["radial_mm_s"], cells["radial_unit"])
        except ValueError as error:
            raise ValueError(f"line {reader.line_num}, radial_unit: {error}") from error
        # radial_mm_s 统一为 mm/s 口径规范值；原记值与单位随记录保留到交接清单。
        cells["radial_mm_s"] = reading.value_mm_s
        cells["radial_unit"] = reading.unit
        if cells["radial_original"] is None:
            cells["radial_original"] = reading.original
        if cells["radial_original_unit"] is None:
            cells["radial_original_unit"] = reading.unit
        ids.add(cells["case_id"])
        records.append(cells)
    if not records:
        raise ValueError("empty CSV")
    return records


def canonical_payload(rows):
    """规范化 JSON 载荷：排序键与 case_id，供内容哈希去重。"""
    return json.dumps(sorted(rows, key=lambda row: row["case_id"]), ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"), allow_nan=False)


def payload_checksum(rows):
    return sha256(canonical_payload(rows).encode("utf-8")).hexdigest()


def canonicalize(records):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(FIELDS), extrasaction="raise")
    writer.writeheader()
    writer.writerows(records)
    return parse_csv(buffer.getvalue().encode("utf-8"))
