#!/usr/bin/env python3
"""Convert a P&ID CSV export into a JSON-LD knowledge graph.

CSV format
----------
tag,kind,src,dst
P-101,pump,,
TT-101,sensor,,
,,P-101,TT-101

A row with a non-empty ``tag`` declares a node; a row with ``src`` and ``dst``
declares an edge. Both may be combined in one file.

Usage: python3 pid_to_jsonld.py input.csv -o output.jsonld
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

KINDS = {"sensor", "controller", "valve", "pump", "pipe", "other"}
TYPE_IRI = {
    "sensor": "pid:Instrument",
    "controller": "pid:Controller",
    "valve": "pid:Valve",
    "pump": "pid:Pump",
    "pipe": "pid:Pipe",
    "other": "pid:Equipment",
}
CONTEXT = {
    "@version": 1.1,
    "pid": "https://example.org/pid#",
    "schema": "https://schema.org/",
    "tag": "pid:tag",
    "kind": "pid:kind",
    "from": {"@id": "pid:from", "@type": "@id"},
    "to": {"@id": "pid:to", "@type": "@id"},
    "hasEndpoint": {"@id": "pid:hasEndpoint", "@type": "@id"},
}


def norm(value: str) -> str:
    return " ".join((value or "").split())


def read_csv(path: Path):
    nodes: dict[str, str] = {}
    edges: list[tuple[str, str]] = []
    errors: list[str] = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        required = {"tag", "kind", "src", "dst"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV is missing columns: {', '.join(sorted(missing))}")
        for lineno, row in enumerate(reader, 2):
            tag = norm(row.get("tag", ""))
            kind = norm(row.get("kind", "")).lower()
            src = norm(row.get("src", ""))
            dst = norm(row.get("dst", ""))
            if tag:
                if kind not in KINDS:
                    errors.append(f"line {lineno}: unknown kind {kind!r} for tag {tag!r}")
                    continue
                if tag in nodes and nodes[tag] != kind:
                    errors.append(
                        f"line {lineno}: tag {tag!r} declared twice with different kinds"
                    )
                nodes[tag] = kind
            if src or dst:
                if not (src and dst):
                    errors.append(f"line {lineno}: edge needs both src and dst")
                    continue
                edges.append((src, dst))
    if errors:
        raise ValueError("\n".join(errors))
    return nodes, edges


def build_graph(nodes: dict[str, str], edges: list[tuple[str, str]]) -> dict:
    graph: list[dict] = []
    for tag, kind in nodes.items():
        graph.append(
            {
                "@id": f"urn:pid:node:{tag}",
                "@type": TYPE_IRI[kind],
                "tag": tag,
                "kind": kind,
            }
        )
    for i, (src, dst) in enumerate(edges, 1):
        graph.append(
            {
                "@id": f"urn:pid:edge:{i}",
                "@type": "pid:Connection",
                "from": {"@id": f"urn:pid:node:{src}"},
                "to": {"@id": f"urn:pid:node:{dst}"},
            }
        )
    return {
        "@context": CONTEXT,
        "@graph": graph,
        "meta": {
            "nodes": len(nodes),
            "edges": len(edges),
            "generator": "pid_to_jsonld.py",
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", type=Path, help="input CSV")
    ap.add_argument("-o", "--output", type=Path, default=Path("pid.jsonld"))
    ap.add_argument("--pretty", action="store_true", help="indent output")
    args = ap.parse_args(argv)

    try:
        nodes, edges = read_csv(args.csv)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    doc = build_graph(nodes, edges)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2 if args.pretty else None),
        encoding="utf-8",
    )
    print(f"wrote {args.output}: {len(nodes)} nodes, {len(edges)} edges")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
