# P&ID ontology (JSON-LD)

## Nodes

| kind | IRI type | ISA-5.1 examples |
|---|---|---|
| sensor | `pid:Instrument` | TT-101 (temperature transmitter), PT-204 |
| controller | `pid:Controller` | FIC-101, PIC-305 |
| valve | `pid:Valve` | FV-101, HV-210 |
| pump | `pid:Pump` | P-101, P-102A |
| pipe | `pid:Pipe` | line numbers, e.g. `6"-P-101-A1A` |
| other | `pid:Equipment` | vessels, heat exchangers |

## Edges

`pid:Connection` with `pid:from` and `pid:to`, both `@id` references to nodes.

Direction follows the process/control signal flow, not the drawing order:
`P-101 -> V-101 -> TT-101 -> FIC-101 -> V-101`.

## Identity

Node `@id` is `urn:pid:node:<TAG>`. Tags are treated as opaque strings after
whitespace normalisation; `P-101` and `p-101` are different tags by design.
Normalise upstream if the export is inconsistent — the tool must not guess.

## What is deliberately not modelled

- physical properties (pressure, temperature, material);
- redundancy and bypass states;
- control logic (interlocks, trip functions);
- geometry.

Those belong to a simulator or a HAZOP study, not to a structural graph.
