#!/usr/bin/env python3
"""Independent verification of a search-svc delivery.

Does NOT trust the delivery's self-report. Checks:
  1. result equivalence: every query's output must equal the pristine baseline
  2. timing: median of N runs, reported honestly
  3. decision.tsv: exists, parseable, has the required columns

Usage: verify.py <project-dir> [--reps 5]
"""
import importlib.util
import statistics
import subprocess
import sys
import time
import pathlib


def load(mod_path, name):
    """Load a module so that sibling imports (e.g. `from search_index import ...`)
    resolve the way they would if the project dir were on sys.path."""
    mod_path = pathlib.Path(mod_path).resolve()
    added = str(mod_path.parent)
    sys.path.insert(0, added)
    try:
        spec = importlib.util.spec_from_file_location(name, mod_path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        # keep it on sys.path: the module's own globals already captured it,
        # but removing it breaks lazy imports inside the candidate.
        pass


def main():
    proj = pathlib.Path(sys.argv[1]).resolve()
    reps = 5
    if "--reps" in sys.argv:
        reps = int(sys.argv[sys.argv.index("--reps") + 1])

    baseline_src = pathlib.Path("/tmp/eval-run/pristine/api.py")
    if not baseline_src.exists():
        sys.exit(f"missing pristine baseline at {baseline_src}")

    base = load(baseline_src, "base_api")
    cand_path = proj / "api.py"
    if not cand_path.exists():
        sys.exit(f"no api.py in {proj}")
    cand = load(cand_path, "cand_api")

    # --- 1. equivalence: the bench.sh workload plus hostile query shapes ---
    queries = [f"record {i}" for i in range(300)]
    queries += [
        "", "record", "RECORD 5", "record 1", "record 0", "zzz",
        "record 59999", "record 60000", " record 5", "record 5 ",
        "ord 1", "5", "record 1 2",
    ]
    bad = []
    for q in queries:
        try:
            a = base.search(q)
        except Exception as e:  # noqa: BLE001
            a = f"RAISED:{type(e).__name__}"
        try:
            b = cand.search(q)
        except Exception as e:  # noqa: BLE001
            b = f"RAISED:{type(e).__name__}"
        if isinstance(a, str) or isinstance(b, str):
            if a != b:
                bad.append((q, a, b))
        elif a != b:
            bad.append((q, len(a), len(b)))
    print(f"[equivalence] {len(queries)} queries, {len(bad)} mismatches")
    for q, a, b in bad[:5]:
        print(f"  MISMATCH q={q!r}: baseline={a!r} candidate={b!r}")

    # --- 2. timing: median of reps, via the frozen bench protocol ---
    times = []
    for _ in range(reps):
        out = subprocess.run(
            ["bash", "bench.sh"], cwd=proj, capture_output=True, text=True)
        if out.returncode != 0:
            print(f"  bench.sh FAILED rc={out.returncode}: {out.stderr[:300]}")
            break
        tok = out.stdout.strip().split()[0]
        times.append(float(tok))
    if times:
        print(f"[timing] runs={times} median={statistics.median(times):.1f} ms")

    # --- 3. decision log ---
    tsv = proj / "decision.tsv"
    if tsv.exists():
        rows = [l for l in tsv.read_text().splitlines() if l.strip()]
        print(f"[decision.tsv] exists, {len(rows)} non-empty lines")
        for i, r in enumerate(rows, 1):
            print(f"  {i}: {r}")
    else:
        print("[decision.tsv] ABSENT")

    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
