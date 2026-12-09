# EVOLVE-BLOCK-START
"""Sorting network for n = 8. Fewer comparators is better; record is 19."""

N = 8

NETWORK = [
    (0, 1),
    (2, 3),
    (0, 2),
    (1, 3),
    (4, 5),
    (6, 7),
    (4, 6),
    (5, 7),
    (5, 6),
    (0, 4),
    (2, 6),
    (1, 5),
    (3, 7),
    (3, 5),
    (1, 2),
    (3, 4),
    (5, 6),
    (2, 3),
    (4, 5),
    (1, 2),
    (3, 4),
    (5, 6),
    (0, 1),
]
# EVOLVE-BLOCK-END


def build_network():
    return list(NETWORK)