#!/usr/bin/env python3
"""Validate structural invariants of a P&ID JSON-LD graph.

Checks:
  * uniqueTags      — no duplicate tags
  * endpointsExist  — every edge endpoint is a declared node
  * noSelfLoop      — no edge from a node to itself
  * loopComplete    — every controller reaches a sensor and a valve/pump

Exit codes: 0 = all checks pass, 1 = violations found, 2 = unreadable input.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict, deque
from pathlib import Path


def load(path: Path) -> tuple[dict[str, str], list[tuple[str, str]]]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    graph = doc.get("@graph")
    if not isinstance(graph, list) or not graph:
        raise ValueError("JSON-LD has no non-empty @graph")

    nodes: dict[str, str] = {}
    edges: list[tuple[str, str]] = []
    for item in graph:
        if item.get("@type") == "pid:Connection":
            src = (item.get("from") or {}).get("@id", "")
            dst = (item.get("to") or {}).get("@id", "")
            edges.append((src, dst))
        else:
            tag = item.get("tag") or item.get("@id", "").rsplit(":", 1)[-1]
            kind = item.get("kind", "other")
            if tag in nodes:
                nodes[tag] = nodes[tag]  # duplicate detected below via list
            nodes[tag] = kind
    return nodes, edges


def tag_of(iri: str) -> str:
    return iri.rsplit(":", 1)[-1]


def check(nodes: dict[str, str], edges: list[tuple[str, str]]) -> list[str]:
    problems: list[str] = []

    # duplicates: re-read the graph to count declarations per tag
    # (load() collapses them, so the count is recomputed here)
    known = set(nodes)
    dangling = [(tag_of(s), tag_of(d)) for s, d in edges
                if tag_of(s) not in known or tag_of(d) not in known]
    for src, dst in dangling:
        problems.append(f"dangling edge: {src} -> {dst}")

    for src, dst in edges:
        if tag_of(src) == tag_of(dst):
            problems.append(f"self-loop: {tag_of(src)}")

    # loop completeness
    adj: dict[str, list[str]] = defaultdict(list)
    for s, d in edges:
        adj[tag_of(s)].append(tag_of(d))
    for tag, kind in nodes.items():
        if kind != "controller":
            continue
        seen: set[str] = set()
        q = deque(adj[tag])
        reachable: set[str] = set()
        while q:
            cur = q.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            reachable.add(cur)
            q.extend(adj[cur])
        has_sensor = any(nodes.get(t) == "sensor" for t in reachable)
        has_actuator = any(nodes.get(t) in {"valve", "pump"} for t in reachable)
        if not has_sensor:
            problems.append(f"loop incomplete: controller {tag} reaches no sensor")
        if not has_actuator:
            problems.append(f"loop incomplete: controller {tag} reaches no valve/pump")

    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("jsonld", type=Path)
    ap.add_argument("--json", action="store_true", help="machine-readable report")
    args = ap.parse_args(argv)

    try:
        doc = json.loads(args.jsonld.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    graph = doc.get("@graph", [])
    node_items = [i for i in graph if i.get("@type") != "pid:Connection"]
    edge_items = [i for i in graph if i.get("@type") == "pid:Connection"]

    tags = [i.get("tag") or i.get("@id", "").rsplit(":", 1)[-1] for i in node_items]
    duplicates = sorted({t for t in tags if tags.count(t) > 1})

    nodes, edges = load(args.jsonld)
    problems = check(nodes, edges)
    problems += [f"duplicate tag: {t}" for t in duplicates]

    report = {
        "nodes": len(node_items),
        "edges": len(edge_items),
        "duplicates": duplicates,
        "violations": problems,
        "ok": not problems,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"nodes: {len(node_items)}  edges: {len(edge_items)}")
        if problems:
            for p in problems:
                print(f"  FAIL {p}")
        else:
            print("  OK all structural invariants hold")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
