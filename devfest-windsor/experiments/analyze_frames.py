"""Reads the harness frames and reports, per variant: ink coverage over time (ink
pixels in the frame / ink pixels in the baseline's finished frame), the first time
the name is complete, and pixel differences from the baseline at the same instant.
Usage: python analyze_frames.py results
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(sys.argv[1]) / "frames"


def ink(path):
    a = np.asarray(Image.open(path).convert("L"), dtype=np.int16)
    return a < 160  # the name is dark ink on a light background


def series(name):
    return {int(p.stem[1:]): ink(p) for p in sorted((root / name).glob("t*.png"))}


out = {}
base = series("baseline")
final = base[max(base)]
total = int(final.sum())
out["baseline_final_ink_px"] = total

for name in ["baseline", "C1_no_pathLength", "C2_dasharray_1_1"]:
    s = series(name)
    cov = {t: round(float(m.sum()) / total, 4) for t, m in s.items()}
    complete = next((t for t, c in sorted(cov.items()) if c >= 0.995), None)
    diff = {t: int((m ^ base[t]).sum()) for t, m in s.items() if t in base}
    out[name] = {
        "coverage": cov,
        "first_complete_ms": complete,
        "max_diff_px_vs_baseline": max(diff.values()),
        "max_diff_at_ms": max(diff, key=diff.get),
        "final_diff_px": diff[max(diff)],
    }

# Stroke starts: each stroke's first instant (delay + 1 ms).
b = series("baseline_strokestarts")
for name in ["C1_no_pathLength_strokestarts", "C2_dasharray_1_1_strokestarts"]:
    s = series(name)
    diffs = {t: int((m ^ b[t]).sum()) for t, m in s.items() if t in b}
    out[name] = {"instants": len(diffs), "instants_with_diff_gt_20px": sum(v > 20 for v in diffs.values()),
                 "max_diff_px": max(diffs.values()), "diffs": diffs}

# B2: reduced motion, hero right after load vs the baseline's finished name
# (different clip origin is possible, so compare ink totals).
for name in ["B2_reduced_motion", "B2_motion_allowed"]:
    d = root / name
    h = ink(d / "hero-after-load.png")
    nav = {p.stem: int(ink(p).sum()) for p in sorted(d.glob("nav-*.png"))}
    out[name] = {"hero_after_load_ink_vs_final": round(float(h.sum()) / total, 4), "navbar_ink_px": nav}

print(json.dumps(out, indent=1))
(Path(sys.argv[1]) / "analysis.json").write_text(json.dumps(out, indent=1))
