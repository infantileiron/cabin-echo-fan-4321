PROFILE = {
    "title": "辙鸣铁史馆·蒸汽客车送风机共振复验",
    "direction": "高斯混合密度与共振工况包络",
    "summary": (
        "辙鸣铁史馆四人电机维护组用非载客台架给复原车厢送风机划试运转包络。"
        "总振幅均值会掩盖不同转速台阶、历史稀疏读数容易被当成合格、空载异常和轴频共振常被记成同一类。"
        "交接单分别给维护组、台架复验员和试运转负责人。"
    ),
    "method": (
        "按相同转速台阶比较径向振动、峰频相对轴频和分贝；标准化参数只从拟合集得到。"
        "在独立台架批次估计高斯混合低密度阈值。先应用台架振动上限和共振门槛，再按参考覆盖划派。"
        "包络记录校准分位区间及联合密度门线，仅供模拟试验台复测。"
        "新台架按 m/s 记录、径向仅为旧档千分之一，入模前统一换算为 mm/s；"
        "同批可混排两种口径，交接清单保留台架原记值与原单位。"
    ),
    "workflow": [
        "07:40 导出台架批次 hvac-bench-am.csv 并按风机规格归档。",
        "08:00 确认参考批次 ID 和三个转速档，当前测试件保持候查。",
        "08:20 生成每规格及转速台阶的联合密度包络。",
        "08:25 查阅 CE-02 的轴频对齐和高振幅证据。",
        "08:30 给 CE-03 补排两次相同档位复验，CE-05 补参考批次。",
        "08:40 签发试运转和隔离两类交接行，保留版本与复验结果。",
    ],
    "fields": {
        "fan_family": "category", "bench_batch": "category", "rpm": "number",
        "radial_mm_s": "number", "peak_hz": "number", "sound_dba": "number",
        "radial_unit": "optional_category", "radial_original": "optional_number",
        "radial_original_unit": "optional_category",
    },
    "radial_units": {
        "units": ["mm/s", "m/s"],
        "default": "mm/s",
        "inference_boundary": 0.1,
        "note": (
            "radial_mm_s 始终为 mm/s 口径的规范值；radial_unit 为台架原记单位。"
            "缺省 radial_unit 时，原记值小于 0.1 判为 m/s（新台架，读数 < 0.01），"
            "否则判为 mm/s（旧档，读数 0.5–3.2）。radial_original 与 "
            "radial_original_unit 为交接清单的台架原记数，缺省与规范列一致。"
        ),
    },
    "options": {"tail_fraction": "校准尾部分位 0.03 至 0.30，默认 0.10"},
}
