# Lean 4 + JSON-LD + P&ID

[![ci](https://github.com/Anne117/lean4-jsonld-pid/actions/workflows/ci.yml/badge.svg)](https://github.com/Anne117/lean4-jsonld-pid/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Turn a piping and instrumentation diagram into a **semantic graph** and a **machine-checked proof** that its structure is consistent.

```
P&ID export (CSV)  →  JSON-LD graph  →  Python validation  →  Lean 4 proof
```

[![tests](https://img.shields.io/badge/tests-pytest-informational)](#tests)
[![lean](https://img.shields.io/badge/lean-4-blue)](https://lean-lang.org/)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

## Why

P&ID exports drift: a tag is renamed in one place, a line points at a deleted instrument, a control loop loses its sensor. Spreadsheets and eyeballs miss it; a typechecker does not. This repository keeps the diagram as linked data (JSON-LD) and states the structural invariants in Lean 4, so "the diagram is consistent" becomes a proof obligation rather than an opinion.

It checks **structure**, not process physics. No hydraulics, no HAZOP, no certification.

## Architecture

```mermaid
flowchart LR
    A[CSV export] -->|pid_to_jsonld.py| B[JSON-LD graph]
    B -->|validate_pid.py| C{invariants}
    B -->|gen_lean.py| D[PidData.lean]
    D -->|lake build| E[proof: check diagram = true]
    C -->|fail| F[report: dangling / duplicates / self-loop]
```

## Quickstart

```bash
git clone https://github.com/Anne117/lean4-jsonld-pid
cd lean4-jsonld-pid

# Python only
python3 scripts/pid_to_jsonld.py examples/simple-loop/pid.csv -o out/pid.jsonld --pretty
python3 scripts/validate_pid.py out/pid.jsonld
python3 scripts/gen_lean.py out/pid.jsonld -o lean/PidData.lean

# With Lean 4 (install once)
curl -sSf https://elan.lean-lang.org/elan-init.sh | sh -s -- -y
export PATH="$HOME/.elan/bin:$PATH"
cd lean && lake build
```

Or one command:

```bash
scripts/run_all.sh examples/simple-loop/pid.csv
```

## CSV format

```csv
tag,kind,src,dst
P-101,pump,,
V-101,valve,,
TT-101,sensor,,
FIC-101,controller,,
,,P-101,V-101
,,V-101,TT-101
,,TT-101,FIC-101
,,FIC-101,V-101
```

* a row with `tag` declares a node (`kind` ∈ `sensor|controller|valve|pump|pipe|other`);
* a row with `src` and `dst` declares an edge;
* tags are normalised by whitespace only — case is significant.

## Invariants

| Check | Meaning | Where |
|---|---|---|
| `uniqueTags` | no duplicate instrument tags | Python + Lean |
| `endpointsExist` | every edge endpoint is declared | Python + Lean |
| `noSelfLoop` | no edge from a node to itself | Python + Lean |
| `loopComplete` | controller reaches a sensor and a valve/pump | Python |

## The Lean part

`lean/PidInvariants.lean` is self-contained (no Mathlib) and proves the generic lemmas:

```lean
theorem check_sound {d : Diagram} (h : check d = true) :
    uniqueTags d = true ∧ endpointsExist d = true ∧ noSelfLoop d = true
```

`gen_lean.py` emits the concrete diagram and closes the goal by evaluation:

```lean
example : check diagram = true := by decide
#eval check diagram
```

If an invariant is violated, `decide` cannot prove `true` and `lake build` fails — the certificate fails, loudly.

## Tests

```bash
python3 -m pytest tests/ -q
```

The suite covers the valid example (4 nodes, 4 edges), the broken example (self-loop + dangling edge), Lean code generation, and CSV error reporting.

## Repository layout

```
SKILL.md                 Hermes skill (agent-facing procedure)
scripts/                 pid_to_jsonld.py, validate_pid.py, gen_lean.py, run_all.sh
lean/                    PidInvariants.lean, lakefile.toml, generated PidData.lean
examples/simple-loop/    valid diagram
examples/broken/         diagram with three violations
references/              ontology, JSON-LD context, Lean model notes
tests/                   pytest suite
```

## Limitations

* Structural only: no process simulation, no interlock logic, no geometry.
* `decide` is exponential in the worst case; for thousands of nodes use `native_decide` or a bounded checker.
* CSV is a transport format — do not encode semantics in column names beyond the documented four.

## Кратко по-русски

Проверяет структурную целостность схемы P&ID: дубли тегов, висячие связи, петли и полноту контуров. Схема описывается в JSON-LD, инварианты доказываются в Lean 4.

## License

MIT © 2026 Anne (Anne117)