"""H3 and H4 on IBM hardware. Mo runs this with his own IBM Quantum account.

  python run_hardware.py setup     once: asks for the API key (hidden), saves it in ~/.qiskit (not in this folder)
  python run_hardware.py submit    compiles, records the calibration predictions, submits ONE job, saves its ID
  python run_hardware.py fetch     waits for the job and writes results/hardware.txt
  python run_hardware.py submit --fake   end-to-end test on a simulated device, no account needed
"""
import json, sys, datetime
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
from circuits import *

JOB_FILE, OUT = "results/hardware_job.json", "results/hardware.txt"
now = lambda: datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
fake = "--fake" in sys.argv

def log(text, mode="a"):
    print(text)
    with open(OUT.replace(".txt", "_fake.txt") if fake else OUT, mode, encoding="utf-8") as f:
        f.write(text + "\n")

if sys.argv[1] == "setup":
    import getpass
    key = getpass.getpass("IBM Quantum API key (input hidden): ").strip()
    crn = input("Instance CRN (Enter to let Qiskit pick your Open Plan instance): ").strip() or None
    QiskitRuntimeService.save_account(token=key, instance=crn, set_as_default=True, overwrite=True)
    print("Saved to your user profile (~/.qiskit). Now run: python run_hardware.py submit")

elif sys.argv[1] == "submit":
    if fake:
        from qiskit_ibm_runtime.fake_provider import FakeFez
        backend = FakeFez()
    else:
        service = QiskitRuntimeService()
        backend = service.least_busy(operational=True, simulator=False, min_num_qubits=2)
    named = all_circuits()
    pms = {lvl: generate_preset_pass_manager(optimization_level=lvl, backend=backend, seed_transpiler=1114)
           for lvl in (1, 2)}
    isa = {n: pms[lvl].run(qc) for n, (qc, lvl) in named.items()}
    log(f"Submitted {now()} to {backend.name}" + (" (SIMULATED fake backend, not hardware)" if fake else ""), "w")
    log("Calibration predictions for H4, recorded before submission:")
    for lvl in (1, 2):
        q, e_sx, e_ro, p = calibration_prediction(isa[f"H4 L{lvl} padded"], backend.target)
        q0, _, _, p0 = calibration_prediction(isa[f"H4 L{lvl} answer alone"], backend.target)
        log(f"  level {lvl}: qubit {q} (sx error {e_sx:.1e}, readout error {e_ro:.3f}); "
            f"answer alone {p0:.3f}, padded {p:.3f}, drop {100 * (p0 - p):.1f} points")
    log("Compiled circuits (physical qubits, gate counts):")
    for n, c in isa.items():
        ops = dict(c.count_ops()); ops.pop("barrier", None)
        log(f"  {n:24s} qubits {c.layout.final_index_layout()}  {ops}")
    job = SamplerV2(mode=backend).run(list(isa.values()), shots=SHOTS)
    json.dump({"job_id": job.job_id(), "backend": backend.name, "names": list(isa), "fake": fake},
              open(JOB_FILE.replace(".json", "_fake.json") if fake else JOB_FILE, "w"))
    log(f"Job ID: {job.job_id()}  ({len(isa)} circuits x {SHOTS} shots)")
    if fake:
        sys.argv[1] = "fetch"
        result = job.result()

if sys.argv[1] == "fetch":
    info = json.load(open(JOB_FILE.replace(".json", "_fake.json") if fake else JOB_FILE))
    if not fake:
        job = QiskitRuntimeService().job(info["job_id"])
        print(f"Job {info['job_id']} status: {job.status()} (waiting for the result...)")
        result = job.result()
    counts = {n: result[i].data.c.get_counts() for i, n in enumerate(info["names"])}
    log(f"\nFetched {now()}, job {info['job_id']} on {info['backend']}")
    try:
        log(f"Quantum time used: {job.usage()} s")
    except Exception:
        pass
    log(report(counts))
    log("Raw counts: " + json.dumps(counts))
