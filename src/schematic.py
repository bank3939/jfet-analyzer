"""Generate DC bias schematic SVGs matching the selected FET and bias circuit."""

from __future__ import annotations

from html import escape

from .fet_engine import DEVICES, BIAS_METHODS

WIRE = "#395f75"
ACTIVE = "#07766e"
INK = "#17344b"


def _res_label(label: str, value: float | None = None) -> str:
    """Resistor label with value in kOhm (units: V, kOhm, mA)."""
    return f"{label} = {value:g} kΩ" if value is not None else label


def _resistor_v(x: float, y1: float, y2: float, label: str, value: float | None = None) -> str:
    mid = (y1 + y2) / 2
    body_top, body_bot = mid - 20, mid + 20
    txt = _res_label(label, value)
    return (
        f'<path d="M{x} {y1}V{body_top}" stroke="{WIRE}" stroke-width="2.2" fill="none"/>'
        f'<rect x="{x-10}" y="{body_top}" width="20" height="{body_bot-body_top}" fill="#fff" stroke="{WIRE}" stroke-width="2.2"/>'
        f'<path d="M{x} {body_bot}V{y2}" stroke="{WIRE}" stroke-width="2.2" fill="none"/>'
        f'<text x="{x+17}" y="{mid+5}" fill="{INK}" font-size="14" font-weight="700">{escape(txt)}</text>'
    )


def _resistor_h(x1: float, x2: float, y: float, label: str, value: float | None = None) -> str:
    mid = (x1 + x2) / 2
    l, r = mid - 20, mid + 20
    txt = _res_label(label, value)
    return (
        f'<path d="M{x1} {y}H{l}" stroke="{WIRE}" stroke-width="2.2" fill="none"/>'
        f'<rect x="{l}" y="{y-10}" width="{r-l}" height="20" fill="#fff" stroke="{WIRE}" stroke-width="2.2"/>'
        f'<path d="M{r} {y}H{x2}" stroke="{WIRE}" stroke-width="2.2" fill="none"/>'
        f'<text x="{mid}" y="{y-17}" fill="{INK}" font-size="14" font-weight="700" text-anchor="middle">{escape(txt)}</text>'
    )


def _ground(x: float, y: float) -> str:
    return (
        f'<path d="M{x} {y}V{y+7}M{x-12} {y+7}H{x+12}M{x-8} {y+12}H{x+8}M{x-4} {y+17}H{x+4}" '
        f'stroke="{WIRE}" stroke-width="2" fill="none"/>'
    )


def _fet_symbol(device: str, x: float = 430, d_y: float = 145, s_y: float = 255, g_x: float = 358) -> str:
    mid = (d_y + s_y) / 2
    parts: list[str] = []
    if device == "jfet":
        # Solid channel; gate touches channel with arrow pointing INTO N-channel
        parts.append(f'<path d="M{x} {d_y}V{s_y}" stroke="{WIRE}" stroke-width="3.4" fill="none"/>')
        parts.append(f'<path d="M{g_x} {mid}H{x}" stroke="{WIRE}" stroke-width="2.4" fill="none"/>')
        parts.append(f'<path d="M{x-16} {mid-6}L{x-1} {mid}L{x-16} {mid+6}Z" fill="{WIRE}"/>')
    else:
        # Oxide gap between gate and channel
        parts.append(f'<path d="M{g_x} {mid}H{x-12}" stroke="{WIRE}" stroke-width="2.4" fill="none"/>')
        if device == "dmosfet":
            # Depletion: physically doped (solid) channel
            parts.append(f'<path d="M{x} {d_y}V{s_y}" stroke="{WIRE}" stroke-width="3" fill="none"/>')
        else:
            # Enhancement: no channel at VGS=0 (broken segments)
            for a, b in ((d_y, d_y + 28), (mid - 14, mid + 14), (s_y - 28, s_y)):
                parts.append(f'<path d="M{x} {a}V{b}" stroke="{WIRE}" stroke-width="3" fill="none"/>')
            parts.append(f'<path d="M{x-8} {d_y+28}V{s_y-28}" stroke="{ACTIVE}" stroke-width="2" stroke-dasharray="5 5"/>')
        parts.append(f'<path d="M{x-24} {mid-6}L{x-9} {mid}L{x-24} {mid+6}Z" fill="{WIRE}"/>')
    parts.append(f'<text x="{x+14}" y="{d_y+10}" fill="{INK}" font-size="14" font-weight="700">D</text>')
    parts.append(f'<text x="{x+14}" y="{s_y+4}" fill="{INK}" font-size="14" font-weight="700">S</text>')
    parts.append(f'<text x="{g_x-18}" y="{mid-8}" fill="{INK}" font-size="14" font-weight="700">G</text>')
    return "".join(parts)


def build_schematic(device: str, bias: str, params: dict) -> str:
    p = {k: float(v) for k, v in params.items() if v not in (None, "")}
    vdd = p.get("VDD", 15.0)
    rd = p.get("RD", 0.0)
    rs = p.get("RS", 0.0)
    r1, r2 = p.get("R1", 0.0), p.get("R2", 0.0)
    vg = p.get("VG", 0.0)

    x, g_x, d_y, s_y = 430, 358, 145, 255
    parts = [
        '<svg viewBox="0 0 620 400" xmlns="http://www.w3.org/2000/svg" role="img" '
        'aria-label="DC bias schematic" style="width:100%;height:auto;font-family:Tahoma,Arial,sans-serif">',
        '<rect width="620" height="400" fill="#f7fafc"/>',
        f'<text x="20" y="30" fill="{INK}" font-size="16" font-weight="700">'
        f'{escape(DEVICES[device])} · {escape(BIAS_METHODS[bias])}</text>',
        # VDD terminal and RD
        f'<circle cx="{x}" cy="52" r="4" fill="{WIRE}"/>',
        f'<text x="{x}" y="42" fill="{INK}" font-size="14" font-weight="700" text-anchor="middle">+VDD = {vdd:g} V</text>',
        _resistor_v(x, 56, d_y, "RD", rd),
        _fet_symbol(device, x, d_y, s_y, g_x),
    ]

    # Source resistor + ground
    if rs > 0:
        parts.append(_resistor_v(x, s_y, 340, "RS", rs))
        parts.append(_ground(x, 340))
    else:
        parts.append(f'<path d="M{x} {s_y}V340" stroke="{WIRE}" stroke-width="2.2" fill="none"/>')
        parts.append(_ground(x, 340))

    if bias == "fixed":
        parts.append(_resistor_h(180, g_x, 200, "RG", None))
        parts.append(f'<circle cx="160" cy="200" r="4" fill="{WIRE}"/>')
        parts.append(f'<text x="155" y="190" fill="{INK}" font-size="14" font-weight="700" text-anchor="end">VG = {vg:g} V</text>')
        parts.append(f'<text x="150" y="222" fill="#486275" font-size="12" text-anchor="middle">Gate supply (IG ≈ 0)</text>')
    elif bias == "self":
        parts.append(f'<path d="M{g_x} 200H280" stroke="{WIRE}" stroke-width="2.2" fill="none"/>')
        parts.append(_resistor_v(280, 200, 340, "RG", None))
        parts.append(_ground(280, 340))
    elif bias == "divider":
        # top rail from VDD node to divider column x=280
        parts.append(f'<path d="M{x} 52H280V72" stroke="{WIRE}" stroke-width="2.2" fill="none"/>')
        parts.append(_resistor_v(280, 72, 200, "R1", r1))
        parts.append(f'<path d="M280 200H{g_x}" stroke="{WIRE}" stroke-width="2.2" fill="none"/>')
        parts.append(_resistor_v(280, 200, 340, "R2", r2))
        parts.append(_ground(280, 340))
    elif bias == "feedback":
        parts.append(f'<path d="M{x} {d_y}H280V200" stroke="{WIRE}" stroke-width="2.2" fill="none"/>')
        parts.append(_resistor_h(280, g_x, 200, "RG", None))
        parts.append(f'<text x="250" y="172" fill="#486275" font-size="12">Drain → Gate feedback</text>')

    parts.append('<text x="20" y="382" fill="#486275" font-size="12">'
                 'IG ≈ 0 · N-channel DC model · units: V, kΩ, mA</text>')
    parts.append('</svg>')
    return "".join(parts)
