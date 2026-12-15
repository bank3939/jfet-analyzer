"""CLI entry point for the JFET analyzer (Lab 05).

Examples:
  python main.py transfer --idss 8 --vp -4
  python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.jfet_model import transfer_curve, validate_jfet_params
from src.self_bias import solve_self_bias


def cmd_transfer(args: argparse.Namespace) -> int:
    points = transfer_curve(args.idss, args.vp, step_v=args.step)

    print("Transfer Characteristic (N-channel JFET, Shockley model)")
    print(f"IDSS = {args.idss} mA, VP = {args.vp} V, step = {args.step} V")
    print()
    print(f"{'VGS (V)':>10} {'ID (mA)':>12} {'Region':>10}")
    print("-" * 36)
    for p in points:
        print(f"{p.vgs_v:>10.3f} {p.id_ma:>12.4f} {p.region:>10}")

    # Plot
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("\nmatplotlib not installed; skipping plot. Install with: python -m pip install matplotlib")
        return 0

    vgs = [p.vgs_v for p in points]
    ids = [p.id_ma for p in points]
    plt.figure(figsize=(7, 4.5))
    plt.plot(vgs, ids, marker="o", linewidth=1.8, markersize=3.5, color="#07766e")
    plt.title("N-channel JFET Transfer Characteristic")
    plt.xlabel("VGS (V)")
    plt.ylabel("ID (mA)")
    plt.grid(True, alpha=0.3)
    plt.xlim(min(vgs), max(vgs))
    plt.ylim(bottom=0)
    plt.tight_layout()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, dpi=150)
    print(f"\nPlot saved to: {out}")
    return 0


def cmd_bias(args: argparse.Namespace) -> int:
    result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)

    print("Self-Bias Q-Point (N-channel JFET)")
    print(
        f"Inputs: VDD={args.vdd} V, RD={args.rd} kOhm, RS={args.rs} kOhm, "
        f"IDSS={args.idss} mA, VP={args.vp} V"
    )
    print()
    print(f"IDQ  = {result.idq_ma:.6g} mA")
    print(f"VGSQ = {result.vgsq_v:.6g} V")
    print(f"VS   = {result.vs_v:.6g} V")
    print(f"VD   = {result.vd_v:.6g} V")
    print(f"VDSQ = {result.vdsq_v:.6g} V")
    print(f"Region/Status = {result.region}")
    print(f"Valid (model assumptions hold) = {result.valid}")
    if result.warning:
        print(f"\n{result.warning}")
    else:
        print("\nOK: Q-point is within model assumptions (saturation).")

    # Also show the self-bias line check: VGS should equal -IDQ*RS
    check_vgs = -result.idq_ma * args.rs
    print(f"\nCheck: -IDQ*RS = {check_vgs:.6g} V (should match VGSQ)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="N-channel JFET transfer & self-bias analyzer")
    sub = p.add_subparsers(dest="command", required=True)

    t = sub.add_parser("transfer", help="Plot/print transfer characteristic")
    t.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    t.add_argument("--vp", type=float, required=True, help="VP = VGS(off) in V (negative)")
    t.add_argument("--step", type=float, default=0.1, help="VGS step in V (default 0.1)")
    t.add_argument("--out", default="outputs/transfer_curve.png", help="Output plot path")
    t.set_defaults(func=cmd_transfer)

    b = sub.add_parser("bias", help="Solve self-bias Q-point")
    b.add_argument("--vdd", type=float, required=True, help="VDD in V")
    b.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    b.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    b.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    b.add_argument("--vp", type=float, required=True, help="VP = VGS(off) in V (negative)")
    b.set_defaults(func=cmd_bias)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    # Basic validation for shared params
    validate_jfet_params(args.idss, args.vp)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
