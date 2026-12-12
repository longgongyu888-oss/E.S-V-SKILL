# 为什么不在每一章前都画导图

全课总图帮助读者定位。章前图只有在读者要把散在各节的知识合起来判断时，才可能值得多占一页。我们用以下研究确定要观察什么，再把取舍写成可复核的教学规则。

## 哪些结果能用于判断

| 证据 | 实际观察 | 对编写的启发 |
|---|---|---|
| [经济合作与发展组织 2023 年成人技能调查，表 2.1、2.4](https://www.oecd.org/en/publications/2024/12/do-adults-have-the-skills-they-need-to-thrive-in-a-changing-world_4396f1f1/full-report/literacy-numeracy-and-adaptive-problem-solving-among-adults-in-2023_10f6782f.html)，另见[调查范围](https://www.oecd.org/en/about/news/press-releases/2024/12/adult-skills-in-literacy-and-numeracy-declining-or-stagnating-in-most-oecd-countries.html) | 31 个国家和经济体约 16 万名 16 至 65 岁成人参与。参与的经济合作与发展组织成员国家和经济体的阅读素养均分为 260 分，落在第二级。调查区分从相邻信息推断和跨多处材料整合的任务。 | 检查解题依据是否需要跨节查找。阅读分数不能换算成分支数，这一调查也不能代表所有地区的读者。 |
| [Mitchell、Cam-CAN 与 Cusack，2018，表 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC6084281/) | 649 名 18 至 89 岁成人完成短时颜色记忆任务。在平均年龄及合并情境下，模型对最大记忆容量的估计约为 3.07 项。 | 作为同时保持数项信息的量级参照。彩色圆盘、学科概念和读者已熟悉的知识组块并不等价。 |
| [张冬梅、路海东，2019](https://psybeh.tjnu.edu.cn/EN/Y2019/V17/I1/83) | 240 名大学生参加文本学习实验。低先备知识组在模型及图文组织条件下优于仅有文字或无组织者的条件，高先备知识组不同条件间未见显著差异。 | 同样的材料对新手和熟练者的难度不同。优先利用已经表现出的理解和误解来决定怎样组织内容。实验中的模型也不能直接等同于树状图。 |
| [Krieglstein 等，2022，实验设计与结果](https://link.springer.com/article/10.1007/s11423-022-10083-2) | 对 122 名大学生的分析中，概念图结构是否清晰对迷失感有显著影响。把同一内容分成 50 或 77 个节点，节点数对迷失感的主效应未达显著。 | 图要揭示真实层级。研究中的所有人都看了图，不能由此推出多少个知识点起必须加图。 |

## 数量如何进入决策

这些研究没有直接给出普通读者在什么章节长度下需要树状图。参考成人短时记忆任务中约三项的量级，我们把**同一问题开始需要同时处理第四项知识**设为复查起点。这个转换是编写者的选择，不能解释为人的理解上限或经过验证的最优阈值。

达到起点还要检验两件事。第一，读者是否需要跨小节找依据、反复切换层级或区分相似概念。第二，把这些内容按上位概念放到一起，是否比已有材料更能解决这个难点。两者都成立才默认另加章图。小节很多但只使用一条规则，或者已有足够清楚的表格，都不再画图。学生明确提出需求时优先按其要求。

若后续有学习者的实际作答记录，比较看图前后能否解释分类依据、在新情境中独立判断以及隔一段时间后能否回忆关键区别。只有偏好或主观好评，还不足以证明记忆或迁移改善。实际使用见[树状思维导图指南](../skills/e-s-v/references/learning-map.md)。

## 从 GitHub 的思维导图技能中借鉴了什么

- [Xmind 的语义检查](https://github.com/xmindltd/xmind-cli/blob/8d3fe0e58379286a2cfdc47ee628b6d3e6fc6ce0/skills/xmind-file/SKILL.md#L122-L136)提醒编写者检查一级分支是否各有不同含义，关键层级是否能在图上直接看到。
- [ProcessOn 的材料分析](https://github.com/processonai/processon-skills/blob/2ecc04ce9a0b33d2e828cbcb210ecc46831aea39/skills/processon-mindmap-generator/SKILL.md#L54-L83)把图例、方向和表格字段纳入梳理，再辨别分类、对比和因果。
- [study-mindmap](https://github.com/2362094903-ops/study-assistant-skills/blob/3f555b845ac1cd4ede03d9b78b0138de1011116a/study-mindmap/SKILL.md#L20-L33)把叶节点对应到能单独讲解和检验的内容。交互式搜索展开命中分支，让读者看得到所在位置。
- [Markmap 中文技能](https://github.com/fengyunzaidushi/markmap-skill/blob/624fdf2a29c6869d5498758cea75668b187ce4f7/skills/markmap-analogy-mindmap/SKILL.md#L10-L36)以真实主题和完整术语组织层级。这里不照搬固定的分支上限，避免为凑数而增删内容。
