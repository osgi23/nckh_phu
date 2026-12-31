"""Rebuild models/uf_fitness.npz, the learned fitness of UF-GA-PFCM, from scratch.

Every training table is simulated (4_documents/research_notes/scripts/vong12_sim.py,
indices 0-1999); no real or test data is read. Three rounds: visits of a GA that
sees the true ARI of the simulated tables, then visits of the GA driven by the
previous fitness. Takes about an hour on 4 cores, 2 GB of disk and 4 GB of RAM.
  python tools/build_uf_fitness.py WORK_DIR [--workers 4] [--output FILE]
  python tools/build_uf_fitness.py WORK_DIR --quick      # 24 tables: checks the steps only
Steps whose file already exists in WORK_DIR are skipped. Another scikit-learn or
numpy version can give slightly different trees, hence different results.
"""
import argparse
import hashlib
import os
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT.parent/"4_documents"/"research_notes"/"scripts"
sys.path.insert(0, str(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("work", type=Path); p.add_argument("--workers", type=int, default=4)
    p.add_argument("--output", type=Path); p.add_argument("--quick", action="store_true")
    a = p.parse_args(); work = a.work.resolve(); work.mkdir(parents=True, exist_ok=True)
    out = a.output or (work/"uf_fitness_quick.npz" if a.quick else ROOT/"models"/"uf_fitness.npz")
    n = 24 if a.quick else 2000
    data, model = [work/f"visits_{i}.npz" for i in range(3)], [work/f"fitness_{i}.pkl" for i in range(3)]
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PYTHONPATH=os.pathsep.join([str(SCRIPTS), str(ROOT)]))

    def step(target, *args):
        if target.exists():
            print("keep", target.name, flush=True); return
        print("make", target.name, flush=True); part = target.with_name("part_"+target.name)
        subprocess.run([sys.executable, str(SCRIPTS/"vong12_train.py"), *map(str, args[:1]), str(part), *map(str, args[1:])],
                       check=True, env=env, cwd=SCRIPTS)
        part.replace(target)

    step(data[0], "gen0", a.workers, f"0:{n}"); step(model[0], "fit", data[0])
    step(data[1], "gen1", a.workers, f"0:{n//2}", model[0]); step(model[1], "fit", *data[:2])
    step(data[2], "gen2", a.workers, f"{n//2}:{n}", model[1]); step(model[2], "fit", *data)
    from common.packed_forest import pack
    raw = model[2].read_bytes(); forest = pickle.loads(raw)      # our own file, written just above
    pack(forest, out, meta={"name": "quick check, do not use" if a.quick else "round-12 fitness", "trees": len(forest.estimators_),
                            "training_tables": f"vong12_sim 0:{n} (simulated only)",
                            "source_pickle_sha256": hashlib.sha256(raw).hexdigest()})
    print("wrote", out)


if __name__ == "__main__":
    main()
