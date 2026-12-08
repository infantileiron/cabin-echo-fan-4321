from random import Random

from src.business.model import calculate
from src.csv_input import canonicalize

SPEEDS = (720, 960, 1200)
FAMILIES = ("cage-a", "cage-b")


def _row(case_id, cohort, family, batch, rpm, velocity_mm_s, hz, dba, unit):
    radial = velocity_mm_s if unit == "mm/s" else round(velocity_mm_s / 1000, 6)
    return {
        "case_id": case_id, "cohort": cohort, "fan_family": family, "bench_batch": batch,
        "rpm": rpm, "radial_mm_s": radial, "peak_hz": hz, "sound_dba": dba,
        "radial_unit": unit, "radial_original": radial, "radial_original_unit": unit,
    }


def _mixed_dataset():
    rng = Random(771)
    rows = []
    # 24 个参考批，mm/s 与 m/s 两种口径交替混排
    for family in FAMILIES:
        for speed in SPEEDS:
            for batch in range(8):
                unit = "m/s" if batch % 2 else "mm/s"
                batch_id = f"REF-{family}-{speed}-{batch:02d}"
                for i in range(20):
                    velocity = round(rng.gauss(1.2 + 0.1 * FAMILIES.index(family), 0.18), 3)
                    actual = speed + rng.randint(-12, 12)
                    hz = round(actual / 60 * rng.gauss(1.3, 0.05), 3)
                    dba = round(rng.gauss(50, 3.0), 2)
                    rows.append(_row(f"H-{family}-{speed}-{batch:02d}-{i:02d}",
                                     "history", family, batch_id, actual,
                                     velocity, hz, dba, unit))
    # 候查件：每个风机每个档位一对，同风机两种口径
    for family in FAMILIES:
        for speed in SPEEDS:
            for j in range(3):
                velocity = round(rng.gauss(1.3, 0.25), 3)
                actual = speed + rng.randint(-10, 10)
                hz = round(actual / 60 * rng.gauss(1.3, 0.05), 3)
                dba = round(rng.gauss(51, 3.0), 2)
                rows.append(_row(f"K-{family}-{speed}-{j}-MM", "candidate", family,
                                 "BENCH-09", actual, velocity, hz, dba, "mm/s"))
                rows.append(_row(f"K-{family}-{speed}-{j}-MS", "candidate", family,
                                 "BENCH-12", actual, velocity, hz, dba, "m/s"))
    return canonicalize(rows)


def test_every_candidate_keeps_a_disposition_with_mixed_units():
    rows = _mixed_dataset()
    result = calculate(rows, {})
    items = result["items"]
    candidates = [row for row in rows if row["cohort"] == "candidate"]
    # 记录不丢失、无重复、每台都有去向
    assert len(items) == len(candidates)
    assert len({item["case_id"] for item in items}) == len(items)
    assert all(item["action"].strip() for item in items)
    assert result["metrics"]["envelopes"], "混合口径下仍应拟出包络"


def test_same_fan_caliber_switch_matches_density_and_action():
    rows = _mixed_dataset()
    result = calculate(rows, {})
    by_id = {item["case_id"]: item for item in result["items"]}
    for family in FAMILIES:
        for speed in SPEEDS:
            for j in range(3):
                legacy = by_id[f"K-{family}-{speed}-{j}-MM"]
                modern = by_id[f"K-{family}-{speed}-{j}-MS"]
                # 归一后同风机两种口径的联合密度与去向必须一致
                assert legacy["log_density"] == modern["log_density"]
                assert legacy["action"] == modern["action"]
                assert legacy["speed_level_rpm"] == modern["speed_level_rpm"]
                # 交接清单仍按台架原记数出
                assert legacy["radial_original_unit"] == "mm/s"
                assert modern["radial_original_unit"] == "m/s"
                assert modern["radial_mm_s"] == legacy["radial_mm_s"]


def test_new_bench_readings_no_longer_all_bounced():
    # 旧逻辑下 m/s 原值（<0.01）与旧档（0.5–3.2）混量纲，新台架几乎全被低密度打回；
    # 归一后两种口径应得到相同的去向分布，而非 m/s 一边倒。
    rows = _mixed_dataset()
    result = calculate(rows, {})
    by_id = {item["case_id"]: item for item in result["items"]}
    distributions = {"mm/s": {}, "m/s": {}}
    for item in result["items"]:
        unit = by_id[item["case_id"]]["radial_original_unit"]
        distributions[unit][item["action"]] = distributions[unit].get(item["action"], 0) + 1
    assert distributions["mm/s"] == distributions["m/s"]
