"""
Self-verifying sorting-network core.

A sorting network is a fixed, data-independent sequence of comparators.
A comparator (i, j) with i < j compares positions i and j of an array and
swaps them so that a[i] <= a[j] afterwards.

Why this benchmark is honest and cheap to check
------------------------------------------------
By the 0-1 principle (Knuth, TAOCP vol. 3, Thm Z): a comparator network of
width n sorts EVERY input sequence if and only if it sorts all 2**n sequences
of 0s and 1s. So correctness is decided by a finite, deterministic check over
2**n binary vectors - for n=8 that is 256 vectors. No LLM claim is trusted;
the evaluator recomputes correctness from scratch.

The score of a *correct* network is its comparator count (fewer is better).
The standing records (minimum comparators, proven optimal for n<=10) are:

    n :  1  2  3  4  5  6  7  8  9 10
    C :  0  1  3  5  9 12 16 19 25 29

For n=8 the proven optimum is 19 comparators (Knuth / Batcher).
"""

from typing import List, Tuple

Comparator = Tuple[int, int]
Network = List[Comparator]

# Proven-optimal minimum comparator counts, n -> C(n). Optimality proven for
# n<=10 (Codish, Cruz-Filipe, Frank, Schneider-Kamp 2014 settled n=9,10).
# For n>=11 these are the best known upper bounds (standing records), not proven optimal.
KNOWN_OPTIMUM = {1: 0, 2: 1, 3: 3, 4: 5, 5: 9, 6: 12, 7: 16, 8: 19, 9: 25, 10: 29}
PROVEN_OPTIMAL_UP_TO = 10


def apply_network(network: Network, vec: List[int]) -> List[int]:
    """Apply a comparator network to a vector (compare-exchange, min at i)."""
    a = list(vec)
    for (i, j) in network:
        if a[i] > a[j]:
            a[i], a[j] = a[j], a[i]
    return a


def is_sorting_network(network: Network, n: int) -> bool:
    """Decide correctness via the 0-1 principle. Deterministic, O(2**n * len)."""
    for mask in range(1 << n):
        vec = [(mask >> k) & 1 for k in range(n)]
        out = apply_network(network, vec)
        if any(out[k] > out[k + 1] for k in range(n - 1)):
            return False
    return True


def validate_shape(network: Network, n: int) -> None:
    """Raise ValueError if any comparator is malformed for width n."""
    for idx, c in enumerate(network):
        if (not isinstance(c, (tuple, list))) or len(c) != 2:
            raise ValueError(f"comparator {idx} is not a pair: {c!r}")
        i, j = c
        if not (isinstance(i, int) and isinstance(j, int)):
            raise ValueError(f"comparator {idx} has non-int wires: {c!r}")
        if not (0 <= i < n and 0 <= j < n):
            raise ValueError(f"comparator {idx} wires out of range 0..{n-1}: {c!r}")
        if i == j:
            raise ValueError(f"comparator {idx} connects a wire to itself: {c!r}")


def score(network: Network, n: int) -> dict:
    """Mechanically verify and score a candidate network.

    Returns a dict with: valid (sorts all inputs), comparators (count),
    record (known optimum/best-known for n), beats_record, matches_record.
    """
    try:
        validate_shape(network, n)
        valid = is_sorting_network(network, n)
    except ValueError:
        valid = False
    count = len(network)
    record = KNOWN_OPTIMUM.get(n)
    return {
        "valid": bool(valid),
        "comparators": count,
        "record": record,
        "matches_record": bool(valid and record is not None and count == record),
        "beats_record": bool(valid and record is not None and count < record),
    }


# ----------------------------------------------------------------------------
# Reference constructions (used to prove the evaluator scores known inputs right)
# ----------------------------------------------------------------------------

def insertion_network(n: int) -> Network:
    """Insertion/bubble sorting network: n(n-1)/2 comparators. Always correct,
    and far from optimal (28 for n=8 vs the record of 19)."""
    net: Network = []
    for i in range(1, n):
        for j in range(i, 0, -1):
            net.append((j - 1, j))
    return net


def batcher_odd_even_merge_sort(n: int) -> Network:
    """Batcher's odd-even mergesort for n a power of two. For n=8 this yields
    exactly 19 comparators, matching the proven optimum."""
    assert n & (n - 1) == 0 and n > 0, "n must be a power of two"
    net: Network = []

    def merge(lo: int, length: int, r: int) -> None:
        step = r * 2
        if step < length:
            merge(lo, length, step)
            merge(lo + r, length, step)
            for i in range(lo + r, lo + length - r, step):
                net.append((i, i + r))
        else:
            net.append((lo, lo + r))

    def sort(lo: int, length: int) -> None:
        if length > 1:
            mid = length // 2
            sort(lo, mid)
            sort(lo + mid, mid)
            merge(lo, length, 1)

    sort(0, n)
    return net


def parse_network_text(text: str):
    """Extract (N, network) from program source text. Finds `N = <int>` and the
    first `NETWORK = [ ... ]` list of integer pairs. Returns (n, network)."""
    import ast
    import re

    n_match = re.search(r"^\s*N\s*=\s*(\d+)", text, re.MULTILINE)
    net_match = re.search(r"NETWORK\s*=\s*(\[.*?\])", text, re.DOTALL)
    if not n_match or not net_match:
        return None, None
    n = int(n_match.group(1))
    raw = ast.literal_eval(net_match.group(1))
    network = [(int(a), int(b)) for (a, b) in raw]
    return n, network
