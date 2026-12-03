# Lean 4 model

`lean/PidInvariants.lean` defines:

```lean
structure Node  where tag : String; kind : Kind
structure Edge  where src : String; dst : String
structure Diagram where nodes : List Node; edges : List Edge
```

and four boolean checks:

| Function | Meaning |
|---|---|
| `uniqueTags` | `tags.eraseDups.length == tags.length` |
| `endpointsExist` | every `src`/`dst` is in `nodes` |
| `noSelfLoop` | `src != dst` for every edge |
| `check` | all three combined with `&&` |

Generic lemmas `unique_of_check`, `endpoints_of_check`, `no_self_loop_of_check`
and `check_sound` are proved by case analysis on the three booleans, so the module
needs no Mathlib.

The generated `PidData.lean` contains concrete lists and closes the goal with
`decide`:

```lean
example : check diagram = true := by decide
#eval check diagram
```

If the diagram violates an invariant, `decide` cannot prove `true` and the build
fails — that is the certificate failing, not a tool error.

## Why `decide`

The data is concrete and finite; `decide` produces a proof term by evaluation and
keeps the generated module small. `native_decide` would be faster on large diagrams
but adds a compiler-trust assumption.
