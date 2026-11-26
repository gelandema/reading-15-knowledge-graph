#!/usr/bin/env python3
"""知识图谱质量校验脚本（仅标准库）。

对 graph.json 做机器校验：
  1) 结构完整性（case_id / nodes / edges / queries >= 3）
  2) 节点（id / name / type 词表 / source_id / paragraph_id / excerpt）
  3) 边（source/target 为已知节点 id / relation 词表 / direction / evidence）
  4) 禁止页码（paragraph_id 不得为纯数字页号，检查有无 "page" 字段）
  5) 查询（>=3，且有 question/result/evidence）
  6) 合并记录（node_a/node_b 合法 / rationale / status）
  7) 跨篇边检查（source 与 target 应同属一篇；跨篇只允许走 merges）

硬错误退出码 1，仅警告不退出。用于「查得到、回得去」的机器可验证证据。

用法:
  python verify_graph.py --graph graph.json [--out report.json]
"""

import argparse
import json
import re
import sys
from pathlib import Path

ENTITY_TYPES = {"researcher", "material", "method", "task", "metric", "conclusion"}
RELATION_TYPES = {
    "uses", "compares", "outperforms", "supports", "contradicts", "causes",
    "correlates_with", "part_of", "instance_of", "measures", "proposed_by",
    "applies_to", "yields",
}
SOURCE_IDS = {"primary", "secondary"}
STRENGTHS = {"direct", "indirect"}
MERGE_STATUS = {"merged", "kept_separate"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    data = json.loads(Path(args.graph).read_text(encoding="utf-8"))
    graph = data.get("graph", {})
    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])
    queries = data.get("queries", [])
    merges = graph.get("merges", [])

    errors, warnings = [], []

    node_ids = set()
    node_source = {}
    for n in nodes:
        nid = n.get("id", "<?>")
        def err(m): errors.append(f"node {nid}: {m}")
        def warn(m): warnings.append(f"node {nid}: {m}")
        for key in ("id", "name", "type", "source_id", "paragraph_id", "excerpt"):
            if key not in n:
                err(f"missing field '{key}'")
        if n.get("type") and n["type"] not in ENTITY_TYPES:
            err(f"invalid type '{n['type']}'")
        if n.get("source_id") and n["source_id"] not in SOURCE_IDS:
            err(f"invalid source_id '{n['source_id']}'")
        pid = n.get("paragraph_id", "")
        if pid and re.fullmatch(r"\d+", str(pid)):
            err(f"paragraph_id looks like a page number '{pid}' (must be JATS paragraph id)")
        exc = (n.get("excerpt") or "").strip()
        if exc and (len(exc) < 12 or len(exc) > 80):
            warn(f"excerpt length {len(exc)} outside 12–80")
        if nid and nid != "<?>":
            node_ids.add(nid)
            node_source[nid] = n.get("source_id")

    edge_ids = set()
    for e in edges:
        eid = e.get("id", "<?>")
        def err2(m): errors.append(f"edge {eid}: {m}")
        def warn2(m): warnings.append(f"edge {eid}: {m}")
        for key in ("id", "source", "target", "relation", "direction", "evidence"):
            if key not in e:
                err2(f"missing field '{key}'")
        if e.get("relation") and e["relation"] not in RELATION_TYPES:
            err2(f"invalid relation '{e['relation']}'")
        if e.get("source") and e["source"] not in node_ids:
            err2(f"source '{e['source']}' is not a node id")
        if e.get("target") and e["target"] not in node_ids:
            err2(f"target '{e['target']}' is not a node id")
        ev = e.get("evidence", {})
        for key in ("source_id", "paragraph_id", "excerpt", "strength"):
            if key not in ev:
                err2(f"evidence missing '{key}'")
        if ev.get("source_id") and ev["source_id"] not in SOURCE_IDS:
            err2(f"evidence source_id invalid '{ev['source_id']}'")
        if ev.get("strength") and ev["strength"] not in STRENGTHS:
            err2(f"evidence strength invalid '{ev['strength']}'")
        # cross-paper edge check
        s, t = e.get("source"), e.get("target")
        if s in node_source and t in node_source and node_source[s] and node_source[t]:
            if node_source[s] != node_source[t]:
                warn2(f"cross-paper edge {s}({node_source[s]}) → {t}({node_source[t]}); cross-paper alignment should go through merges")

    for m in merges:
        for key in ("node_a", "node_b", "rationale", "status"):
            if key not in m:
                errors.append(f"merge missing '{key}'")
        if m.get("node_a") and m["node_a"] not in node_ids:
            errors.append(f"merge node_a '{m['node_a']}' not a node id")
        if m.get("node_b") and m["node_b"] not in node_ids:
            errors.append(f"merge node_b '{m['node_b']}' not a node id")
        if m.get("status") and m["status"] not in MERGE_STATUS:
            errors.append(f"merge invalid status '{m['status']}'")

    if len(queries) < 3:
        errors.append(f"need >=3 queries, got {len(queries)}")
    for q in queries:
        qid = q.get("qid", "<?>")
        for key in ("qid", "question", "result_nodes", "result_edges", "evidence"):
            if key not in q:
                errors.append(f"query {qid}: missing '{key}'")

    # reject any page field
    raw = json.dumps(data, ensure_ascii=False)
    if re.search(r'"page"\s*:', raw):
        errors.append("found a 'page' field; location must use JATS paragraph_id, not page numbers")

    report = {
        "nodes": len(nodes),
        "edges": len(edges),
        "queries": len(queries),
        "merges": len(merges),
        "errors": len(errors),
        "warnings": len(warnings),
        "errors_detail": errors,
        "warnings_detail": warnings,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
