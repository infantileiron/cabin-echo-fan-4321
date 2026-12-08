import resource
import time
from random import Random

from src.business.model import calculate
from src.csv_input import canonicalize

SPEEDS = (720, 960, 1200)
FAMILIES = ("cage-a", "cage-b")
TARGET_ROWS = 3000
BATCH_COUNT = 24
TIME_LIMIT_SECONDS = 30
MEMORY_LIMIT_MIB = 500


def _row(case_id, cohort, family, batch, rpm, velocity_mm_s, hz, dba, unit):
    radial = velocity_mm_s if unit == "mm/s" else round(velocity_mm_s / 1000, 6)
    return {
        "case_id": case_id, "cohort": cohort, "fan_family": family, "bench_batch": batch,
        "rpm": rpm, "radial_mm_s": radial, "peak_hz": hz, "sound_dba": dba,
        "radial_unit": unit, "radial_original": radial, "radial_original_unit": unit,
    }


def _build_three_thousand_sources():
    rng = Random(2026)
    rows = []
    batches = [f"SRC-{i:02d}" for i in range(BATCH_COUNT)]
    per_family_speed = {key: 0 for key in [(f, s) for f in FAMILIES for s in SPEEDS]}
    # 约 90% 历史参考，分摊到 24 个批次、两规格、三档位，口径交替
    history_target = TARGET_ROWS - 240
    seq = 0
    while sum(per_family_speed.values()) < history_target:
        family = FAMILIES[seq % len(FAMILIES)]
        speed = SPEEDS[(seq // len(FAMILIES)) % len(SPEEDS)]
        batch = batches[seq % BATCH_COUNT]
        unit = "m/s" if seq % 2 else "mm/s"
        velocity = round(rng.gauss(1.25, 0.2), 3)
        actual = speed + rng.randint(-15, 15)
        hz = round(actual / 60 * rng.gauss(1.3, 0.05), 3)
        dba = round(rng.gauss(50, 2.5), 2)
        rows.append(_row(f"H-{seq:05d}", "history", family, batch, actual,
                         velocity, hz, dba, unit))
        per_family_speed[(family, speed)] += 1
        seq += 1
    # 240 个候查件，两口径各半
    for k in range(240):
        family = FAMILIES[k % len(FAMILIES)]
        speed = SPEEDS[(k // len(FAMILIES)) % len(SPEEDS)]
        unit = "m/s" if k % 2 else "mm/s"
        velocity = round(rng.gauss(1.3, 0.3), 3)
        actual = speed + rng.randint(-10, 10)
        hz = round(actual / 60 * rng.gauss(1.3, 0.05), 3)
        dba = round(rng.gauss(51, 2.5), 2)
        rows.append(_row(f"K-{k:04d}", "candidate", family,
                         "BENCH-NEW" if unit == "m/s" else "BENCH-OLD",
                         actual, velocity, hz, dba, unit))
    assert len(rows) == TARGET_ROWS
    return canonicalize(rows)


def test_scale_3000_rows_within_time_and_memory():
    rows = _build_three_thousand_sources()
    assert len({row["bench_batch"] for row in rows
                if row["cohort"] == "history"}) == BATCH_COUNT
    start = time.perf_counter()
    result = calculate(rows, {})
    elapsed = time.perf_counter() - start
    peak_mib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    assert len(result["items"]) == 240
    assert elapsed < TIME_LIMIT_SECONDS
    assert peak_mib < MEMORY_LIMIT_MIB
