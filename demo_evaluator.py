"""
Proof that the evaluator is honest and self-verifying.

Scores four inputs for n=8 (proven optimum = 19 comparators):
  1. Batcher odd-even mergesort  -> valid, 19  (MATCHES the record)
  2. Insertion/bubble network    -> valid, 28  (valid but SUBOPTIMAL)
  3. Optimal network minus 1     -> INVALID     (correctly rejected)
  4. A fake 10-comparator network-> INVALID     (count beats record but does NOT sort -> rejected)

Run:  python demo_evaluator.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "evolve"))
from sortnet import (  # noqa: E402
    batcher_odd_even_merge_sort,
    insertion_network,
    score,
)

N = 8


def show(label, network):
    s = score(network, N)
    verdict = "VALID" if s["valid"] else "INVALID (rejected)"
    tag = ""
    if s["valid"] and s["matches_record"]:
        tag = "  <== matches record"
    elif s["valid"] and s["beats_record"]:
        tag = "  <== BEATS record"
    elif s["valid"]:
        tag = "  (suboptimal)"
    print(f"{label:<34} comparators={s['comparators']:<3} record={s['record']:<3} "
          f"{verdict}{tag}")
    return s


def main():
    print(f"Benchmark: sorting network, n={N}, proven optimum = {score([], N)['record']} "
          f"comparators (checked over all {1<<N} binary inputs via the 0-1 principle)\n")

    opt = batcher_odd_even_merge_sort(N)
    s_opt = show("Batcher odd-even mergesort", opt)

    s_ins = show("Insertion/bubble network", insertion_network(N))

    broken = opt[:-1]  # drop one comparator from an optimal network
    s_broken = show("Optimal network minus 1 comparator", broken)

    # A deliberately dishonest candidate: only 10 comparators (fewer than the
    # record of 19) but it does NOT sort. The evaluator must reject it, proving
    # the score cannot be gamed by claiming a low count.
    fake = [(k, k + 1) for k in range(0, N - 1)] + [(0, 1)]  # 8 comparators, not a sorter
    s_fake = show("Fake 'record-beating' network", fake)

    print()
    assert s_opt["valid"] and s_opt["comparators"] == 19 and s_opt["matches_record"], \
        "Batcher n=8 must be a valid 19-comparator network matching the record"
    assert s_ins["valid"] and s_ins["comparators"] == 28 and not s_ins["matches_record"], \
        "Insertion network must be valid, 28 comparators, suboptimal"
    assert not s_broken["valid"], "Dropping a comparator must break correctness"
    assert not s_fake["valid"], "A low-count non-sorter must be rejected"
    print("All assertions passed: the evaluator scores known-optimal, known-suboptimal,")
    print("and invalid (including count-gaming) inputs correctly.")


if __name__ == "__main__":
    main()
