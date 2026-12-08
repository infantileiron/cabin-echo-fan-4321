import csv
import io

import pytest

from src.csv_input import canonicalize, parse_csv, payload_checksum

FIELDNAMES = [
    "case_id", "cohort", "fan_family", "bench_batch", "rpm", "radial_mm_s",
    "peak_hz", "sound_dba", "radial_unit", "radial_original", "radial_original_unit",
]
LEGACY_FIELDNAMES = FIELDNAMES[:8]


def _csv(dicts, fieldnames=FIELDNAMES):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fieldnames)
    writer.writeheader()
    for data in dicts:
        writer.writerow({key: data.get(key, "") for key in fieldnames})
    return stream.getvalue().encode("utf-8")


def _base(**overrides):
    row = {
        "case_id": "C-1", "cohort": "history", "fan_family": "cage-a",
        "bench_batch": "B-01", "rpm": "960", "radial_mm_s": "1.31",
        "peak_hz": "20.7", "sound_dba": "47.7",
        "radial_unit": "", "radial_original": "", "radial_original_unit": "",
    }
    row.update(overrides)
    return row


def test_mixed_calibers_in_one_batch_normalize_to_mm_s():
    raw = _csv([
        _base(case_id="C-1", radial_mm_s="1.31", radial_unit="mm/s"),
        _base(case_id="C-2", radial_mm_s="0.00131", radial_unit="m/s"),
        _base(case_id="C-3", cohort="candidate", bench_batch="B-09",
              rpm="958", radial_mm_s="0.0027", peak_hz="15.9", sound_dba="55.0"),
    ])
    records = parse_csv(raw)
    by_id = {row["case_id"]: row for row in records}
    assert by_id["C-1"]["radial_mm_s"] == 1.31
    assert by_id["C-2"]["radial_mm_s"] == 1.31
    # 缺省单位：0.0027 < 0.1 推断为 m/s，换算为 2.7 mm/s
    assert by_id["C-3"]["radial_unit"] == "m/s"
    assert by_id["C-3"]["radial_mm_s"] == 2.7
    assert by_id["C-3"]["radial_original"] == 0.0027
    assert by_id["C-3"]["radial_original_unit"] == "m/s"


def test_handoff_keeps_bench_original_recording():
    raw = _csv([
        _base(cohort="candidate", bench_batch="B-12", radial_mm_s="0.00131",
              radial_unit="m/s", radial_original="0.00131",
              radial_original_unit="m/s"),
    ])
    row = parse_csv(raw)[0]
    assert row["radial_mm_s"] == 1.31
    assert row["radial_original"] == 0.00131
    assert row["radial_original_unit"] == "m/s"


def test_legacy_csv_without_unit_columns_defaults_to_mm_s():
    raw = _csv([_base()], fieldnames=LEGACY_FIELDNAMES)
    row = parse_csv(raw)[0]
    assert row["radial_mm_s"] == 1.31
    assert row["radial_unit"] == "mm/s"
    assert row["radial_original"] == 1.31
    assert row["radial_original_unit"] == "mm/s"


def test_caliber_switch_normalizes_core_quantity_but_keeps_original():
    legacy = parse_csv(_csv([
        _base(cohort="candidate", bench_batch="B-09", radial_mm_s="1.31",
              radial_unit="mm/s", radial_original="1.31",
              radial_original_unit="mm/s"),
    ]))[0]
    modern = parse_csv(_csv([
        _base(cohort="candidate", bench_batch="B-09", radial_mm_s="0.00131",
              radial_unit="m/s", radial_original="0.00131",
              radial_original_unit="m/s"),
    ]))[0]
    # 入模口径一致，台架原记仍按各自口径保留
    assert legacy["radial_mm_s"] == modern["radial_mm_s"] == 1.31
    assert legacy["radial_original"] == 1.31
    assert modern["radial_original"] == 0.00131
    assert (legacy["radial_original_unit"], modern["radial_original_unit"]) == ("mm/s", "m/s")


def test_reimport_same_file_is_idempotent_checksum():
    raw = _csv([
        _base(case_id="C-1", radial_mm_s="1.31", radial_unit="mm/s"),
        _base(case_id="C-2", cohort="candidate", bench_batch="B-12",
              radial_mm_s="0.00131", radial_unit="m/s"),
    ])
    first = canonicalize(parse_csv(raw))
    second = canonicalize(parse_csv(raw))
    # 同一天档重跑：规范化载荷与校验和稳定，去重不新增、不丢失
    assert first == second
    assert payload_checksum(first) == payload_checksum(second)
    assert len(first) == 2


def test_invalid_unit_rejected():
    raw = _csv([_base(radial_unit="in/s")])
    with pytest.raises(ValueError):
        parse_csv(raw)


def test_all_rows_get_disposition_fields_even_when_mixed():
    raw = _csv([
        _base(case_id="C-1", radial_mm_s="1.31"),
        _base(case_id="C-2", radial_mm_s="0.00131"),
    ])
    records = parse_csv(raw)
    assert len(records) == 2
    for row in records:
        assert row["radial_unit"] in {"mm/s", "m/s"}
        assert row["radial_original_unit"] == row["radial_unit"]
