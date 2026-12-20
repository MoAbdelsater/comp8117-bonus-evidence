"""Circuits for H3 and H4, shared by the local runs and the hardware run, plus the analysis."""
import math
from qiskit import QuantumCircuit

ANSWER = ["H", "S", "S", "H"]                       # a win from a blue token on Sleep (H Z H = X)
VARIANTS = {"win (blue)": [], "loss (red)": ["Z"], "loss (green)": ["S"]}
PADDING = 100                                        # H-H pairs for H4
SHOTS = 4000

def measured(extra):
    """H3a / H4: the answer (+ variant card), then measure the cat qubit."""
    qc = QuantumCircuit(1, 1)
    for c in ANSWER + extra:
        getattr(qc, c.lower())(0)
    qc.barrier()
    qc.measure(0, 0)
    return qc

def hadamard_test(extra, part):
    """H3b: control qubit 0, cat qubit 1. Cards run controlled, then the reference card X.
    The control reads 0 with probability (1 + Re z)/2, or (1 + Im z)/2 with S-dagger,
    where z is the amplitude the game shows on Awake."""
    qc = QuantumCircuit(2, 1)
    qc.h(0)
    if part == "Im":
        qc.sdg(0)
    for c in ANSWER + extra + ["X"]:
        qc.barrier()
        getattr(qc, "c" + c.lower())(0, 1)          # cx, cy, cz, cs, ch: exact controlled gates
    qc.barrier()
    qc.h(0)
    qc.measure(0, 0)
    return qc

def padded(barriers=True):
    """H4: the answer, then PADDING H-H pairs; barriers stop the compiler from cancelling them."""
    qc = QuantumCircuit(1, 1)
    for c in ANSWER:
        getattr(qc, c.lower())(0)
    qc.barrier()
    for _ in range(2 * PADDING):
        qc.h(0)
        if barriers:
            qc.barrier()
    qc.measure(0, 0)
    return qc

def all_circuits():
    """name -> (circuit, optimization level). H4 runs at level 1 (places a one-qubit circuit on
    qubit 0, whatever its calibration) and level 2 (Qiskit's default; picks a calibrated qubit)."""
    named = {f"H3a {v}": (measured(x), 2) for v, x in VARIANTS.items()}
    named.update({f"H3b {p} {v}": (hadamard_test(x, p), 2) for p in ("Re", "Im") for v, x in VARIANTS.items()})
    for lvl in (1, 2):
        named[f"H4 L{lvl} answer alone"] = (measured([]), lvl)
        named[f"H4 L{lvl} padded"] = (padded(True), lvl)
    return named

def calibration_prediction(isa, target):
    """Second H4 prediction, from the day's calibration of the physical qubit actually used:
    P(Awake) ~ (1 - readout error) * (1 - n_sx * sx error)."""
    q = isa.layout.final_index_layout()[0]
    n_sx = isa.count_ops().get("sx", 0) + isa.count_ops().get("x", 0)   # x is one pulse on Heron
    e_sx, e_ro = target["sx"][(q,)].error, target["measure"][(q,)].error
    return q, e_sx, e_ro, (1 - e_ro) * (1 - n_sx * e_sx)

def p_one(counts):
    n = sum(counts.values())
    return counts.get("1", 0) / n, n

def two_proportion_p(c1, c2):
    (p1, n1), (p2, n2) = p_one(c1), p_one(c2)
    p = (p1 * n1 + p2 * n2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0
    return 1.0 if se == 0 else math.erfc(abs(p1 - p2) / se / math.sqrt(2))

IDEAL_P0 = {"Re": {"win (blue)": 1.0, "loss (red)": 0.0, "loss (green)": 0.5},
            "Im": {"win (blue)": 0.5, "loss (red)": 0.5, "loss (green)": 1.0}}

def report(counts):
    """counts: dict name -> counts. Prints H3a, H3b and H4 against the recorded predictions."""
    out = []
    win = counts["H3a win (blue)"]
    out.append("H3a  measuring the cat qubit (share of shots on Awake)")
    for v in VARIANTS:
        p, n = p_one(counts[f"H3a {v}"])
        extra = "" if v.startswith("win") else f"   vs win: p = {two_proportion_p(win, counts[f'H3a {v}']):.2f}"
        out.append(f"  {v:13s} {p:.4f} of {n}{extra}")
    out.append("H3b  Hadamard test (share of shots where the control reads 0; ideal in brackets)")
    for part in ("Re", "Im"):
        for v in VARIANTS:
            p1, n = p_one(counts[f"H3b {part} {v}"])
            ideal = IDEAL_P0[part][v]
            out.append(f"  {part} {v:13s} {1 - p1:.4f} [{ideal}]  off by {abs(1 - p1 - ideal):.3f}")
    out.append(f"H4   share of shots on Awake, answer alone vs padded with {PADDING} H-H pairs")
    for lvl in (1, 2):
        a, _ = p_one(counts[f"H4 L{lvl} answer alone"])
        b, _ = p_one(counts[f"H4 L{lvl} padded"])
        out.append(f"  level {lvl}: {a:.4f} vs {b:.4f}, drop {100 * (a - b):.1f} percentage points")
    return "\n".join(out)
