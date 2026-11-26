# 实体类型受控词表（entity type vocabulary）

节点类型必须取下列取值。实体名逐字取自原文；类型由实体的科研角色决定。

| 取值 | 含义 | 示例 | 抽取注意 |
|-|-|-|-|
| `researcher` | 研究者/作者/课题组 | Vaswani et al. | 区分作者自述与他人转述 |
| `material` | 材料/样本/化合物/数据集/模型实例 | 合金、细胞系、ImageNet、某具体训练好的模型 | 同名不自动视为同一实例 |
| `method` | 方法/技术/算法/模型名（泛指） | Transformer、BERT、PCR | 区分「方法类名」与「具体模型实例」 |
| `task` | 任务/benchmark | WMT 2014 EN-DE、SQuAD | 记录任务版本与条件 |
| `metric` | 指标/度量 | BLEU、准确率、p 值 | 记录数值与条件 |
| `conclusion` | 结论/发现 | 「X 优于 Y」的断言 | 只收原文明确陈述或可定位的推理 |

## 抽取规则

1. **真实出现**：实体必须在段落文本中真实出现，不得用常识补全概念。
2. **逐字表述**：`name` 保留原文（缩写/大小写/单复数原样），别名进 `aliases`。
3. **转述区分**：作者自述标 `reported`；他人转述/综述内容标 `inferred` 或进 `boundary.not_reported`。
4. **同名消歧**：`material`、模型实例、数据集类型必须警惕同名不同实例；无明确指代同一对象的证据则 `kept_separate`。
5. **多位置**：同一实体多次出现用 `mentions` 记录每次 `source_id + paragraph_id + excerpt`。
