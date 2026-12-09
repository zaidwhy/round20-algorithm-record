"""
Mock OpenAI-compatible LLM server for validating the OpenEvolve loop WITHOUT a
paid API. It stands in for the proposer only - OpenEvolve's real evolve / evaluate
/ select machinery runs unchanged.

Proposer policy (a deterministic stand-in for an LLM's edit): read the parent
sorting network out of the prompt, DELETE one comparator at random, and return the
full rewritten program. OpenEvolve's evaluator then decides whether the smaller
network still sorts (0-1 principle) and keeps it only if it does. Over iterations
this genuinely drives the comparator count down toward the record - the same
evolve/evaluate/select mechanics a real LLM run would exercise, minus the cost.

It is NOT a sorting-network oracle and encodes no knowledge of the optimum; it only
removes comparators. The evaluator is the sole arbiter of correctness.

Endpoints: POST <anything>/chat/completions  (OpenAI chat-completions schema).
Run:  python mock_llm_server.py --port 8099 --seed 1234
"""
import argparse
import json
import os
import random
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "evolve"))
from sortnet import parse_network_text  # noqa: E402

CALL_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mock_calls.log")
# Non-crypto RNG: this only picks which comparator to drop in a test harness.
_rng = random.Random()  # craft-guard: allow sec-weak-random because test-harness mutation, not security
_calls = 0


def _render_program(n, network):
    body = ",\n    ".join(str((int(i), int(j))) for (i, j) in network)
    return (
        "# EVOLVE-BLOCK-START\n"
        '"""Sorting network for n = {n}. Fewer comparators is better; record is 19."""\n'
        "\n"
        "N = {n}\n"
        "\n"
        "NETWORK = [\n"
        "    {body}{trail}\n"
        "]\n"
        "# EVOLVE-BLOCK-END\n"
        "\n"
        "\n"
        "def build_network():\n"
        "    return list(NETWORK)\n"
    ).format(n=n, body=body, trail="," if network else "")


def _propose(prompt_text):
    """Return a full-rewrite program string, or None if no network was found."""
    n, network = parse_network_text(prompt_text)
    if n is None or not network:
        return None
    # Delete one comparator at random (the 'mutation'); evaluator gates validity.
    idx = _rng.randrange(len(network))
    child = network[:idx] + network[idx + 1:]
    return _render_program(n, child)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # silence default stderr logging

    def do_POST(self):
        global _calls
        if not self.path.endswith("chat/completions"):
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", "replace")
        try:
            req = json.loads(raw)
        except Exception:
            req = {}
        prompt_text = "\n".join(str(m.get("content", "")) for m in req.get("messages", []))

        program = _propose(prompt_text)
        if program is None:
            content = "No network found."
        else:
            content = "Here is an improved network:\n\n```python\n" + program + "\n```\n"

        _calls += 1
        with open(CALL_LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"call": _calls, "model": req.get("model"),
                                 "found_network": program is not None}) + "\n")

        resp = {
            "id": "chatcmpl-mock",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": req.get("model", "mock-model"),
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        }
        payload = json.dumps(resp).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8099)
    ap.add_argument("--seed", type=int, default=1234)
    args = ap.parse_args()
    _rng.seed(args.seed)
    if os.path.exists(CALL_LOG):
        os.remove(CALL_LOG)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("mock LLM server on http://127.0.0.1:{}/v1  seed={}".format(args.port, args.seed), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
