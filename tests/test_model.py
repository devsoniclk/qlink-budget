import unittest
from qlink_budget import Link, Seam, plan, werner_distill, decohere
from qlink_budget.model import _binom_tail_ge


class T(unittest.TestCase):
    def test_distill_improves_above_half(self):
        F, p = werner_distill(0.8)
        self.assertGreater(F, 0.8); self.assertTrue(0 < p < 1)
        self.assertLess(werner_distill(0.45)[0], 0.5)

    def test_decohere_limits(self):
        self.assertAlmostEqual(decohere(0.9, 0, 1), 0.9)
        self.assertAlmostEqual(decohere(0.9, 1e9, 1), 0.25)

    def test_binom(self):
        self.assertAlmostEqual(_binom_tail_ge(10, 0.5, 0), 1.0)
        self.assertAlmostEqual(_binom_tail_ge(2, 0.5, 2), 0.25)
        self.assertAlmostEqual(_binom_tail_ge(100000, 0.5, 50000), 0.5, delta=0.01)

    def test_more_loss_more_channels(self):
        near = plan(Link(fiber_km=0.01), Seam())
        far = plan(Link(fiber_km=20), Seam())
        self.assertGreater(far["channels"], near["channels"])

    def test_fast_cycle_harder(self):
        a = plan(Link(t2_s=10), Seam(cycle_s=1e-3))["channels"]
        b = plan(Link(t2_s=10), Seam(cycle_s=1e-6))["channels"]
        self.assertGreater(b, a)

    def test_distillation_chosen_when_needed(self):
        r = plan(Link(fidelity0=0.9), Seam(target_infidelity=0.05))
        self.assertGreaterEqual(r["chosen"]["distill_rounds"], 1)
        self.assertTrue(r["ok"])

    def test_poor_memory_fails(self):
        r = plan(Link(t2_s=1e-7), Seam(cycle_s=1e-5))
        self.assertFalse(r["ok"])

    def test_single_photon_tradeoff(self):
        r = plan(Link(scheme="single_photon", alpha=0.1), Seam())
        self.assertTrue(r["p_success"] > plan(Link(), Seam())["p_success"])


if __name__ == "__main__":
    unittest.main()
