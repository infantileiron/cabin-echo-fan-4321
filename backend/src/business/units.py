"""径向振动口径归一。

旧台架按毫米每秒（mm/s）记录，读数落在 0.5 至 3.2 之间；新台架按米每秒
（m/s）记录，径向只有旧档千分之一，读数均小于 0.01。两档量级不重叠，缺省
单位时可按读数确定性推断。所有计算统一在 mm/s 口径下进行，原始记值与单位
保留到交接清单。
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

MM_S = "mm/s"
M_S = "m/s"
UNITS = (MM_S, M_S)

# 两档不重叠：新台架 m/s 记值 < 0.01，旧台架 mm/s 记值 >= 0.5，取中点为界。
INFER_BOUNDARY = 0.1
# 与台架导出精度对齐，保证 m/s 与 mm/s 两种记法归一后逐位相同。
SCALE_DECIMALS = 3


@dataclass(frozen=True)
class RadialReading:
    value_mm_s: float
    unit: str
    original: float


def _quantize(value: Decimal) -> float:
    quant = Decimal(1).scaleb(-SCALE_DECIMALS)
    return float(value.quantize(quant, rounding=ROUND_HALF_UP))


def infer_unit(raw: float) -> str:
    """无显式单位时按量级推断口径；显式单位优先，不做猜测。"""
    return M_S if raw < INFER_BOUNDARY else MM_S


def normalize_radial(raw: float, unit: str | None) -> RadialReading:
    """把台架原记径向振动换算到 mm/s，并保留原记值与原单位。"""
    if unit is None:
        unit = infer_unit(raw)
    elif unit not in UNITS:
        raise ValueError(f"radial_unit 只接受 {MM_S} 或 {M_S}")
    decimal_raw = Decimal(str(raw))
    if unit == M_S:
        value_mm_s = _quantize(decimal_raw * Decimal(1000))
    else:
        value_mm_s = _quantize(decimal_raw)
    return RadialReading(value_mm_s=value_mm_s, unit=unit, original=raw)
