# 开发记录（devlog）

## 目标
为「阅读15｜文献知识图谱构建」制作可被 Agent 调用的 Skill：从多篇论文抽取实体与关系、绑定证据、跨篇对齐，构建可查询、可回原文的知识图谱。

## 设计决策

1. **输入适配**：按题面「输入修订」适配两篇独立论文的 JATS/JSON 文本（corpus-manifest.json / material.json / primary-material.json / secondary-material.json）。定位用 `paragraph_id`（JATS），明确禁止自建页码；根 DOI/title/authors 只属于第一篇。

2. **四维对齐**：抽得准（实体类型受控词表 + 逐字表述 + 转述区分）、连得对（关系受控词表 + 方向 + 证据强度，禁共现/转述当 direct）、对得齐（跨篇归一/同名消歧 + 合并/不合并依据）、查得到回得去（source_id + paragraph_id + 逐字短引 + ≥3 查询）。

3. **实体/关系受控词表**：6 类实体（researcher/material/method/task/metric/conclusion）、13 类关系（uses/compares/outperforms/supports/contradicts/causes/correlates_with/part_of/instance_of/measures/proposed_by/applies_to/yields）。

4. **机器校验**：`verify_graph.py` 做结构、词表、段落 ID（禁页码）、跨篇边、查询数、合并记录等检查，硬错误退出码 1。

5. **增量更新**：secondary 作为新增论文，保留 primary 节点编号；新增追加、合并与冲突分别记录。

## 自测

- 用两篇公开论文摘要（Attention Is All You Need + BERT）构建示例图谱：10 节点、8 边、2 条对齐记录（1 合并 + 1 不合并）、3 查询，演示跨篇「Transformer」方法概念合并与「WMT vs GLUE」任务不合并。
- `verify_graph.py` 对示例跑通（见提交时的自测报告）。

## 边界与限制

- 本 Skill 负责抽取/对齐/绑定/校验的流程与规则；实体与关系的语义正确性由执行模型按规则产出。
- 校验脚本只做形式/一致性检查，不替代领域专家对实体消歧与关系方向的判断。
- 脚本仅标准库，无外部依赖。
