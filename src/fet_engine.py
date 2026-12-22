"""Unified N-channel FET DC bias engine for Lab 06.

Covers JFET, d-MOSFET, e-MOSFET with Fixed, Self, Voltage-Divider and
Drain-to-Gate Feedback bias (cases EE01-EE09).

Units convention: V, kOhm, mA (mA * kOhm = V), K in mA/V^2.
"""

from __future__ import annotations

from dataclasses import dataclass, field

DEVICES = {
    "jfet": "JFET (N-channel)",
    "dmosfet": "d-MOSFET (N-channel)",
    "emosfet": "e-MOSFET (N-channel)",
}

BIAS_METHODS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}

# Required coverage EE01-EE09 (values in V, kOhm, mA, mA/V^2)
PRESETS: dict[str, dict] = {
    "EE01": {"device": "jfet", "bias": "fixed", "VDD": 15, "RD": 2, "RS": 0,
             "IDSS": 8, "VP": -4, "VG": -2},
    "EE02": {"device": "jfet", "bias": "self", "VDD": 15, "RD": 2, "RS": 1,
             "IDSS": 8, "VP": -4},
    "EE03": {"device": "jfet", "bias": "divider", "VDD": 15, "RD": 1, "RS": 1,
             "IDSS": 8, "VP": -4, "R1": 400, "R2": 100},
    "EE04": {"device": "dmosfet", "bias": "fixed", "VDD": 15, "RD": 0.5, "RS": 0,
             "IDSS": 8, "VP": -4, "VG": 1},
    "EE05": {"device": "dmosfet", "bias": "self", "VDD": 15, "RD": 0.5, "RS": 1,
             "IDSS": 8, "VP": -4},
    "EE06": {"device": "dmosfet", "bias": "divider", "VDD": 15, "RD": 0.5, "RS": 0.2,
             "IDSS": 8, "VP": -4, "R1": 400, "R2": 100},
    "EE07": {"device": "emosfet", "bias": "fixed", "VDD": 15, "RD": 2, "RS": 0,
             "VT": 2, "K": 1, "VG": 4},
    "EE08": {"device": "emosfet", "bias": "divider", "VDD": 15, "RD": 2, "RS": 0.5,
             "VT": 2, "K": 0.5, "R1": 200, "R2": 100},
    "EE09": {"device": "emosfet", "bias": "feedback", "VDD": 12, "RD": 2, "RS": 0,
             "VT": 2, "K": 1},
}

ALLOWED_BIAS = {
    "jfet": ["fixed", "self", "divider"],
    "dmosfet": ["fixed", "self", "divider"],
    "emosfet": ["fixed", "divider", "feedback"],
}


@dataclass(frozen=True)
class BiasResult:
    device: str
    bias: str
    status: str  # "valid" | "cutoff" | "model_not_applicable" | "no_physical_root" | "invalid_input"
    valid: bool
    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    vg_v: float
    vs_v: float
    vd_v: float
    v_gg_or_vg0: float
    r_eff_kohm: float
    saturation_limit_v: float | None
    equations: list[str] = field(default_factory=list)
    warning: str | None = None
    roots_found: list[tuple[float, float]] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "device": self.device,
            "device_label": DEVICES[self.device],
            "bias": self.bias,
            "bias_label": BIAS_METHODS[self.bias],
            "status": self.status,
            "valid": self.valid,
            "IDQ_mA": self.idq_ma,
            "VGSQ_V": self.vgsq_v,
            "VDSQ_V": self.vdsq_v,
            "VG_V": self.vg_v,
            "VS_V": self.vs_v,
            "VD_V": self.vd_v,
            "Vbias0_V": self.v_gg_or_vg0,
            "Reff_kOhm": self.r_eff_kohm,
            "saturation_limit_V": self.saturation_limit_v,
            "equations": self.equations,
            "warning": self.warning,
            "roots_found": [{"VGS_V": v, "ID_mA": i} for v, i in self.roots_found],
        }


def _num(p: dict, key: str, default: float = 0.0) -> float:
    return float(p.get(key, default))


def validate_inputs(device: str, bias: str, p: dict) -> None:
    if device not in DEVICES:
        raise ValueError(f"Unknown FET device: {device}")
    if bias not in BIAS_METHODS:
        raise ValueError(f"Unknown bias method: {bias}")
    if bias not in ALLOWED_BIAS[device]:
        raise ValueError(f"Bias '{BIAS_METHODS[bias]}' is not taught/applicable for {DEVICES[device]}.")

    vdd, rd, rs = _num(p, "VDD"), _num(p, "RD"), _num(p, "RS")
    if vdd <= 0:
        raise ValueError("VDD ต้อง > 0 V")
    if rd < 0:
        raise ValueError("RD ต้อง >= 0 kΩ")
    if rs < 0:
        raise ValueError("RS ต้อง >= 0 kΩ")
    if bias == "self" and rs <= 0:
        raise ValueError("Self-Bias ต้องมี RS > 0 kΩ")

    if bias == "divider":
        if _num(p, "R1") <= 0 or _num(p, "R2") <= 0:
            raise ValueError("Voltage Divider ต้องมี R1 > 0 และ R2 > 0 kΩ")

    if device in ("jfet", "dmosfet"):
        if _num(p, "IDSS") <= 0:
            raise ValueError("IDSS ต้อง > 0 mA")
        if _num(p, "VP") >= 0:
            raise ValueError("VP = VGS(off) ต้อง < 0 V (N-channel)")
        if device == "jfet" and bias == "fixed" and _num(p, "VG") > 0:
            raise ValueError("JFET N-channel: VG > 0 V อยู่นอกโมเดล Gate reverse-bias ของ Lab นี้")
    else:
        if _num(p, "VT") <= 0:
            raise ValueError("VT ต้อง > 0 V (N-channel e-MOSFET)")
        if _num(p, "K") <= 0:
            raise ValueError("K ต้อง > 0 mA/V²")


def bias_relation(device: str, bias: str, p: dict) -> tuple[float, float, str]:
    """Return (Vbias0, Reff, bias_equation_text).

    Unified bias relation: VGS = Vbias0 - ID * Reff
    """
    vdd, rd, rs = _num(p, "VDD"), _num(p, "RD"), _num(p, "RS")
    if bias == "fixed":
        vg = _num(p, "VG")
        return vg, rs, f"VGS = VG − ID·RS = {vg:g} − ID·{rs:g}"
    if bias == "self":
        return 0.0, rs, f"VG ≈ 0, VGS = −ID·RS = −ID·{rs:g}"
    if bias == "divider":
        r1, r2 = _num(p, "R1"), _num(p, "R2")
        vg = vdd * r2 / (r1 + r2)
        return vg, rs, (
            f"VG = VDD·R2/(R1+R2) = {vdd:g}·{r2:g}/({r1:g}+{r2:g}) = {vg:.4g} V, "
            f"VGS = VG − ID·RS = {vg:.4g} − ID·{rs:g}"
        )
    # Drain-to-Gate feedback: IG≈0 => VG=VD, VGS = VD - VS = VDD - ID*(RD+RS)
    return vdd, rd + rs, f"VG ≈ VD, VGS = VDD − ID·(RD+RS) = {vdd:g} − ID·({rd:g}+{rs:g})"


def device_id(vgs: float, device: str, p: dict) -> float:
    """Device transfer current (mA) at VGS; assumes VGS inside device domain."""
    if device in ("jfet", "dmosfet"):
        idss, vp = _num(p, "IDSS"), _num(p, "VP")
        if vgs <= vp:
            return 0.0
        return idss * (1 - vgs / vp) ** 2
    vt, k = _num(p, "VT"), _num(p, "K")
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def device_domain(device: str, p: dict, vbias0: float) -> tuple[float, float]:
    """VGS domain for the device model in this lab."""
    vdd = _num(p, "VDD")
    hi = max(vdd, vbias0, 0.0) + (abs(_num(p, "VP")) if device in ("jfet", "dmosfet") else _num(p, "VT"))
    hi = min(hi, 100.0)
    if device in ("jfet", "dmosfet"):
        return _num(p, "VP"), hi
    return _num(p, "VT"), hi


def _find_roots(device: str, p: dict, vbias0: float, reff: float) -> list[tuple[float, float]]:
    """Find intersections of ID_device(VGS) with bias line via scan + bisection."""
    lo, hi = device_domain(device, p, vbias0)

    def g(vgs: float) -> float:
        if reff <= 0:
            return vgs - vbias0
        return device_id(vgs, device, p) - (vbias0 - vgs) / reff

    roots: list[tuple[float, float]] = []
    n = 4000
    xs = [lo + (hi - lo) * i / n for i in range(n + 1)]
    gs = [g(x) for x in xs]

    if abs(gs[0]) < 1e-9:
        roots.append((xs[0], device_id(xs[0], device, p)))
    for i in range(n):
        if gs[i] == 0:
            roots.append((xs[i], device_id(xs[i], device, p)))
        elif gs[i] * gs[i + 1] < 0:
            a, b, ga = xs[i], xs[i + 1], gs[i]
            for _ in range(100):
                m = (a + b) / 2
                gm = g(m)
                if abs(gm) < 1e-10 or (b - a) / 2 < 1e-10:
                    break
                if ga * gm < 0:
                    b = m
                else:
                    a, ga = m, gm
            vgs = (a + b) / 2
            roots.append((vgs, device_id(vgs, device, p)))

    # de-duplicate close roots
    unique: list[tuple[float, float]] = []
    for vgs, id_ma in roots:
        if id_ma <= 1e-7:
            continue  # leave cutoff boundary to the explicit cutoff branch
        if not any(abs(vgs - u[0]) < 1e-6 for u in unique):
            unique.append((vgs, id_ma))
    return unique


def solve(device: str, bias: str, params: dict) -> BiasResult:
    """Solve the DC Q-point and check operating-region validity."""
    p = {k: float(v) for k, v in params.items() if v not in (None, "")}
    try:
        validate_inputs(device, bias, p)
    except ValueError as exc:
        return BiasResult(device, bias, "invalid_input", False, 0, 0, _num(p, "VDD"),
                          0, 0, _num(p, "VDD"), 0, 0, None,
                          [str(exc)], str(exc), [])

    vdd, rd, rs = _num(p, "VDD"), _num(p, "RD"), _num(p, "RS")
    vbias0, reff, bias_eq = bias_relation(device, bias, p)

    if device in ("jfet", "dmosfet"):
        eq = f"ID = IDSS(1 − VGS/VP)² = {_num(p,'IDSS'):g}(1 − VGS/({_num(p,'VP'):g}))²"
        cutoff_v = _num(p, "VP")
        sat_expr = lambda vgs: vgs - _num(p, "VP")
        sat_text = "VDS ≥ VGS − VP"
    else:
        eq = f"ID = K(VGS − VT)² = {_num(p,'K'):g}(VGS − {_num(p,'VT'):g})²"
        cutoff_v = _num(p, "VT")
        sat_expr = lambda vgs: vgs - _num(p, "VT")
        sat_text = "VDS ≥ VGS − VT"

    equations = [eq, bias_eq]

    roots = _find_roots(device, p, vbias0, reff)
    valid_roots: list[dict] = []
    for vgs, id_ma in roots:
        vs = id_ma * rs
        vd = vdd - id_ma * rd
        vds = vdd - id_ma * (rd + rs)
        vg = vgs + vs
        sat_limit = sat_expr(vgs)
        ok = (id_ma > 1e-7 and vgs >= cutoff_v - 1e-9
              and vds >= sat_limit - 1e-7 and vds > 0)
        valid_roots.append(dict(vgs=vgs, id_ma=id_ma, vs=vs, vd=vd, vds=vds,
                                vg=vg, sat_limit=sat_limit, ok=ok))

    # Prefer the physical (saturation) root; if several, choose lowest ID
    good = sorted([r for r in valid_roots if r["ok"]], key=lambda r: r["id_ma"])
    if good:
        r = good[0]
        status, valid, warning = "valid", True, None
        equations.append(f"ตรวจ Region: VDS = {r['vds']:.4g} V ≥ VGS − V{'P' if device != 'emosfet' else 'T'} = {r['sat_limit']:.4g} V")
    elif roots:
        r = sorted(valid_roots, key=lambda r: abs(r["vds"] - r["sat_limit"]))[0]
        status, valid = "model_not_applicable", False
        warning = (
            f"WARNING: ไม่ผ่านเงื่อนไข Saturation ({sat_text}) "
            f"หรือ VDS ≤ 0 — ต้องใช้โมเดล Other Region และไม่ยืนยัน Q นี้ "
            f"(VDS={r['vds']:.4g} V, limit={r['sat_limit']:.4g} V)"
        )
        equations.append(f"ตรวจ Region ไม่ผ่าน: VDS = {r['vds']:.4g} V < {sat_text} = {r['sat_limit']:.4g} V")
    else:
        # Cutoff check: at ID = 0, bias line gives VGS = vbias0
        vgs0 = vbias0
        if vgs0 <= cutoff_v + 1e-9:
            vs, vd, vds, vg = 0.0, vdd, vdd, vgs0
            status, valid, warning = "cutoff", True, f"Cutoff: VGS = {vgs0:.4g} V ≤ {'VP' if device != 'emosfet' else 'VT'} = {cutoff_v:g} V → ID ≈ 0"
            equations.append(warning)
            return BiasResult(device, bias, status, valid, 0.0, vgs0, vds, vg, vs, vd,
                              vbias0, reff, None, equations, warning, [])
        status, valid = "no_physical_root", False
        warning = "ไม่มี Physical Root ที่ใช้ได้ในช่วงแบบจำลองของอุปกรณ์"
        return BiasResult(device, bias, status, valid, 0.0, vgs0, vdd, vgs0, 0.0, vdd,
                          vbias0, reff, None, equations, warning, [])

    return BiasResult(device, bias, status, valid, r["id_ma"], r["vgs"], r["vds"],
                      r["vg"], r["vs"], r["vd"], vbias0, reff, r["sat_limit"],
                      equations, warning, [(x[0], x[1]) for x in roots])


def graph_data(device: str, bias: str, params: dict, result: BiasResult) -> dict:
    """Return plot arrays for Transfer×Bias intersection and DC Drain Load Line."""
    p = {k: float(v) for k, v in params.items() if v not in (None, "")}
    vdd, rd, rs = _num(p, "VDD"), _num(p, "RD"), _num(p, "RS")
    lo, hi = device_domain(device, p, result.v_gg_or_vg0)
    # Show a sensible VGS window
    if device == "jfet":
        hi = min(hi, 0.0)
    elif device == "dmosfet":
        hi = min(hi, max(0.0, result.v_gg_or_vg0) + abs(_num(p, "VP")))
    else:
        hi = min(hi, max(_num(p, "VT"), result.v_gg_or_vg0) + _num(p, "VT"))

    n = 120
    vgs_list = [lo + (hi - lo) * i / n for i in range(n + 1)]
    transfer = [{"VGS": round(v, 5), "ID": round(device_id(v, device, p), 5)} for v in vgs_list]

    if result.r_eff_kohm > 0:
        bias_line = [
            {"VGS": round(lo, 5), "ID": round((result.v_gg_or_vg0 - lo) / result.r_eff_kohm, 5)},
            {"VGS": round(hi, 5), "ID": round((result.v_gg_or_vg0 - hi) / result.r_eff_kohm, 5)},
        ]
    else:
        bias_line = [
            {"VGS": result.v_gg_or_vg0, "ID": 0.0},
            {"VGS": result.v_gg_or_vg0, "ID": max(t["ID"] for t in transfer) * 1.15},
        ]

    r_tot = rd + rs
    id_max = vdd / r_tot if r_tot > 0 else max(t["ID"] for t in transfer) * 1.2
    load_line = [
        {"VDS": 0.0, "ID": round(id_max, 5)},
        {"VDS": round(vdd, 5), "ID": 0.0},
    ]

    return {
        "transfer": transfer,
        "bias_line": bias_line,
        "load_line": load_line,
        "q_transfer": {"VGS": round(result.vgsq_v, 5), "ID": round(result.idq_ma, 5)},
        "q_load": {"VDS": round(result.vdsq_v, 5), "ID": round(result.idq_ma, 5)},
        "domain": {"vgs_min": round(lo, 5), "vgs_max": round(hi, 5), "vdd": vdd, "id_max": round(id_max, 5)},
    }
