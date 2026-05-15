"""Parallel-by-model runner that re-uses script 70's machinery.
Spawns 3 threads, one per model, each iterating over the full sample.
Cache makes re-runs idempotent.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import importlib.util
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "s70", str(ROOT / "scripts" / "pillar1_three_llm_consensus.py")
)
s70 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s70)


def run_one_model(model_name: str, labels: list[str]) -> None:
    print(f"[{model_name}] starting on {len(labels)} labels", flush=True)
    start = time.time()
    n_done = 0
    for i, lab in enumerate(labels):
        try:
            s70.query_one(lab, model_name)
            n_done += 1
        except Exception as e:
            print(f"[{model_name}] ERROR on {lab!r}: {e}", flush=True)
            time.sleep(2.0)
        if (i + 1) % 50 == 0:
            elapsed = time.time() - start
            print(f"[{model_name}] {i+1}/{len(labels)} ({elapsed:.0f}s elapsed)",
                  flush=True)
    print(f"[{model_name}] done: {n_done}/{len(labels)} in {time.time()-start:.0f}s",
          flush=True)


def main() -> None:
    s70.load_env()
    sample = s70.stratified_sample()
    labels = sample["occupation"].tolist()
    print(f"Sample: {len(labels)} labels", flush=True)

    threads = []
    for model_name in s70.MODELS:
        t = threading.Thread(target=run_one_model, args=(model_name, labels))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    print("\nAll three models finished. Re-running aggregation...", flush=True)
    s70.main()


if __name__ == "__main__":
    main()
