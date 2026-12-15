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

    # Smooth curve for plotting
    smooth = transfer_curve(args.idss, args.vp, step_v=0.02)
    vgs = [p.vgs_v for p in smooth]
    ids = [p.id_ma for p in smooth]

    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.plot(vgs, ids, linewidth=2.4, color="#0b6b63", label="Shockley curve")

    # Mark IDSS (VGS=0, ID=IDSS)
    ax.scatter([0], [args.idss], color="#c0392b", zorder=5)
    ax.plot([min(vgs), 0], [args.idss, args.idss], color="#c0392b", linestyle="--", linewidth=1, alpha=0.45)
    ax.plot([0, 0], [0, args.idss], color="#c0392b", linestyle="--", linewidth=1, alpha=0.25)
    ax.annotate(f"IDSS = {args.idss:g} mA",
                xy=(0, args.idss), xytext=(-1.6, args.idss * 0.90),
                arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.2),
                color="#c0392b", fontsize=10)

    # Mark VP / VGS(off) (VGS=VP, ID=0)
    ax.scatter([args.vp], [0], color="#c0392b", zorder=5)
    ax.annotate(f"VP = VGS(off) = {args.vp:g} V",
                xy=(args.vp, 0), xytext=(args.vp + 0.35, args.idss * 0.18),
                arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.2),
                color="#c0392b", fontsize=10)

    # Self-bias load line and intersection (Q-point): ID = -VGS/RS
    q_vgs, q_id = args.q_vgs, args.q_id
    if args.rs is not None and args.rs > 0:
        # load line: from VGS=0,ID=0 to VGS=VP,ID=-VP/RS
        load_vgs = [args.vp, 0.0]
        load_id = [-args.vp / args.rs, 0.0]  # ID = -VGS/RS
        ax.plot(load_vgs, load_id, color="#8e44ad", linewidth=1.8, linestyle="-.", label=f"Load line (RS={args.rs:g} kΩ)")

        # compute intersection if not provided
        if q_vgs is None or q_id is None:
            lo, hi = args.vp, 0.0
            def g(x):
                return x + args.rs * args.idss * (1 - x / args.vp) ** 2
            g_lo = g(lo)
            for _ in range(200):
                mid = (lo + hi) / 2
                g_mid = g(mid)
                if abs(g_mid) < 1e-9 or (hi - lo) / 2 < 1e-9:
                    break
                if g_lo * g_mid < 0:
                    hi = mid
                else:
                    lo, g_lo = mid, g_mid
            q_vgs = (lo + hi) / 2
            q_id = args.idss * (1 - q_vgs / args.vp) ** 2

    # Optional/derived Q-point (intersection)
    if q_vgs is not None and q_id is not None:
        ax.scatter([q_vgs], [q_id], color="#1f4e79", zorder=6)
        ax.plot([q_vgs, q_vgs], [0, q_id], color="#1f4e79", linestyle="--", linewidth=1, alpha=0.6)
        ax.plot([min(vgs), q_vgs], [q_id, q_id], color="#1f4e79", linestyle="--", linewidth=1, alpha=0.6)
        ax.annotate(f"Q-point (intersection)\nVGSQ = {q_vgs:.3g} V\nIDQ = {q_id:.3g} mA",
                    xy=(q_vgs, q_id), xytext=(q_vgs + 0.45, q_id + args.idss * 0.10),
                    arrowprops=dict(arrowstyle="->", color="#1f4e79", lw=1.2),
                    color="#1f4e79", fontsize=10,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#1f4e79", alpha=0.85))

    ax.set_title("N-channel JFET Transfer Characteristic")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(min(vgs) - 0.3, max(vgs) + 0.3)
    ax.set_ylim(bottom=0, top=args.idss * 1.12)
    ax.legend(loc="upper left")
    fig.tight_layout()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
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
    t.add_argument("--rs", type=float, default=None, help="Optional RS (kOhm) to draw self-bias load line")
    t.add_argument("--q-vgs", type=float, default=None, help="Optional Q-point VGS (V) to mark")
    t.add_argument("--q-id", type=float, default=None, help="Optional Q-point ID (mA) to mark")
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
