#!/usr/bin/env python3
"""
报告生成器 (build_report.py)
============================

【作用】
- build 模式：读取数据 JSON，按报告模板生成完整报告
- merge 模式：读取 Shaping/ 分章节文件，自动合并为完整报告

【用法】
  # build 模式：从 JSON 数据生成
  python build_report.py <数据JSON> <输出目录> --industry <行业名>

  # merge 模式：合并 Shaping/ 下的分章节文件
  python build_report.py --mode merge Shaping/

【示例】
  # build
  python build_report.py 新能源汽车_data_2025-07-17.json ./output/ --industry 新能源汽车

  # merge
  python build_report.py --mode merge ./Shaping/
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


# ============================================================
# 报告模板（与 assets/report-template.md 保持一致）
# ============================================================

REPORT_TEMPLATE = """# {industry} 行业深度分析报告

> 报告生成日期：{date}
> 数据采集日期：{collection_date}
> 分析框架：四维度深度分析（行业概览 + 4P + 行业特征 + 竞争分析）

---

## 一、执行摘要

### 核心结论
{exec_summary}

### 关键数据
{key_metrics}

---

## 二、行业概览

### 2.1 市场规模

{market_size_section}

>  **图表**：市场规模与增速双轴图
> ```python
> # 调用 show_widget 或 matplotlib 生成
> chart_data = {{
>     "years": {market_years},
>     "size": {market_size},
>     "growth": {market_growth}
> }}
> ```

### 2.2 发展阶段

**判定结果**：{stage}

**判定依据**：
{stage_evidence}

### 2.3 发展趋势

{trends}

---

## 三、4P 分析

### 3.1 Product（产品）
{product_section}

### 3.2 Price（价格）
{price_section}

### 3.3 Place（渠道）
{place_section}

### 3.4 Promotion（促销）
{promotion_section}

---

## 四、行业特征分析

### 4.1 技术壁垒
{tech_barrier_section}

### 4.2 政策环境
{policy_section}

### 4.3 产业链结构
{value_chain_section}

---

## 五、行业竞争分析

### 5.1 竞争格局

**竞争类型**：{competition_type}

**集中度**：CR3 = {cr3}%

>  **图表**：市场份额饼图
> ```python
> market_share_data = {market_share_data}
> ```

### 5.2 主要玩家

{top_players_table}

### 5.3 竞争策略
{strategies}

---

## 六、总结与展望

### 6.1 核心洞察
{insights}

### 6.2 投资/进入建议
{recommendations}

### 6.3 风险提示
{risks}

---

## 附录：数据来源

{data_sources}

---

*本报告由 industry-analysis Skill 自动生成*
*数据时效性说明：{data_freshness}*
"""


# ============================================================
# 数据 → 报告章节 转换
# ============================================================

def render_market_size(data: dict) -> str:
    """渲染市场规模章节"""
    market = data.get("市场规模", {})
    if not market:
        return "_数据暂缺_"
    lines = [
        f"- **当前规模**：{market.get('current_size', 'N/A')} {market.get('current_size_unit', '')}",
        f"- **近 5 年 CAGR**：{market.get('cagr_5y', 'N/A')}%",
    ]
    hist = market.get("historical_3y", [])
    if hist:
        lines.append("- **历史数据**：")
        for h in hist:
            lines.append(f"  - {h.get('year', '')}: {h.get('value', '')} {market.get('current_size_unit', '')}")
    return "\n".join(lines)


def render_4p(data: dict, dimension: str) -> str:
    """渲染 4P 任一维度"""
    p_data = data.get("4P", {}).get(dimension, [])
    if not p_data:
        return "_数据暂缺_"
    lines = []
    for item in p_data:
        lines.append(f"- **{item.get('字段', '')}**：{item.get('value', item.get('说明', ''))}")
    return "\n".join(lines) if lines else "_数据暂缺_"


def render_top_players(players: list) -> str:
    """渲染主要玩家表格"""
    if not players:
        return "_数据暂缺_"
    lines = [
        "| 排名 | 企业 | 市场份额 | 营收 | 核心竞争力 |",
        "|---|---|---|---|---|",
    ]
    for i, p in enumerate(players, 1):
        lines.append(
            f"| {i} | {p.get('name', '')} | {p.get('share', '')}% | {p.get('revenue', '')} | {p.get('highlight', '')} |"
        )
    return "\n".join(lines)


def render_data_sources(sources: list) -> str:
    """渲染数据源"""
    if not sources:
        return "_未提供数据源_"
    lines = []
    for s in sources:
        tier = s.get("tier", "?")
        org = s.get("org", "")
        report = s.get("report", "")
        date = s.get("date", "")
        conflict = s.get("conflict_note", "")
        note = f" ⚠️ {conflict}" if conflict else ""
        lines.append(f"- [Tier {tier}] {org} - {report} ({date}){note}")
    return "\n".join(lines)


def add_conflict_warnings(data: dict) -> str:
    """
    提取数据中的冲突信息，生成报告中的冲突标注章节。
    如果有冲突，返回 Markdown 段落；否则返回空字符串。
    """
    conflict_notes = data.get("conflict_notes", [])
    if not conflict_notes:
        return ""
    
    lines = [
        "\n### 数据一致性说明\n",
        "> ⚠️ 以下数据存在多源分歧，已按数据源权威性优先级处理：\n",
    ]
    for note in conflict_notes:
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


# ============================================================
# 合并章节（merge 模式）
# ============================================================

# 章节顺序映射：文件名前缀 → 合并后的章节标题
CHAPTER_ORDER = [
    ("06", "## 一、执行摘要"),
    ("01", "## 二、行业概览"),
    ("02", "## 三、4P 分析"),
    ("03", "## 四、行业特征分析"),
    ("04", "## 五、行业竞争分析"),
    ("05", "## 六、总结与展望"),
]

# 章节与图表文件的对应关系（如果章节内容中缺少 ![...](...) 引用，则自动注入）
CHAPTER_CHART_MAP = {
    "01": ["market_size_chart.png", "market_growth_chart.png"],
    "03": ["value_chain_flow.png", "industry_radar.png"],
    "04": ["market_share_pie.png"],
}

# 章节间衔接的过渡语（根据章节对定制）
TRANSITIONS = {
    ("01", "02"): "\n\n*（基于行业概览的市场背景，以下对该行业的营销组合展开 4P 分析。）*\n",
    ("02", "03"): "\n\n*（基于 4P 分析的产品与渠道发现，以下深入行业结构特征。）*\n",
    ("03", "04"): "\n\n*（基于行业特征的技术与产业链背景，以下聚焦竞争态势。）*\n",
    ("04", "05"): "\n\n*（基于竞争分析的核心发现，以下提出总结性判断与建议。）*\n",
}


def merge_chapters(shaping_dir: Path) -> str:
    """合并 Shaping/ 目录下的分章节文件

    Args:
        shaping_dir: Shaping/ 目录路径

    Returns:
        合并后的完整报告字符串
    """
    if not shaping_dir.exists():
        print(f"[错误] Shaping 目录不存在：{shaping_dir}", file=sys.stderr)
        print("[建议] 请先完成数据采集和分析步骤，确保 Shaping/ 目录已创建", file=sys.stderr)
        sys.exit(1)

    # 定位文件
    chapter_files = {}
    for f in shaping_dir.glob("*.md"):
        name = f.stem  # e.g. "01_行业概览"
        prefix = name[:2]  # "01"
        chapter_files[prefix] = f

    if not chapter_files:
        print("[错误] Shaping/ 目录下没有找到任何章节文件（.md）", file=sys.stderr)
        print(f"[建议] 请检查目录路径：{shaping_dir}", file=sys.stderr)
        sys.exit(1)

    # 读取数据 JSON 获取行业名
    data_file = shaping_dir / "00_数据采集.json"
    industry = "未命名行业"
    collection_date = datetime.now().strftime("%Y-%m-%d")
    data_sources_text = ""

    if data_file.exists():
        try:
            with open(data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            industry = data.get("industry", "未命名行业")
            collection_date = data.get("collection_date", collection_date)
            data_sources_text = render_data_sources(data.get("sources", []))
        except (json.JSONDecodeError, KeyError):
            pass

    today = datetime.now().strftime("%Y-%m-%d")

    # 构建报告头
    report = f"# {industry} 行业深度分析报告\n\n"
    report += f"> 报告生成日期：{today}\n"
    report += f"> 数据采集日期：{collection_date}\n"
    report += f"> 分析框架：四维度深度分析（行业概览 + 4P + 行业特征 + 竞争分析）\n"
    report += "\n---\n"

    prev_prefix = None
    merged_sections = 0

    for prefix, section_title in CHAPTER_ORDER:
        chapter_file = chapter_files.get(prefix)
        if not chapter_file:
            print(f"[警告] 缺少章节文件 {prefix}_*.md，跳过", file=sys.stderr)
            continue

        with open(chapter_file, "r", encoding="utf-8") as f:
            content = f.read()

        # 去掉原文件的一级标题（如果有的话），避免重复
        lines = content.split("\n")
        cleaned_lines = []
        skip = False
        for line in lines:
            if line.startswith("# ") and not skip:
                skip = True
                continue  # 跳过原文件的一级标题行
            if skip and line.strip() == "":
                continue  # 跳过标题后的空行
            skip = False
            cleaned_lines.append(line)
        content = "\n".join(cleaned_lines).strip()

        # 添加过渡语
        if prev_prefix and prev_prefix in ["01", "02", "03", "04"]:
            transition_key = (prev_prefix, prefix)
            transition = TRANSITIONS.get(transition_key, "")
            if transition:
                report += transition

        # 添加章节标题和内容
        report += f"\n{section_title}\n\n"
        report += content

        # 自动注入图表：如果该章节对应有图表文件，且内容中缺少图片引用，则自动补入
        expected_charts = CHAPTER_CHART_MAP.get(prefix, [])
        if expected_charts and "![" not in content:
            charts_dir = shaping_dir / "charts"
            injected = []
            for chart_name in expected_charts:
                chart_path = charts_dir / chart_name
                if chart_path.exists():
                    report += f"\n\n![{chart_name.replace('.png', '').replace('_', ' ')}](charts/{chart_name})\n"
                    injected.append(chart_name)
            if injected:
                print(f"[图表] 已自动注入 {len(injected)} 张图表到章节 {prefix}：{', '.join(injected)}", file=sys.stderr)

        merged_sections += 1
        prev_prefix = prefix

    # 添加附录：数据来源
    if data_sources_text:
        report += f"\n\n---\n\n## 附录：数据来源\n\n{data_sources_text}"

    # 添加报告生成声明
    report += f"\n\n---\n\n"
    report += f"*本报告由 industry-analysis Skill v1.1 自动生成*\n"
    report += f"*基于公开数据源，仅供参考*\n"
    report += f"*报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}*\n"
    report += f"*数据时效性说明：{collection_date}*\n"

    # 保存合并后的报告
    date_str = datetime.now().strftime("%Y-%m-%d")
    out_file = shaping_dir / f"{industry}_行业分析报告_{date_str}.md"
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"[OK] 报告合并完成：{out_file}")
    print(f"[统计] 共合并 {merged_sections} 个章节，{len(report)} 字符")

    return report


# ============================================================
# 主流程
# ============================================================

def build_report(data: dict) -> str:
    """根据数据生成报告"""
    industry = data.get("industry", "未命名行业")
    today = datetime.now().strftime("%Y-%m-%d")
    collection_date = data.get("collection_date", today)

    market = data.get("市场规模", {})
    stage = data.get("发展阶段", {})
    features = data.get("行业特征", [])
    competition = data.get("竞争格局", {})

    # 提取历史年份与数值（用于图表占位符）
    hist = market.get("historical_3y", [])
    years = [h.get("year") for h in hist]
    sizes = [h.get("value") for h in hist]
    growths = [h.get("growth", 0) for h in hist]

    # 主要玩家
    top_players = competition.get("top_players", [])
    market_share_data = [{"name": p.get("name"), "share": p.get("share")} for p in top_players]

    # 执行摘要（从数据中提炼或留空待填充）
    exec_summary = "待填充（基于上方数据，提炼 3 条核心结论）"
    key_metrics = "待填充（市场规模、CAGR、CR3、阶段判定）"
    insights = "待填充（基于四维度分析的核心洞察）"
    recommendations = "待填充（基于行业判断的策略建议）"
    risks = "待填充（潜在风险与不确定性）"

    report = REPORT_TEMPLATE.format(
        industry=industry,
        date=today,
        collection_date=collection_date,
        exec_summary=exec_summary,
        key_metrics=key_metrics,
        market_size_section=render_market_size(data),
        market_years=json.dumps(years, ensure_ascii=False),
        market_size=json.dumps(sizes, ensure_ascii=False),
        market_growth=json.dumps(growths, ensure_ascii=False),
        stage=stage.get("stage", "未判定"),
        stage_evidence="\n".join([f"- {e}" for e in stage.get("stage_evidence", [])]) or "_待补充_",
        trends="\n".join([f"- {t}" for t in data.get("trends", [])]) or "_待补充_",
        product_section=render_4p(data, "Product"),
        price_section=render_4p(data, "Price"),
        place_section=render_4p(data, "Place"),
        promotion_section=render_4p(data, "Promotion"),
        tech_barrier_section="\n".join([f"- {item.get('字段', '')}: {item.get('value', '')}" for item in features]) or "_待补充_",
        policy_section=competition.get("policy_environment", "未说明"),
        value_chain_section=json.dumps(competition.get("value_chain", {}), ensure_ascii=False) or "_待补充_",
        competition_type=competition.get("competition_type", "未判定"),
        cr3=competition.get("cr3", "N/A"),
        market_share_data=json.dumps(market_share_data, ensure_ascii=False),
        top_players_table=render_top_players(top_players),
        strategies=", ".join(competition.get("main_strategies", [])) or "_待补充_",
        insights=insights,
        recommendations=recommendations,
        risks=risks,
        data_sources=render_data_sources(data.get("sources", [])),
        data_freshness=data.get("collection_date", today),
    )
    return report


def main():
    parser = argparse.ArgumentParser(description="行业分析报告生成器")
    parser.add_argument("input_path", help="数据 JSON 文件路径 或 Shaping/ 目录路径（merge 模式下）")
    parser.add_argument("output_dir", nargs="?", default=None, help="输出目录（merge 模式下可省略）")
    parser.add_argument("--industry", default=None, help="行业名（默认从 JSON 读取）")
    parser.add_argument("--mode", choices=["build", "merge"], default="build",
                        help="build: 从 JSON 生成报告 | merge: 合并 Shaping/ 分章节文件")
    args = parser.parse_args()

    input_path = Path(args.input_path)

    if args.mode == "merge":
        # 合并模式：读取 Shaping/ 目录下的分章节文件，合并为一份完整报告
        merge_chapters(input_path)
    else:
        # 构建模式：从 JSON 数据生成完整报告
        if not args.output_dir:
            print("[错误] build 模式需要指定 output_dir", file=sys.stderr)
            sys.exit(1)
        if not input_path.exists():
            print(f"[错误] 数据文件不存在：{input_path}", file=sys.stderr)
            sys.exit(1)
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        report = build_report(data)

        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        industry = args.industry or data.get("industry", "未命名")
        date = datetime.now().strftime("%Y-%m-%d")
        out_file = output_dir / f"{industry}_行业分析报告_{date}.md"
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(report)

        print(f"[OK] 报告已生成：{out_file}")


if __name__ == "__main__":
    main()
