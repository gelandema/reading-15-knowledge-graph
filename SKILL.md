---
name: weekly-skill
description: "把一批科研论文构建成带证据的知识图谱：抽取真实出现的实体（研究者/材料/方法/任务/指标/结论），做跨篇别名归一与同名消歧，只建立有原文证据支撑的关系（使用/比较/优于/支持/矛盾等），每个节点和每条边都能回到具体论文 source_id、JATS paragraph_id 与原文短引，并输出可机器读取的 graph.json、至少 3 个真实查询及含 case_id 与全部 output_contract 字段的 result.json。触发词：知识图谱、实体抽取、关系抽取、实体对齐、别名归一、同名消歧、图谱构建、图谱查询、knowledge graph、entity extraction、relation extraction、entity alignment、科研问答、文献阅读、知识结构化；当任务要求从多篇论文抽取实体关系、对齐合并、构建可查询图谱或增量更新时也应激活。"
---

# 文献知识图谱构建（Literature → Knowledge Graph）

把给定文献材料加工成**带证据、可查询、可回原文**的知识图谱：节点 = 论文里真实出现的科研实体，边 = 有原文证据支撑的关系，每个节点/边都绑定 `source_id + paragraph_id + 逐字短引`，并支持跨篇实体对齐与增量更新。

## 0. 用途与适用条件

适用：多篇论文的实体关系抽取、别名归一、来源绑定、图谱查询、知识结构化、增量更新等科研阅读任务。
不适用或需降级：材料加密、损坏或不可读（按 §8 异常处置，输出 partial/unable 并说明）。

**输入**（以 /input 实际文件为准）：`case.json`（案例元信息，可能含 output_contract）、`task.md`（任务要求）、`corpus-manifest.json`（各论文 DOI/作者/来源哈希/许可证）、`material.json`（两篇正文段落汇总索引）、`primary-material.json`（第一篇论文正文）、`secondary-material.json`（第二篇论文正文）、`secondary-publisher.xml`（供核对线性化公式）。
**输出**：最终产物写 `/app/output/`，中间产物写 `/app/work/`。
**预算**：约 64 次模型请求、900 秒、单次回复 16384 token。任何阶段超时都先落盘诚实部分成果。

## 1. 六条硬规则（任何阶段不得违反）

1. **事实只来自实际读取**。实体、关系、数值必须出自实际读取的段落文本；`corpus-manifest.json` 的 DOI/作者/标题是唯一元数据来源。
2. **定位用 paragraph_id，不用页码**。位置一律是组织方的 JATS `paragraph_id`；本包无 PDF 页码，**禁止自建页码或把自建 page 1 当作原 PDF 页**。正文行内公式/上下标已被线性化，存疑时查 `secondary-publisher.xml`，不臆测。
3. **来源分篇**。每个节点/边用独立 `source_id`（primary/secondary）标注所属论文；根 DOI/title/authors 属于第一篇，**不得套到第二篇**。同篇多种文件格式不算跨篇证据。
4. **实体必真实**。实体是论文里真实出现的科研对象，不是模型凭常识补全的概念；同一通用术语（方法/材料名）不代表两篇用了相同物理样品、模型实例、数据集或实验条件。
5. **关系必有证据**。只建立有原文证据支撑的关系，明确类型、方向与适用条件；共现、综述转述、他人推测不当作直接证据。
6. **对齐必留据**。别名/缩写/大小写归一与同名冲突处置都记录合并依据或「不合并」理由；不强迫每个别名都合并，也不把不同论文的条件、样本和数值合成一个结论。

## 2. 执行流水线

**P0 读任务（1–2 次调用）**：读 `/input/case.json` 与 `/input/task.md` 实际内容，记录 case_id、任务语言；提取 output_contract 字段清单写入 `/app/work/contract.md`；识别任务类型。

**P1 读语料清单（1 次调用）**：读 `/input/corpus-manifest.json`，为每篇论文建立 `source_id`（primary/secondary）→ {DOI, title, authors, license, hash} 映射；确认根元数据属于第一篇，写入 `/app/work/manifest.md`。

**P2 读段落索引（1 次调用）**：读 `/input/material.json`，建立「source_id + paragraph_id → 段落文本」索引，识别两篇的段落边界。

**P3 读正文（按篇批量）**：读 `primary-material.json`、`secondary-material.json`，逐段抽取文本，每段保留 `paragraph_id`；正文行内公式/上下标线性化处标记，需要时对照 `secondary-publisher.xml`。

**P4 实体抽取（按篇逐段）**：识别实体并落 `/app/work/nodes.jsonl`。类型见 §3，每条记录：`id`、`name`（逐字表述）、`type`、`source_id`、`paragraph_id`、`excerpt`（短引）、`mentions`（同实体其他出现位置）。

**P5 实体对齐（跨篇 + 篇内）**：别名/缩写/大小写/全称简称归一，给出合并依据；同名但不同实例（不同样品/模型/数据集/条件）**保持分离并记录原因**。落 `/app/work/merges.md`。

**P6 关系抽取（逐对，仅证据）**：只建立有证据支撑的关系，类型见 §4，方向与条件明确，来源绑定 `source_id + paragraph_id + excerpt + strength`。落 `/app/work/edges.jsonl`。

**P7 图谱查询（≥3 个）**：针对构建结果实际执行至少 3 个真实查询，给出结果子图（节点/边）、支撑证据、无法确定的关系。落 `/app/work/queries.md`。

**P8 导出（1–2 次调用）**：生成 `graph.json`（机器读，schema 见 `resources/graph-schema.json`）、`graph.md`（人读）、`result.json`（含 output_contract 全部字段 + case_id）。

**P9 校验**：运行 `python resources/verify_graph.py --graph /app/output/graph.json --out /app/work/verify-report.json`，按报告修正后重跑直至硬错误清零。

## 3. 实体类型与抽取规则（抽得准）

实体类型受控词表（`resources/entity-types.md`）：`researcher`（研究者/作者）、`material`（材料/样本/化合物/数据集/模型实例）、`method`（方法/技术/算法/模型名）、`task`（任务/benchmark）、`metric`（指标/度量）、`conclusion`（结论/发现）。

- **真实出现**：实体名必须逐字取自段落文本；区分「作者自述」与「他人转述/综述」——转述内容标 `inferred` 或进边界，不当作直接事实。
- **表述原文**：`name` 保留原文表述（含缩写/大小写原样），别名记入 `aliases`。
- **多出现位置**：同一实体在不同段落出现，用 `mentions` 数组记录每次的 `source_id + paragraph_id + excerpt`。
- **同名不混**：`material`/`model instance`/`dataset` 类型尤其警惕——两篇论文出现同一名称不自动视为同一实例，除非有明确指代同一对象的证据。

## 4. 关系类型与方向（连得对）

关系受控词表（`resources/relation-types.md`）：`uses`（使用）、`compares`（比较）、`outperforms`（优于）、`supports`（支持）、`contradicts`（矛盾）、`causes`（导致）、`correlates_with`（相关）、`part_of`（包含）、`instance_of`（实例）、`measures`（评估/度量）、`proposed_by`（提出）、`applies_to`（适用）、`yields`（产出）。

- **方向明确**：`source → target`；方向颠倒按硬错误处理。
- **适用条件**：关系附 `conditions`（样本/任务/设置/前提），不把不同论文的条件混成一条边。
- **证据强度**：`strength: direct`（原文直接陈述）或 `indirect`（需一步推理，写入 inference）；共现/转述/推测不得标 direct。

## 5. 来源绑定与定位（查得到、回得去）

每个节点/边必带：`source_id`（primary/secondary）、`paragraph_id`（JATS）、`excerpt`（12–80 字符逐字短引，仅合并空白）。他人凭 `source_id + paragraph_id + excerpt` 能回到原论文具体段落复核。

## 6. 实体对齐与增量更新（对得齐）

- **归一**：别名、缩写、大小写、全称简称、单复数合并时记录 `rationale`（如「Transformer = Transformer model，同段上下文指同一模型」）。
- **不合并**：不同论文的同名实体若无指代同一对象的证据，保持分离，`status: kept_separate` 并记录理由；不同论文的条件、样本、数值不合成一个结论。
- **增量更新**：secondary-material.json 作为新增论文，保留 primary 既有节点与编号；新增节点追加编号，合并与冲突关系分别记录，图谱可重复导出。

## 7. 输出契约（读得懂）

**graph.json**（机器读，schema 见 `resources/graph-schema.json`）：

```json
{
  "case_id": "…",
  "graph": {
    "nodes": [
      {"id": "n001", "name": "Transformer", "type": "method",
       "source_id": "primary", "paragraph_id": "P1.S1", "excerpt": "逐字短引",
       "aliases": ["Transformer model"], "mentions": [{"source_id": "primary", "paragraph_id": "P1.S1", "excerpt": "…"}]}
    ],
    "edges": [
      {"id": "e001", "source": "n001", "target": "n002", "relation": "outperforms",
       "direction": "n001→n002", "conditions": ["WMT 2014 EN-DE"],
       "evidence": {"source_id": "primary", "paragraph_id": "P1.S2", "excerpt": "…", "strength": "direct"}}
    ],
    "merges": [
      {"node_a": "n001", "node_b": "n007", "rationale": "同方法名指同一模型", "status": "merged"}
    ]
  },
  "queries": [
    {"qid": "q1", "question": "…", "result_nodes": ["…"], "result_edges": ["…"],
     "evidence": ["…"], "unresolved": []}
  ],
  "boundary": {"not_reported": ["…"], "conflicting": ["…"]},
  "run_status": "success"
}
```

**result.json**：必须包含 case.json 中 output_contract 的全部字段 + `case_id`，再叠加标准封装（`status`、`sources`、`uncertainty`、`changes`、`graph_summary`）。

## 8. 异常处置

| 情况 | 处置 |
|-|-|
| 文献缺失/文件损坏 | 相关节点/边标 `not_reported`，进 boundary，不编造 |
| 公式/上下标被线性化存疑 | 对照 secondary-publisher.xml，仍存疑则标 unverified |
| 同名实体无法确认是否同一实例 | 保持分离，`kept_separate` + 理由 |
| 关系证据冲突/源内矛盾 | 标 `conflicting`，列双方锚点 |
| 查询无结果 | 如实记录「无匹配」，不硬凑 |
| 无像素图像/补充附件/底层数据 | 不推断其中数值，标 not_reported |

## 9. 自查清单

提交前确认：每个节点/边都有 source_id + paragraph_id + 逐字短引，无任何自建页码；实体类型与关系类型在受控词表内；关系方向与证据强度正确；跨篇合并/不合并都有依据；≥3 个查询有结果与证据；`verify_graph.py` 硬错误为 0；result.json 覆盖 output_contract 全部字段与 case_id；示例输出已标注为示例。
