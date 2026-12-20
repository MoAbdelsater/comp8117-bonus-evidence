# COMP-8117 bonus work: code and evidence

Code, predictions and raw outputs for three bonus reports in COMP-8117 (Advanced
Software Engineering), Fall 2026, University of Windsor. Mohamed Abdelsater.

The reports themselves are submitted on Brightspace as one document. This repository
holds the files those reports cite, so each result can be checked or rerun. File names
match the names used in the reports.

| Folder | Report | Cited in |
|---|---|---|
| `qiskit-fall-fest/` | Engineering Under a Timebox (Qiskit Fall Fest 2026) | Appendix C |
| `spring-boot/` | Wiring Is Design (Spring Boot) | Appendix A |
| `devfest-windsor/` | The Whiteboard Defense, Tested (GDG Windsor-Essex DevFest 2026) | Appendix A |

## qiskit-fall-fest

- `0 - Predictions (recorded before any run).md`: predictions, recorded on December 13,
  2026, before any script existed.
- `game.py`: the rules as printed and a token engine that never uses complex numbers.
- `h1_rules_vs_qiskit.py`: H1a and a breadth-first search over every reachable state.
- `h2_generate.py`, `h2_check.py`, `h2_challenges.md`: the H2 challenges (fixed seed) and
  the checker of the hand answers.
- `circuits.py`, `h3_h4_local.py`: the H3 and H4 circuits, simulated runs and compiler checks.
- `run_hardware.py`: the prepared hardware job (`submit --fake` runs it end to end on a
  simulated device, no account needed).
- `results/`: raw outputs. Python 3.12, `pip install -r requirements.txt`.

## spring-boot

- `spring-wiring-check.txt`: method, every result with the exact exception messages,
  the full-suite results, limits.
- `spring-wiring-check/`: predictions written before each run (December 12 and 13),
  the probe (`SpringProbeTest.java`), the variant runner (`run_variants.py`), the
  two-shopper test (`TwoShopperBasketTest.java`) and the raw outputs.

The application under test, grocery-essentials, belongs to my COMP-8547 team; its
source is not part of this repository. The probe and the tests run against a copy of
it (Spring Boot 3.5.16, JDK 17).

## devfest-windsor

- `evidence/whiteboard-defense-check.txt`: method, every result, scores, the
  exploratory runs, limits and two dated corrections.
- `experiments/0 - Predictions (Mo, closed book).md`: the prediction sheet as saved.
- `experiments/results/predictions-frozen.txt`: freeze time and SHA-256 of the sheet.
- `experiments/results/predictions-at-freeze.md`: the sheet as frozen. One answer (C3)
  was saved 39 seconds after the freeze and is not scored; with it blank, the file
  reproduces the recorded hash:
  `sha256sum experiments/results/predictions-at-freeze.md`
- `experiments/defense_harness.mjs`: loads https://moabdelsater.com/ in headless Microsoft
  Edge over the Chrome DevTools Protocol, applies one change, seeks the animations and
  captures frames and timings (`node defense_harness.mjs results`, `--explore` for X1 and X2).
- `experiments/analyze_frames.py`: pixel counts, coverage curves and differences from the
  shipped version.
- `experiments/results/`, `results-explore/`, `results-engines/`: timings, analysis and
  every frame; the engine check page and its Edge and Firefox screenshots.
- `build-record-excerpts.md`: the lines of the website's build-time record (code
  comments, README, decision 0015) that the "Why" answers were scored against. The
  website repository is private; the site itself is public.
