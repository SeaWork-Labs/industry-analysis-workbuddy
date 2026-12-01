---
name: industry-analysis-workbuddy
version: 1.0.8
display_name: 行业分析
display_name_en: Industry Analysis
description: 对指定行业或赛道开展结构化研究，覆盖市场规模与阶段、4P、技术与政策、产业链、竞争格局、主要玩家、趋势、进入建议和风险，并生成带来源与图表的 Markdown/Word 报告。用户要求分析某行业、研究赛道、市场研究、行业洞察、产业链或竞争格局，或为进入/投资某行业做研究时使用；单家公司研究、个股建议、财务估值或简单概念问答不使用。
description_zh: 对指定行业或赛道开展结构化研究，覆盖市场规模与阶段、4P、技术与政策、产业链、竞争格局、主要玩家、趋势、进入建议和风险，并生成带来源与图表的 Markdown/Word 报告。
description_en: Conduct structured research on a specified industry or sector, covering market size and stage, the 4Ps, technology and policy, the value chain, competitive landscape, key players, trends, entry recommendations, and risks, delivering Markdown/Word reports with cited sources and charts. Use when the user asks to analyze an industry, research a sector, conduct market research, seek industry insights, map a value chain or competitive landscape, or research before entering or investing in an industry; not for single-company deep dives, stock recommendations, financial valuation, or simple conceptual Q&A.
---

# 行业分析

## 核心原则

- 先界定行业、地域、时间、口径、目标读者和决策问题；行业名称有歧义时必须澄清。
- 对可能变化的数据联网核验，优先官方、监管、协会、公司年报/公告和研究机构原始报告。
- 每个数字注明来源、发布日期、统计期、单位和口径；事实、估算与推断分开。
- 关键数据至少双源核对；单源时明确标记，冲突时并列口径，不静默二选一。
- 找不到数据时写“暂缺/未公开”，不要编造；建议与风险必须能回到前文证据。

## 输入默认值

| 参数 | 默认值 |
|---|---|
| 行业 | 必填；缺失时询问 |
| 地域 | 中国 |
| 时间 | 历史近 5 年，预测未来 3 年 |
| 重点 | 市场、4P、行业特征、竞争四维度 |
| 读者 | 战略/业务决策者 |
| 输出 | Markdown + Word；用户指定时覆盖 |

## 执行流程

1. **定义边界**：写出行业定义、包含/排除范围、价值链位置、地域、时间和分析目的。不要把相邻市场混为同一口径。
2. **制定证据计划**：读取 [data-source-priority.md](references/data-source-priority.md)，列出市场规模、增速、价格、渠道、政策、产业链、集中度和主要玩家所需证据。
3. **采集并记录**：优先一手来源，记录链接、机构、标题、发布日期、数据期、数值、单位、口径和访问日期。搜索失败时换同义词、扩大时间/地域或改用英文，共最多三轮；仍失败则标记缺口并继续。
4. **验证数据**：检查币种、名义/实际值、出货量/收入、终端/出厂口径、自然年/财年和预测/实际值。核心数据双源核对；发现冲突时解释差异来源。
5. **分章分析**：
   - 市场概览与 4P：读取 [market-sizing-framework.md](references/market-sizing-framework.md)。
   - 技术、政策、产业链和竞争：读取 [competitive-landscape.md](references/competitive-landscape.md)。
   - 每个结论遵循“证据 → 判断 → 影响”，避免只堆数据。
6. **计算关键指标**：按可得数据计算 CAGR、CR3/CR5、HHI、价格带、渠道占比等；写出公式、区间和假设。无法计算时不要伪造精确值。
7. **生成图表**：读取 [chart-selection-guide.md](references/chart-selection-guide.md) 和 `assets/chart-style-guide.md`，只为有可靠数据的关系生成图表；图题、单位、时间、样本和来源必须完整。
8. **形成建议**：从规模/增速、利润池、壁垒、竞争、政策和执行条件综合给出进入/投资/经营建议，并列出反证、风险、领先指标和待验证假设。
9. **整合与验证**：按 [execution-guide.md](references/execution-guide.md) 分段落盘、合并并导出。核对正文、表格、图表、摘要中的数字与口径一致，删除所有占位符。

## 最低分析结构

1. 执行摘要：3–5 条核心结论、行动含义和置信度。
2. 行业定义与研究边界。
3. 市场规模、历史增速、阶段和趋势。
4. 4P：产品、价格、渠道、推广。
5. 技术壁垒、政策环境和产业链利润分布。
6. 竞争格局、集中度、主要玩家和策略。
7. 进入/投资建议、关键风险和监测指标。
8. 方法、假设、数据缺口和来源清单。

用户只关心某一维度时，可压缩其他章节，但仍保留边界、来源、风险和限制。

## 按需资源路由

- 如果要判断数据源优先级、设计搜索词、查 TOP 企业或处理来源冲突，读取 [data-source-priority.md](references/data-source-priority.md)。
- 如果要估算市场规模、判断行业阶段或执行 4P，读取 [market-sizing-framework.md](references/market-sizing-framework.md)。
- 如果要分析技术/政策/产业链、CR3/CR5/HHI 或主要玩家，读取 [competitive-landscape.md](references/competitive-landscape.md)。
- 如果要选图、处理数据不足或统一图表元素，读取 [chart-selection-guide.md](references/chart-selection-guide.md)；视觉样式再读取 `assets/chart-style-guide.md`。
- 如果要创建章节目录、运行脚本、合并 Markdown 或导出 Word，读取 [execution-guide.md](references/execution-guide.md)。
- 如果遇到旧数据、网页不可达、数据冲突、图表/Word 失败或冷门行业，读取 [faq-and-anti-patterns.md](references/faq-and-anti-patterns.md)。
- 如果需要报告骨架，使用 `assets/report-template.md`；需要成品风格参考时再读取 `examples/新能源汽车_行业分析报告_样例.md`。

不要一次性加载全部资源。

## 质量闸门

- 行业边界、地域、时间、币种、单位和统计口径明确。
- 关键数字可追溯；预测与实际分开；冲突和单源数据已披露。
- 至少识别 3 家主要玩家；无可靠份额时不强算 HHI。
- 图表与正文数值一致，且包含标题、单位、时间和来源。
- 摘要不引入正文没有的新事实；建议有证据、条件和风险。
- 输出文件可打开，章节齐全，无“待填充”或虚构引用。
