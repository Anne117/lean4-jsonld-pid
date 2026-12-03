---
name: lean4-jsonld-pid
description: "Verify P&ID graphs with JSON-LD and Lean 4 proofs."
version: 0.1.0
author: Anne (Anne117), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    editorial_name: Lean 4 + JSON-LD + P&ID
    editorial_description: Turn piping and instrumentation diagrams into a semantic JSON-LD graph and machine-check their invariants with Lean 4.
    tags: [lean4, json-ld, pid, engineering, verification, knowledge-graph]
    related_skills: []
    requires_tools: [terminal, read_file, write_file, patch]
    requires_toolsets: [terminal, files]
---

# Lean 4 + JSON-LD + P&ID Skill

Convert a P&ID (piping and instrumentation diagram) into a semantic JSON-LD graph,
check structural invariants in Python, then encode the same graph in Lean 4 and prove
that the invariants hold. The Python layer is fast and dependency-free; the Lean layer
is the certificate that survives review.

This skill verifies **structure** (tags, connectivity, loops), not process physics.
It does not replace a process engineer or a HAZOP study.

## When to Use

- A P&ID is exported as CSV/JSON and must be checked for dangling lines, duplicate
  tags, self-loops, or a control loop missing a sensor/controller/actuator.
- Engineering data must become a linked-data graph (JSON-LD) consumable by other tools.
- A claim about a diagram ("every loop is closed") needs a machine-checkable proof,
  not a spreadsheet assertion.
- Don't use for: drawing diagrams, hydraulic/thermal simulation, or regulatory
  certification.

## Prerequisites

- `python3` ≥ 3.9 (stdlib only).
- Lean 4 via `elan` **only if** you want the proof step:

```bash
curl -sSf https://elan.lean-lang.org/elan-init.sh | sh -s -- -y
export PATH="$HOME/.elan/bin:$PATH"
lean --version
```

## How to Run

```bash
# 1. CSV -> JSON-LD
python3 scripts/pid_to_jsonld.py examples/simple-loop/pid.csv -o out/pid.jsonld

# 2. Structural checks (exit 1 on failure)
python3 scripts/validate_pid.py out/pid.jsonld

# 3. JSON-LD -> Lean module
python3 scripts/gen_lean.py out/pid.jsonld -o lean/PidData.lean

# 4. Proof check
cd lean && lake build
```

`scripts/run_all.sh <csv>` chains all four steps.

## Quick Reference

| Command | Purpose |
|---|---|
| `pid_to_jsonld.py in.csv -o out.jsonld` | build the semantic graph |
| `validate_pid.py out.jsonld [--json]` | duplicates, dangling edges, self-loops |
| `gen_lean.py out.jsonld -o lean/PidData.lean` | emit `nodeList` / `edgeList` |
| `lake build` | typecheck and prove the concrete diagram |
| `run_all.sh in.csv` | full pipeline |

CSV columns: `tag,kind,src,dst`. Rows with `kind` are nodes; rows with `src,dst`
are edges. `kind` ∈ `sensor|controller|valve|pump|pipe|other`.

## Procedure

1. **Normalise the export.** Produce a CSV with one node per row (`tag,kind`) and one
   edge per row (`src,dst`). Completion: every tag referenced by an edge exists as a
   node row.
2. **Build JSON-LD.** Run `pid_to_jsonld.py`. Completion: file parses with
   `json.load`, has `@context` and a non-empty `@graph`.
3. **Validate structure.** Run `validate_pid.py`. Completion: exit code 0; the report
   lists node and edge counts.
4. **Generate Lean data.** Run `gen_lean.py`. Completion: `PidData.lean` contains
   `nodeList` and `edgeList` matching the JSON-LD counts.
5. **Prove.** Run `lake build` in `lean/`. Completion: build succeeds and
   `#eval check diagram` prints `true`.
6. **Record the certificate.** Commit the CSV, JSON-LD, generated Lean module, and the
   build log together. Completion: `git status` clean and the log names the commit.

## Invariants Checked

- `uniqueTags` — no duplicate instrument tags.
- `endpointsExist` — every edge endpoint is a declared node.
- `noSelfLoop` — no edge from a node to itself.
- `loopComplete` (optional) — every `controller` reaches at least one `sensor` and one
  `valve`/`pump` through edges.

## Pitfalls

- **Tags are case- and space-sensitive.** `P-101` and `p 101` are different nodes;
  normalise before conversion, do not "fix" them silently in the graph.
- **Lean is optional.** Without `elan`, steps 1–3 still work; do not report "proved"
  when `lake build` never ran.
- **`decide` needs concrete data.** The generated module contains concrete lists, so
  `decide`/`native_decide` closes the goals; generic theorems over arbitrary diagrams
  need induction and are out of scope here.
- **JSON-LD `@graph` is not ordered.** Never rely on array position for identity; use
  `@id`.
- **CSV is a transport, not a model.** Do not encode loop semantics in the `kind`
  column; put them in edges or a separate CSV.

## Verification

- `validate_pid.py` exits 0 on `examples/simple-loop` and 1 on `examples/broken`.
- `cd lean && lake build` exits 0 and prints `true` for the valid example.
- The generated `PidData.lean` node/edge counts equal the JSON-LD counts.
- `pytest tests/` passes.
