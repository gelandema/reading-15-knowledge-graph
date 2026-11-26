# 关系受控词表（relation type vocabulary）

边的关系字段必须取下列取值。方向 = `source → target`；方向颠倒按硬错误处理。共现、综述转述、他人推测不得标 `direct`。

| 取值 | 含义 | 方向示例（source → target） |
|-|-|-|
| `uses` | 使用/采用 | 模型 uses 数据集 |
| `compares` | 比较/对照 | 实验 compares 方法 A 与 B |
| `outperforms` | 优于 | 新模型 outperforms 基线 |
| `supports` | 支持（结论被证据支持） | 结果 supports 结论 |
| `contradicts` | 矛盾/冲突 | 结果 contradicts 结论 |
| `causes` | 导致（因果） | 因子 causes 效应 |
| `correlates_with` | 相关（非因果） | 表达 correlates_with 预后 |
| `part_of` | 是…的一部分 | 编码器 part_of 模型 |
| `instance_of` | 是…的实例 | 该训练模型 instance_of 方法 |
| `measures` | 评估/度量 | 指标 measures 性能 |
| `proposed_by` | 由…提出 | 方法 proposed_by 研究者 |
| `applies_to` | 适用于 | 方法 applies_to 任务 |
| `yields` | 产出/得到 | 方法 yields 指标值 |

## 方向与证据规则

1. **方向明确**：source 是关系主体，target 是客体；不得颠倒。
2. **条件**：`conditions` 记录样本、任务、设置、前提；不同论文的条件不混成一条边。
3. **证据强度**：`direct` = 原文直接陈述该关系；`indirect` = 需一步推理，推理链写入 `inference`。
4. **禁伪关系**：仅共现、综述转述、作者推测不建边；确需记录则标 `indirect` 并在 inference 说明。
5. **跨篇**：边必须落在单篇内部（同一 source_id）；跨篇对齐只体现在节点合并（merges），不直接建跨篇关系边。
