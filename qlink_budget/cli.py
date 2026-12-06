"""qlink-budget: entanglement link budget for modular fault-tolerant quantum computers."""
import argparse, json, sys
from .model import Link, Seam, plan


def main(argv=None):
    ap = argparse.ArgumentParser(prog="qlink-budget", description=__doc__)
    ap.add_argument("--scheme", choices=["two_photon", "single_photon"], default="two_photon")
    ap.add_argument("--attempt-rate", type=float, default=1e6, help="attempts/s per channel")
    ap.add_argument("--eta-emit", type=float, default=0.5)
    ap.add_argument("--eta-collect", type=float, default=0.5)
    ap.add_argument("--eta-detect", type=float, default=0.9)
    ap.add_argument("--fiber-km", type=float, default=0.01)
    ap.add_argument("--fidelity", type=float, default=0.97, help="fresh pair fidelity (two_photon)")
    ap.add_argument("--alpha", type=float, default=0.05, help="bright state population (single_photon)")
    ap.add_argument("--t2", type=float, default=0.01, help="memory T2 in seconds")
    ap.add_argument("--distance", type=int, default=25)
    ap.add_argument("--cycle", type=float, default=1e-6, help="QEC round time in seconds")
    ap.add_argument("--target", type=float, default=0.05, help="target Bell pair infidelity")
    ap.add_argument("--threshold", type=float, default=0.10)
    ap.add_argument("--fail-prob", type=float, default=1e-6)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    link = Link(a.scheme, a.attempt_rate, a.eta_emit, a.eta_collect, a.eta_detect, a.fiber_km, 0.2, a.fidelity, a.alpha, a.t2)
    seam = Seam(a.distance, a.cycle, 0, a.threshold, a.target, a.fail_prob)
    try:
        r = plan(link, seam)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if a.json:
        print(json.dumps(r, indent=2)); return 0 if r["ok"] else 1
    print(f"link efficiency {r['eta']:.4f}, success per attempt {r['p_success']:.3g}, fresh fidelity {r['fresh_fidelity']:.4f}")
    print(f"need {r['pairs_needed_per_round']} pairs every {a.cycle * 1e6:.3g} us "
          f"= {r['pairs_needed_per_round'] / a.cycle:.3g} pairs/s across the seam")
    for o in r["options"]:
        print(f"  distill x{o['distill_rounds']}: fidelity at use {o['fidelity']:.4f}, raw pairs per pair {o['raw_per_pair']:.2f}")
    if "channels" in r:
        c = r["chosen"]
        print(f"plan: {c['distill_rounds']} distillation round(s), {r['channels']} parallel channels "
              f"({r['pair_rate_per_channel_hz']:.3g} usable pairs/s each)")
    print(("OK: " if r["ok"] else "NOT OK: ") + r["reason"])
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
