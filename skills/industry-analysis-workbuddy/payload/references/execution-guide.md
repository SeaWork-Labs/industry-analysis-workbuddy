# 执行与交付指南

## 目录

1. 工作目录
2. 数据采集
3. 分章写作
4. 图表
5. 合并与导出
6. 降级策略

## 1. 工作目录

在用户任务目录创建独立输出目录，不把运行产物写入 Skill 目录。默认结构：

```text
Shaping/
├── 00_数据采集.json
├── 01_行业概览.md
├── 02_4P分析.md
├── 03_行业特征.md
├── 04_行业竞争.md
├── 05_总结与展望.md
├── 06_执行摘要.md
├── charts/
├── <行业>_行业分析报告_<日期>.md
└── <行业>_行业分析报告_<日期>.docx
```

如果目录已有其他任务产物，使用带行业和日期的子目录，避免覆盖。

## 2. 数据采集

先读取 `data-source-priority.md`，再生成采集清单与模板：

```bash
python scripts/fetch_market_data.py checklist
python scripts/fetch_market_data.py template <行业名>
```

将数据写入 `00_数据采集.json`，至少包含：指标、值、单位、统计期、地域、口径、来源机构、文档标题、发布日期、链接、访问日期、来源等级、核验状态和备注。

最低采集门槛：市场规模/增速至少一组可靠数据，主要玩家至少三家，来源记录至少三条。达不到时可以继续研究，但必须在摘要和限制中显著披露。

## 3. 分章写作

按 `01` 至 `05` 依次写入，每章完成后立即保存。`06_执行摘要.md` 最后写，不重新搜索数据，只提炼前文。

- `01`：市场规模、阶段、趋势。
- `02`：Product、Price、Place、Promotion。
- `03`：技术壁垒、政策、产业链。
- `04`：竞争类型、集中度、主要玩家、策略。
- `05`：洞察、行动建议、风险与监测指标。
- `06`：200–400 字摘要及 3–5 条关键结论。

每章都保持“数据/事实—分析—决策含义—限制”的结构。

## 4. 图表

从 `00_数据采集.json` 生成基础图表：

```bash
python scripts/gen_chart.py Shaping/00_数据采集.json Shaping/charts/
```

常见文件：`market_size_chart.png`、`market_share_pie.png`、`value_chain_flow.png`、`industry_radar.png`。章节中使用相对链接，例如：

```markdown
![市场规模与增速](charts/market_size_chart.png)
```

没有可靠份额、时间序列或维度评分时，不生成对应图表；用表格和文字说明缺口。

## 5. 合并与导出

合并顺序为 `06 → 01 → 02 → 03 → 04 → 05`：

```bash
python scripts/build_report.py --mode merge Shaping/
```

Markdown 转 Word：

```bash
node scripts/convert_report.js <报告.md> <报告.docx>
```

Word 导出需要 Node.js `docx` 包；图表需要 Python `matplotlib`。依赖缺失时先交付完整 Markdown，并说明未生成 Word/图表的原因，不阻断核心研究。

## 6. 降级策略

- 搜索无结果：换关键词、语言、时间或地域三轮后标记暂缺。
- 页面不可访问：查同机构其他页面、公告或存档；不要引用未打开的搜索摘要作为核心证据。
- 数据冲突：并列数值和口径，说明采用哪个及原因。
- 图表失败：保留数据表与文字，不放空白图。
- 合并缺章：补齐缺章后再合并；若用户明确只需部分分析，则在目录说明省略范围。
- Word 失败：交付 Markdown 和图表目录，并记录依赖/错误信息。
