# EVOLVE-BLOCK-START
"""Sorting network for n = 8.

Goal: sort every input using as FEW comparators as possible.
A comparator (i, j) with i < j compares wires i and j and swaps so a[i] <= a[j].
The standing record (proven optimal, Knuth/Batcher) for n = 8 is 19 comparators.

This starting network is correct but wasteful: 28 comparators. Improve it by
removing comparators that are not needed while keeping it a valid sorter.
"""

N = 8

NETWORK = [
    (0, 1),
    (2, 3),
    (0, 2),
    (1, 3),
    (1, 2),
    (4, 5),
    (6, 7),
    (4, 6),
    (5, 7),
    (5, 6),
    (0, 4),
    (2, 6),
    (2, 4),
    (1, 5),
    (3, 7),
    (3, 5),
    (1, 2),
    (3, 4),
    (5, 6),
    (0, 1),
    (2, 3),
    (4, 5),
    (6, 7),
    (1, 2),
    (3, 4),
    (5, 6),
    (0, 1),
    (2, 3),
]
# EVOLVE-BLOCK-END


def build_network():
    """Return the candidate network as a list of (i, j) comparators."""
    return list(NETWORK)


if __name__ == "__main__":
    net = build_network()
    print(f"n={N}, comparators={len(net)}")
