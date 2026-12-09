"""
OpenEvolve evaluator for the sorting-network benchmark.

It imports a candidate program, calls build_network(), and MECHANICALLY verifies
correctness with the 0-1 principle (all 2**N binary inputs). Nothing the candidate
reports is trusted - correctness and the comparator count are recomputed here.

Returned metrics (OpenEvolve maximizes combined_score):
  combined_score : 0.0 if the network is not a valid sorter; otherwise in (0, ~2],
                   higher for fewer comparators. Reaching the record (19) scores 1.0,
                   beating it scores > 1.0.
  valid          : 1.0 / 0.0
  comparators    : comparator count (lower is better)
  record         : known optimum for N
  matches_record : 1.0 if valid and count == record
  beats_record   : 1.0 if valid and count < record
"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sortnet import score  # noqa: E402

try:
    from openevolve.evaluation_result import EvaluationResult
except Exception:  # pragma: no cover - allows standalone use without openevolve
    EvaluationResult = None


def _load(program_path):
    spec = importlib.util.spec_from_file_location("candidate", program_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _result(metrics, artifacts=None):
    if EvaluationResult is not None:
        return EvaluationResult(metrics=metrics, artifacts=artifacts or {})
    return metrics


def evaluate(program_path):
    try:
        module = _load(program_path)
        n = int(getattr(module, "N"))
        network = module.build_network()
    except Exception as e:
        return _result(
            {"combined_score": 0.0, "valid": 0.0, "comparators": 0.0, "error": 1.0},
            {"failure": "could not load program or build_network()", "detail": str(e)},
        )

    s = score(network, n)

    if not s["valid"]:
        return _result(
            {
                "combined_score": 0.0,
                "valid": 0.0,
                "comparators": float(s["comparators"]),
                "record": float(s["record"]) if s["record"] else 0.0,
                "matches_record": 0.0,
                "beats_record": 0.0,
            },
            {"failure": "network does not sort all inputs (0-1 principle)"},
        )

    record = s["record"] or s["comparators"]
    count = s["comparators"]
    # Valid networks: fewer comparators -> higher score. Hitting the record == 1.0.
    combined = record / count if count > 0 else 0.0
    return _result(
        {
            "combined_score": float(combined),
            "valid": 1.0,
            "comparators": float(count),
            "record": float(record),
            "matches_record": 1.0 if s["matches_record"] else 0.0,
            "beats_record": 1.0 if s["beats_record"] else 0.0,
        }
    )


if __name__ == "__main__":
    import json

    print(json.dumps(evaluate(sys.argv[1] if len(sys.argv) > 1 else "initial_program.py"),
                     default=lambda o: getattr(o, "metrics", str(o)), indent=2))
