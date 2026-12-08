import pytest

from src.business.units import (
    INFER_BOUNDARY,
    MM_S,
    M_S,
    infer_unit,
    normalize_radial,
)


def test_infer_unit_uses_non_overlapping_ranges():
    # 新台架 m/s 读数均小于 0.01
    assert infer_unit(0.00131) == M_S
    assert infer_unit(0.0005) == M_S
    # 旧档 mm/s 读数在 0.5 至 3.2 之间
    assert infer_unit(0.5) == MM_S
    assert infer_unit(3.2) == MM_S
    assert infer_unit(INFER_BOUNDARY) == MM_S


def test_mps_is_one_thousandth_and_normalizes_to_mm_s():
    reading = normalize_radial(0.00131, M_S)
    assert reading.unit == M_S
    assert reading.original == 0.00131
    assert reading.value_mm_s == 1.31


def test_mm_s_passes_through_quantized():
    reading = normalize_radial(1.31, MM_S)
    assert reading.unit == MM_S
    assert reading.value_mm_s == 1.31
    assert reading.original == 1.31


def test_caliber_switch_identical_normalized_value():
    # 同一风机同一物理量，两种口径记法归一后逐位相同
    legacy = normalize_radial(1.31, MM_S)
    modern = normalize_radial(0.00131, M_S)
    assert legacy.value_mm_s == modern.value_mm_s


@pytest.mark.parametrize("raw", [0.0008, 0.00999, 0.5, 1.7, 3.2])
def test_default_unit_matches_explicit(raw):
    inferred = normalize_radial(raw, None)
    explicit = normalize_radial(raw, inferred.unit)
    assert inferred.unit == explicit.unit
    assert inferred.value_mm_s == explicit.value_mm_s


def test_explicit_unit_overrides_inference():
    # 显式单位优先，即使量级落在推断另一侧也不猜测
    reading = normalize_radial(0.002, MM_S)
    assert reading.unit == MM_S
    assert reading.value_mm_s == 0.002


def test_invalid_unit_rejected():
    with pytest.raises(ValueError):
        normalize_radial(1.0, "in/s")
