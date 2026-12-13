# qlink-budget

Link budget for modular, distributed fault-tolerant quantum computers.

Scaling past one chip or one fridge means stitching surface-code patches together across photonic links. The seam between modules needs about d Bell pairs every QEC round. Ramette, Sinclair, Breuckmann and Vuletic (npj Quantum Inf. 10, 58, 2024) showed seams tolerate Bell pair infidelity up to about 10%, far noisier than gates in the bulk, but only if the pairs arrive every round.

qlink-budget answers the engineering question: given your emitters, collection, detectors, fibre, memory T2 and QEC cycle time, how many parallel link channels do you need, and how much distillation?

```
qlink-budget --distance 25 --cycle 1e-6 --attempt-rate 1e6 --eta-collect 0.5 --t2 0.01
qlink-budget --scheme single_photon --alpha 0.05 --fiber-km 2
qlink-budget --fidelity 0.9 --target 0.05 --json
```

## Install

```bash
pip install "git+https://github.com/devsoniclk/qlink-budget.git"
```

## Model

Heralded entanglement with two-photon (Barrett-Kok, p = eta^2 / 2) or single-photon (Cabrillo, p = 2 alpha eta, fidelity about 1 - alpha) schemes; fibre loss in dB/km; memory decoherence toward the maximally mixed state; BBPSSW recurrence distillation on Werner states (Bennett et al., PRL 76, 722, 1996); exact binomial sizing so a round runs short of pairs with probability below `--fail-prob`.

## Limits

Werner state and exponential decoherence approximations, one link per channel, distillation applied before storage. Use it to size architectures and spot impossible ones early, then confirm with a full circuit-level simulation.

## Related work

Papers model this trade-off (for example arXiv 2408.02837 and 2511.13657). We could not find a packaged planner that turns link hardware numbers into channels per seam.

MIT licensed. No dependencies.
