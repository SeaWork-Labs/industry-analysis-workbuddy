# 行业分析

| 项目 | 信息 |
|---|---|
| Skill | `industry-analysis` |
| 版本 | `1.0.8` |
| 作者 | `Lucky-pl` |
| 版权 | Copyright © 2026 Lucky-pl |

## 简介

围绕市场规模与阶段、4P、技术与政策、产业链、竞争格局、主要玩家、趋势和进入建议开展结构化行业研究，并生成带来源与图表的报告。

执行规范以 [SKILL.md](SKILL.md) 为唯一来源。

## 快速使用

```text
请使用 $industry-analysis 研究中国人形机器人行业，覆盖近五年市场、产业链、竞争格局和进入风险。
```

## 关键资源

- `references/data-source-priority.md`：来源分级、检索和冲突处理。
- `references/market-sizing-framework.md`：市场规模、阶段与 4P。
- `references/competitive-landscape.md`：产业链和竞争分析。
- `references/chart-selection-guide.md`：图表选型。
- `references/execution-guide.md`：分章、合并与 Word 导出。
- `scripts/fetch_market_data.py`、`scripts/gen_chart.py`、`scripts/build_report.py`：确定性辅助工具。

## 质量边界

- 时效性数据必须联网核验，并记录来源、发布日期、统计期、单位和口径。
- 关键数字至少双源核对；单源或冲突必须披露。
- 找不到数据时标记暂缺，不编造精确值或市场份额。
- 本 Skill 不用于单家公司深度研究、个股建议或财务估值。

默认产物写入用户任务目录的独立 `Shaping/` 子目录；依赖缺失时应优先交付可验证的 Markdown，不伪造 Word 或图表文件。
