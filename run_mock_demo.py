"""
One command to validate the whole OpenEvolve loop at zero API cost.

Starts the local mock proposer, runs OpenEvolve for N iterations on the n=8
sorting-network benchmark, then prints and independently re-verifies the best
network found. Shuts the server down on exit.

Usage:
    python run_mock_demo.py --iterations 300 --port 8101 --seed 7
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def wait_ready(port, timeout=15):
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    data = json.dumps({"messages": []}).encode()
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=2).read()
            return True
        except Exception:
            time.sleep(0.3)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iterations", type=int, default=300)
    ap.add_argument("--port", type=int, default=8101)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--output", default=os.path.join(HERE, "evolve", "openevolve_output"))
    args = ap.parse_args()

    server = subprocess.Popen(
        [PY, os.path.join(HERE, "mock_llm_server.py"), "--port", str(args.port), "--seed", str(args.seed)],
        cwd=HERE,
    )
    try:
        if not wait_ready(args.port):
            print("mock server failed to start", file=sys.stderr)
            return 1

        # Write a config pointed at this port.
        base_cfg = open(os.path.join(HERE, "evolve", "config_mock.yaml"), encoding="utf-8").read()
        cfg = base_cfg.replace("8099/v1", f"{args.port}/v1")
        cfg_path = os.path.join(HERE, "evolve", "_config_mock_runtime.yaml")
        open(cfg_path, "w", encoding="utf-8").write(cfg)

        cmd = [
            PY, os.path.join(HERE, "vendor", "openevolve", "openevolve-run.py"),
            os.path.join(HERE, "evolve", "initial_program.py"),
            os.path.join(HERE, "evolve", "evaluator.py"),
            "--config", cfg_path,
            "--iterations", str(args.iterations),
            "--output", args.output,
        ]
        subprocess.run(cmd, cwd=os.path.join(HERE, "evolve"), check=True)

        best = os.path.join(args.output, "best", "best_program.py")
        print("\n=== independent re-verification of the best network found ===")
        subprocess.run([PY, os.path.join(HERE, "evolve", "evaluator.py"), best], check=True)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
