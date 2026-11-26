# 文献知识图谱构建（Literature → Knowledge Graph）

把一批论文构建成**带证据、可查询、可回原文**的知识图谱：节点 = 论文里真实出现的科研实体，边 = 有原文证据支撑的关系，每个节点/边绑定 `source_id + paragraph_id + 逐字短引`，支持跨篇实体对齐与增量更新。

## 能力

- **抽得准**：6 类实体（研究者/材料/方法/任务/指标/结论），逐字表述，区分作者自述与他人转述。
- **连得对**：13 类受控关系，方向与条件明确，共现/转述/推测不当作直接证据。
- **对得齐**：别名/缩写/大小写/同名消歧，合并与不合并都留依据。
- **查得到、回得去**：每个节点/边带 `source_id + paragraph_id + 逐字短引`，≥3 个真实查询附结果与证据。

## 文件结构

| 文件 | 说明 |
|-|-|
| `SKILL.md` | 技能本体：硬规则、P0–P9 流水线、实体/关系/对齐/查询/增量规则、异常处置 |
| `resources/graph-schema.json` | graph.json 字段字典（JSON Schema） |
| `resources/entity-types.md` | 实体类型受控词表 |
| `resources/relation-types.md` | 关系受控词表 + 方向/证据规则 |
| `resources/verify_graph.py` | 图谱校验脚本（仅标准库，硬错误退出码 1） |
| `resources/example-graph.json` | 两篇论文的示例图谱（示意输出，已标注） |
| `resources/devlog.md` | 开发记录与边界 |

## 最小调用示例

```bash
python resources/verify_graph.py \
  --graph resources/example-graph.json \
  --out verify-report.json
```

校验报告含节点数/边数/查询数/合并数/错误/警告；硬错误为 0 即通过结构、词表、段落 ID（禁页码）、跨篇边、查询与合并记录检查。

## 适用范围与限制

适用：多篇论文的实体关系抽取、别名归一、来源绑定、图谱查询、知识结构化、增量更新。
限制：语义正确性由执行模型按规则产出，脚本只做形式/一致性检查；定位一律用 JATS `paragraph_id`，不用 PDF 页码；材料不可读时按 SKILL.md 异常表输出 partial/unable，不编造。

> 本仓库为「阅读15｜文献知识图谱构建」挑战提交作品。
