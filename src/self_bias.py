"""N-channel JFET self-bias DC operating-point solver.

Circuit (self-bias):
- Gate grounded through RG (IG ~ 0) => VG ~ 0 V
- VS = ID * RS
- VGS = VG - VS = -ID * RS
- VD = VDD - ID * RD
- VDS = VDD - ID * (RD + RS)

Units convention: mA, kOhm, V (so mA*kOhm = V).
"""

from __future__ import annotations

from dataclasses import dataclass

from .jfet_model import shockley_id, validate_jfet_params


@dataclass(frozen=True)
class BiasResult:
    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    vd_v: float
    vs_v: float
    region: str  # "saturation" | "not_saturation" | "cutoff" | "invalid"
    valid: bool
    warning: str | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "IDQ_mA": self.idq_ma,
            "VGSQ_V": self.vgsq_v,
            "VDSQ_V": self.vdsq_v,
            "VD_V": self.vd_v,
            "VS_V": self.vs_v,
            "region": self.region,
            "valid": self.valid,
            "warning": self.warning,
        }


def _validate_bias_inputs(vdd_v: float, rd_kohm: float, rs_kohm: float) -> None:
    if vdd_v <= 0:
        raise ValueError(f"VDD must be > 0 V (got {vdd_v}).")
    if rd_kohm < 0 or rs_kohm <= 0:
        raise ValueError(
            f"RD must be >= 0 kOhm and RS must be > 0 kOhm (got RD={rd_kohm}, RS={rs_kohm})."
        )


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
    *,
    tol_v: float = 1e-9,
    max_iter: int = 200,
) -> BiasResult:
    """Solve the self-bias Q-point by bisection on VGS in [VP, 0].

    We solve g(VGS) = VGS + RS*IDSS*(1 - VGS/VP)^2 = 0.
    Root is accepted only if it is physically valid for this model:
    - VP <= VGSQ <= 0
    - VDSQ >= VGSQ - VP (saturation/pinch-off condition for N-JFET, ideal model)
    """
    validate_jfet_params(idss_ma, vp_v)
    _validate_bias_inputs(vdd_v, rd_kohm, rs_kohm)

    def g(vgs_v: float) -> float:
        # Shockley current at this VGS (active region)
        id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
        return vgs_v + rs_kohm * id_ma  # VGS + ID*RS = 0 at solution

    lo, hi = vp_v, 0.0  # VP is negative
    g_lo, g_hi = g(lo), g(hi)
    # g(lo)=VP < 0, g(hi)=RS*IDSS > 0, so a sign change is expected.

    if g_lo == 0:
        vgsq = lo
    elif g_hi == 0:
        vgsq = hi
    elif g_lo * g_hi > 0:
        return BiasResult(
            idq_ma=0.0,
            vgsq_v=vp_v,
            vdsq_v=vdd_v,
            vd_v=vdd_v,
            vs_v=0.0,
            region="invalid",
            valid=False,
            warning="No sign change found in [VP, 0]; cannot solve a physical self-bias root.",
        )
    else:
        vgsq = (lo + hi) / 2.0
        for _ in range(max_iter):
            vgsq = (lo + hi) / 2.0
            g_mid = g(vgsq)
            if abs(g_mid) < tol_v or (hi - lo) / 2 < tol_v:
                break
            if g_lo * g_mid < 0:
                hi, g_hi = vgsq, g_mid
            else:
                lo, g_lo = vgsq, g_mid

    point = shockley_id(vgsq, idss_ma, vp_v)
    idq = point.id_ma
    vs = idq * rs_kohm
    vd = vdd_v - idq * rd_kohm
    vds = vdd_v - idq * (rd_kohm + rs_kohm)

    # Physical/model checks
    if not (vp_v <= vgsq <= 0):
        return BiasResult(idq, vgsq, vds, vd, vs, "invalid", False,
                          "Solved VGS is outside [VP, 0]; not a valid physical root.")

    saturation_limit = vgsq - vp_v  # for N-JFET, need VDS >= VGS - VP
    if vds < 0:
        return BiasResult(idq, vgsq, vds, vd, vs, "not_saturation", False,
                          f"WARNING: VDS={vds:.4g} V is negative; check bias/resistor values.")

    if vds < saturation_limit:
        return BiasResult(
            idq,
            vgsq,
            vds,
            vd,
            vs,
            "not_saturation",
            False,
            (
                f"WARNING: Model not applicable (triode/ohmic region). "
                f"Need VDS >= VGS-VP ({saturation_limit:.4g} V) but got VDS={vds:.4g} V."
            ),
        )

    return BiasResult(idq, vgsq, vds, vd, vs, "saturation", True, None)
