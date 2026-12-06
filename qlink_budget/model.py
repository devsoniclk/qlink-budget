"""Link budget for a seam between two surface-code modules.

A distance-d surface code patch split across two modules needs about d Bell
pairs across the seam in every QEC round (one per stabilizer that crosses it).
Ramette, Sinclair, Breuckmann and Vuletic (npj Quantum Inf. 10, 58, 2024;
arXiv:2302.01296) show the seam tolerates far noisier Bell pairs than the bulk
tolerates gates, with a threshold near 10% Bell pair infidelity, but only if the
pairs arrive in time, every round.

Heralded entanglement models:
  two_photon    Barrett-Kok style: p = eta^2 / 2, high fidelity
  single_photon Cabrillo style:   p = 2 * alpha * eta, fidelity ~ 1 - alpha
Memories decohere toward the maximally mixed state with time constant T2.
Distillation uses the BBPSSW recurrence on Werner states (Bennett et al., PRL 76, 722, 1996).
"""
from dataclasses import dataclass
import math


@dataclass
class Link:
    scheme: str = "two_photon"
    attempt_rate_hz: float = 1e6       # attempts per second per channel
    eta_emit: float = 0.5              # emission into the right mode
    eta_collect: float = 0.5           # collection / coupling
    eta_detect: float = 0.9
    fiber_km: float = 0.01
    fiber_db_per_km: float = 0.2
    fidelity0: float = 0.97            # fidelity of a fresh heralded pair (two_photon)
    alpha: float = 0.05                # bright-state population (single_photon)
    t2_s: float = 0.01                 # memory coherence time


@dataclass
class Seam:
    distance: int = 25
    cycle_s: float = 1e-6              # QEC round time
    pairs_per_round: int = 0           # 0 = use distance
    threshold_infidelity: float = 0.10
    target_infidelity: float = 0.05    # design margin below threshold
    fail_prob: float = 1e-6            # allowed chance a round runs short of pairs
    max_distill: int = 3


def eta(link: Link):
    return link.eta_emit * link.eta_collect * link.eta_detect * 10 ** (-link.fiber_km * link.fiber_db_per_km / 10)


def success_prob(link: Link):
    e = eta(link)
    if link.scheme == "two_photon":
        return e * e / 2, link.fidelity0
    if link.scheme == "single_photon":
        return min(1.0, 2 * link.alpha * e), 1 - link.alpha
    raise ValueError("scheme must be two_photon or single_photon")


def decohere(F, t, t2):
    return 0.25 + (F - 0.25) * math.exp(-t / t2)


def werner_distill(F):
    """One BBPSSW round on two Werner pairs: returns (F_out, success probability)."""
    e = (1 - F) / 3
    ps = F * F + 2 * F * e + 5 * e * e
    return (F * F + e * e) / ps, ps


def _binom_tail_ge(n, p, k):
    """P[Binomial(n, p) >= k], exact for small n, normal approximation beyond."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if n <= 4000:
        lp, lq = math.log(p) if p > 0 else -math.inf, math.log1p(-p) if p < 1 else -math.inf
        tot = 0.0
        for i in range(k, n + 1):
            lc = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
            tot += math.exp(lc + i * lp + (n - i) * lq) if p not in (0, 1) else (1.0 if (p == 1 and i == n) else 0.0)
        return min(1.0, tot)
    mu, sd = n * p, math.sqrt(n * p * (1 - p)) or 1e-12
    z = (k - 0.5 - mu) / sd
    return 0.5 * math.erfc(z / math.sqrt(2))


def plan(link: Link, seam: Seam):
    p, F0 = success_prob(link)
    need = seam.pairs_per_round or seam.distance
    attempts = link.attempt_rate_hz * seam.cycle_s
    # pairs wait on average half a round in memory before use
    wait = seam.cycle_s / 2
    options = []
    F, cost, psucc = F0, 1.0, 1.0
    for level in range(seam.max_distill + 1):
        Fused = decohere(F, wait * (1 + level), link.t2_s)
        p_eff = p / cost * psucc if level else p
        options.append({"distill_rounds": level, "fidelity": Fused, "raw_per_pair": cost / psucc if level else 1.0,
                        "p_eff": p_eff})
        F2, ps = werner_distill(F)
        F, cost, psucc = F2, cost * 2, psucc * ps
    chosen = next((o for o in options if 1 - o["fidelity"] <= seam.target_infidelity), None)
    res = {"eta": eta(link), "p_success": p, "fresh_fidelity": F0, "attempts_per_round_per_channel": attempts,
           "pairs_needed_per_round": need, "options": options}
    if chosen is None:
        res.update(ok=False, reason="fidelity target not reachable: improve fresh fidelity or memory T2")
        return res
    # smallest channel count c such that P[pairs >= need] >= 1 - fail_prob within one round
    n_per = max(1, int(attempts))
    lo, hi = 1, 1
    def good(c):
        return _binom_tail_ge(c * n_per, chosen["p_eff"], need) >= 1 - seam.fail_prob
    while not good(hi):
        hi *= 2
        if hi > 10 ** 7:
            res.update(ok=False, reason="more than 10 million channels needed: link is far too slow", chosen=chosen)
            return res
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if good(mid) else (mid + 1, hi)
    mean_rate = link.attempt_rate_hz * chosen["p_eff"]
    res.update(ok=1 - chosen["fidelity"] < seam.threshold_infidelity, chosen=chosen, channels=lo,
               pair_rate_per_channel_hz=mean_rate,
               required_rate_hz=need / seam.cycle_s,
               reason="ok" if 1 - chosen["fidelity"] < seam.threshold_infidelity else "above seam threshold")
    return res
