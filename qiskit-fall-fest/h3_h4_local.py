"""H3 and H4 without hardware: exact and sampled ideal simulation, the compiler checks, and a
dry run on a simulated noisy IBM device (fake backend: a calibration snapshot, NOT hardware)."""
from qiskit import transpile
from qiskit.quantum_info import Statevector
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeFez, FakeTorino, FakeMarrakesh
from circuits import *

named = all_circuits()
circs = {n: qc for n, (qc, _) in named.items()}

print("1. Exact probabilities (statevector, no sampling)")
for name, qc in circs.items():
    probs = Statevector(qc.remove_final_measurements(inplace=False)).probabilities_dict()
    print(f"  {name:28s} " + ", ".join(f"|{k}>: {v:.3f}" for k, v in sorted(probs.items()) if v > 1e-9))

print("\n2. Sampled ideal simulator, %d shots each (seed 1114)" % SHOTS)
sim = AerSimulator(seed_simulator=1114)
res = sim.run(transpile(list(circs.values()), sim), shots=SHOTS).result()
print(report({n: res.get_counts(i) for i, n in enumerate(circs)}))

print("\n3. Compiler checks on IBM Heron targets (fake backends), gate counts after compilation")
backend = FakeFez()
pms = {lvl: generate_preset_pass_manager(optimization_level=lvl, backend=backend, seed_transpiler=1114)
       for lvl in (1, 2)}
for label, qc in [("answer alone", measured([])), ("padded, barriers", padded(True)),
                  ("padded, no barriers", padded(False)), ("Hadamard test (win)", hadamard_test([], "Re"))]:
    ops = dict(pms[1].run(qc).count_ops()); ops.pop("barrier", None)
    print(f"  level 1  {label:20s} {ops}")
print("  Physical qubit chosen for the one-qubit padded circuit (5 compiler seeds each):")
for B in (FakeFez, FakeTorino, FakeMarrakesh):
    b = B(); t = b.target
    for lvl in (1, 2, 3):
        qs = sorted({generate_preset_pass_manager(optimization_level=lvl, backend=b, seed_transpiler=s)
                     .run(padded(True)).layout.final_index_layout()[0] for s in range(5)})
        errs = ", ".join(f"q{q} sx {t['sx'][(q,)].error:.1e}" for q in qs)
        print(f"    {b.name:15s} level {lvl}: {errs}")
    sx = sorted(t["sx"][(i,)].error for i in range(b.num_qubits) if t["sx"][(i,)].error is not None)
    print(f"    {b.name:15s} median sx error {sx[len(sx) // 2]:.1e}")

print("\n4. Dry run on a SIMULATED noisy device (FakeFez noise model, not hardware)")
noisy = AerSimulator.from_backend(backend, seed_simulator=1114)
isa = {n: pms[lvl].run(qc) for n, (qc, lvl) in named.items()}
for lvl in (1, 2):
    q, e_sx, e_ro, p = calibration_prediction(isa[f"H4 L{lvl} padded"], backend.target)
    print(f"  calibration prediction, level {lvl} padded: qubit {q}, sx {e_sx:.1e}, readout {e_ro:.3f} -> {p:.3f}")
res = noisy.run(list(isa.values()), shots=SHOTS).result()
print(report({n: res.get_counts(i) for i, n in enumerate(isa)}))
