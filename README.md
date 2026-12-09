# Round 20 - AI-discovered algorithm vs. a standing record (AlphaEvolve-style)

An evolutionary-LLM search (AlphaEvolve-style, via the open-source **OpenEvolve**)
that proposes candidate constructions, verifies each one mechanically against a
known record, and keeps the best. This round delivers a **validated harness** and
an **honest go-plan** - not a fabricated record break.

**Status:** harness built and validated end-to-end at **zero API cost**. A real
record attempt is blocked only by API budget (OpenRouter at \$0, Groq throttled).

---

## What was built and verified

| Piece | File | Verified |
|---|---|---|
| OpenEvolve (canonical open AlphaEvolve clone) | `vendor/openevolve/` (v0.4.1, HEAD `b5208b4`) | installed in `.venv` (py-3.12), imports clean |
| Self-verifying core (0-1 principle) | `evolve/sortnet.py` | yes |
| Honest evaluator | `evolve/evaluator.py` | scores known-optimal / suboptimal / invalid correctly |
| Evolvable task | `evolve/initial_program.py` + `config_*.yaml` | yes |
| Mock proposer (no API) | `mock_llm_server.py` | drives the real loop |
| One-command no-cost demo | `run_mock_demo.py` | 300-iter run converges 28 -> 20 comparators |

OpenEvolve is **light**: deps are `openai, pyyaml, numpy, tqdm, flask, dacite,
cloudpickle` - **no torch, no CUDA**. Pure OpenAI-compatible API mode. Install
footprint is tiny, which matters here (disk at 94%).

---

## The benchmark and why it was chosen

**Target: minimum-size sorting networks (fewest compare-exchange comparators).**

Why this is the right *self-verifying* benchmark:

- **Verification is trivial and total.** By the **0-1 principle** (Knuth, TAOCP
  vol. 3), a comparator network of width `n` sorts *every* input iff it sorts all
  `2**n` binary inputs. For `n=8` that is **256 deterministic checks**. No LLM
  claim is trusted - the evaluator recomputes correctness and the comparator count
  from scratch (`evolve/evaluator.py`). A candidate cannot game the score by
  reporting a low count: a 10-comparator "network" that does not sort is rejected.
- **The records are exact integers**, so "beats / matches / misses" is a clean
  mechanical verdict.

**Proven-optimal comparator counts** (the standing records):

```
 n :  1  2  3  4  5  6  7  8  9 10   | 11 12 13 14 15 16 17
 C :  0  1  3  5  9 12 16 19 25 29   | 35 39 45 51 56 60 71
                 proven optimal      |  best known (NOT proven optimal)
```

Optimality is **proven for n<=10** (n=9,10 settled computationally by Codish,
Cruz-Filipe, Frank & Schneider-Kamp, 2014). For **n>=11 the values are best-known
upper bounds** - those are the genuine standing records a new construction could
break. *(Re-verify these integers at source before any public claim - see the
no-fabrication rule. The n<=10 values are textbook Knuth.)*

### Honest note on reachability

The brief's premise is "target where the record looks soft." For sorting networks
the honest truth is the opposite: **they are heavily picked-over** (SAT/SMT solvers,
and evolutionary search since Hillis's 1990 genetic algorithm). They are the best
choice for *trivial verification*, but a **poor bet for a genuine solo record
break**. The reachable, demonstrable win here is **reproducing / closing in on a
known optimum to prove the loop works**, which is exactly what the no-cost run does.
A real record attempt would target `n=11` (record 35) or `n=12` (record 39) -
verification stays trivial (`2^12 = 4096` checks) but the search space is saturated,
so odds for a solo budget run are low. This is flagged, not hidden.

---

## Evaluator correctness (self-verifying), real output

`python demo_evaluator.py`:

```
Benchmark: sorting network, n=8, proven optimum = 19 comparators (checked over all 256 binary inputs via the 0-1 principle)

Batcher odd-even mergesort         comparators=19  record=19  VALID  <== matches record
Insertion/bubble network           comparators=28  record=19  VALID  (suboptimal)
Optimal network minus 1 comparator comparators=18  record=19  INVALID (rejected)
Fake 'record-beating' network      comparators=8   record=19  INVALID (rejected)

All assertions passed: the evaluator scores known-optimal, known-suboptimal,
and invalid (including count-gaming) inputs correctly.
```

This is the piece that makes the whole thing honest: a correct 19-comparator network
*matches* the record, a valid 28-comparator one is *suboptimal*, and anything that
does not actually sort is *rejected* regardless of its count.

---

## Validated loop (proposer mocked, zero cost), real output

The mock server (`mock_llm_server.py`) stands in for the LLM proposer **only**.
Everything else - prompt sampling, evaluation, island populations, MAP-elites
archive, selection - is OpenEvolve running unchanged. The mock reads the parent
network out of the prompt and **deletes one comparator at random**; OpenEvolve's
evaluator keeps the smaller network only if it still sorts.

`python run_mock_demo.py --iterations 300 --seed 7` (300 iterations, **0 tokens, \$0**):

- Start: valid 28-comparator network, `combined_score = 19/28 = 0.6786`.
- The select loop climbs monotonically, e.g.
  `0.6786 -> 0.7037 -> 0.7308 -> 0.7600 -> 0.7917 -> 0.8261 -> 0.8636 -> ...`
- **Best found: a valid 20-comparator network** (`combined_score = 0.95`), **within
  one comparator of the proven optimum (19)**. Independently re-verified:

```
=== independent re-verification of the best network found ===
{ "combined_score": 0.95, "valid": 1.0, "comparators": 20.0,
  "record": 19.0, "matches_record": 0.0, "beats_record": 0.0 }
```

`Total LLM Token Usage (300 calls): total_tokens=0`.

**What this proves and what it doesn't.** It proves the full evolve -> evaluate ->
select machinery runs and converges toward the record, and that the evaluator is an
honest, un-gameable gate. The naive deletion-only proposer **plateaus one above the
optimum** because reaching 19 needs *restructuring*, not just deletion - which is
precisely the honest motivation for a real LLM proposer (it can rewrite the network,
not only prune it).

---

## Cost of a REAL attempt

A real run swaps the mock for a funded OpenAI-compatible endpoint
(`evolve/config_real.yaml`). One OpenEvolve iteration = one LLM call.

**Model (default):** `gemini-2.5-flash-lite` (workhorse, 80%) + `gemini-2.5-flash`
(stronger proposer, 20%) via Google's OpenAI-compatible endpoint - the pairing
OpenEvolve's own examples ship with. Any OpenAI-compatible provider works
(OpenAI `gpt-5-mini`, DeepSeek, Cerebras, OpenRouter, or a local model).

**Token estimate per iteration** (prompt = system + current program + a few past
programs; output = one rewrite/diff): ~3K input, ~1K output.

**400-iteration run (~enough to probe n=8/n=11 locally):**

| | input tok | output tok | est. cost |
|---|---|---|---|
| flash-lite (320 calls) | ~0.96M | ~0.32M | ~\$0.22 |
| flash (80 calls) | ~0.24M | ~0.08M | ~\$0.27 |
| **total** | | | **~\$0.5** (budget \$1) |

A serious record attempt at `n=11/12` (thousands of iterations) scales linearly:
**~\$3-\$8 per 2,000 iterations**. Verification stays free and instant.
*(Prices are estimates from general Gemini pricing - verify at the provider before
quoting. The token-based method above is the checkable part.)*

---

## One-command run recipe (when budget is available)

```bash
cd C:/Users/Asus/projects/oss-hunt-2026-11/round20-algorithm-record
source .venv/Scripts/activate

# 1. No-cost loop validation (mock proposer) - run this anytime, needs no key:
python run_mock_demo.py --iterations 300 --seed 7

# 2. REAL attempt - set a funded key, then run OpenEvolve directly:
export OPENAI_API_KEY=...        # Google AI / OpenAI / provider key
python vendor/openevolve/openevolve-run.py \
    evolve/initial_program.py evolve/evaluator.py \
    --config evolve/config_real.yaml --iterations 400 \
    --output evolve/run_real
# Best network + metrics land in evolve/run_real/best/.
```

To actually chase a record, change `N` and the `NETWORK` seed in
`evolve/initial_program.py` to `n=11` (start from any valid 11-wire network;
record = 35) and raise `--iterations`.

---

## API-budget blocker (flagged)

A real attempt needs a funded OpenAI-compatible key. Per the current state:
**OpenRouter key is at \$0 and Groq is throttled - assume no working paid API.**
The harness is therefore validated with the **mock proposer** (above); the loop,
the evaluator, and the one-command recipe are all confirmed working. Drop in a
funded key and run recipe step 2 to go live. Estimated cost to first real result:
**under \$1** for 400 iterations.
