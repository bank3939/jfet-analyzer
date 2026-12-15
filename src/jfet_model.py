"""JFET transfer-characteristic model (N-channel, Shockley equation).

Units convention (used consistently across the project):
- current: mA
- voltage: V
- resistance: kOhm
With this convention, mA * kOhm = V.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TransferPoint:
    vgs_v: float
    id_ma: float
    region: str  # "active" | "cutoff"


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    """Validate JFET device parameters for this lab's N-channel model."""
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA (got {idss_ma}).")
    if vp_v >= 0:
        raise ValueError(
            f"VP (VGS(off)) must be negative for an N-channel JFET (got {vp_v} V)."
        )


def shockley_id(vgs_v: float, idss_ma: float, vp_v: float) -> TransferPoint:
    """Return drain current for a given VGS using the Shockley model.

    Model (valid when VP <= VGS <= 0): ID = IDSS * (1 - VGS/VP)^2
    - VGS <= VP: cutoff, ID approximated as 0 mA
    - VGS > 0: outside this lab's model scope (gate would be forward-biased)
    """
    validate_jfet_params(idss_ma, vp_v)

    if vgs_v > 0:
        raise ValueError(
            f"VGS={vgs_v} V is outside this lab model (must be <= 0 V for N-JFET self-bias use)."
        )
    if vgs_v <= vp_v:
        return TransferPoint(vgs_v=vgs_v, id_ma=0.0, region="cutoff")

    # VP is negative, so (1 - VGS/VP) is between 0 and 1 in the active range.
    id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
    return TransferPoint(vgs_v=vgs_v, id_ma=id_ma, region="active")


def transfer_curve(
    idss_ma: float,
    vp_v: float,
    vgs_start_v: float | None = None,
    vgs_stop_v: float = 0.0,
    step_v: float = 0.1,
) -> list[TransferPoint]:
    """Generate transfer-curve sample points from vgs_start_v to vgs_stop_v.

    Defaults to sweeping from VP to 0 V. Uses a simple loop (explicit samples).
    """
    validate_jfet_params(idss_ma, vp_v)
    if step_v <= 0:
        raise ValueError("step_v must be > 0.")

    start = vp_v if vgs_start_v is None else vgs_start_v
    if start < vp_v:
        raise ValueError(f"vgs_start_v ({start} V) must be >= VP ({vp_v} V).")
    if vgs_stop_v > 0:
        raise ValueError("vgs_stop_v must be <= 0 V for this lab model.")

    points: list[TransferPoint] = []
    vgs = start
    # Loop builds the data points explicitly (easy to inspect/debug).
    while vgs <= vgs_stop_v + 1e-9:
        vgs_clamped = min(vgs, vgs_stop_v)
        points.append(shockley_id(vgs_clamped, idss_ma, vp_v))
        vgs += step_v

    # Ensure the stop point is included exactly.
    if not points or abs(points[-1].vgs_v - vgs_stop_v) > 1e-9:
        points.append(shockley_id(vgs_stop_v, idss_ma, vp_v))
    return points
