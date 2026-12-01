#!/usr/bin/env python3
"""
一键运行行业分析 (run_analysis.py)
==================================

【作用】
将 industry-analysis Skill 的完整流程串联为统一入口。
用户只需提供行业名称，脚本自动执行数据采集 → 分析 → 报告生成全流程。

【用法】
  python scripts/run_analysis.py <行业名> [选项]

【示例】
  python scripts/run_analysis.py 新能源汽车
  python scripts/run_analysis.py 半导体 --region 全球 --focus 竞争格局
  python scripts/run_analysis.py SaaS --audience 投资

【依赖】
- Python 3.8+
- (可选) matplotlib → 图表生成
- (可选) Node.js + docx → Word 报告生成

【注意】
本脚本为流程编排工具，实际数据采集和分析依赖 WorkBuddy Agent 执行。
单独运行本脚本会打印执行计划，不会自动搜索网络数据。
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent


def print_header():
    print("=" * 60)
    print("  行业深度分析工具 (industry-analysis v1.1)")
    print("=" * 60)
    print()


def print_execution_plan(args):
    """打印执行计划（供 Agent 执行参考）"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    today = datetime.now().strftime("%Y-%m-%d")

    plan = f"""
📋 执行计划
{'─' * 50}
行业：{args.industry}
地域：{args.region}
时间范围：{args.time_range}
关注维度：{', '.join(args.focus) if args.focus else '全部四维度'}
目标读者：{args.audience}
计划时间：{now}
{'─' * 50}

执行步骤：

  [第 1 步] 创建 Shaping/ 和 Shaping/charts/ 目录
  [第 2 步] 数据采集
    → python scripts/fetch_market_data.py checklist
    → python scripts/fetch_market_data.py template {args.industry}
    → WebSearch + WebFetch 填充数据
    → 写入 Shaping/00_数据采集.json
    → python scripts/fetch_market_data.py validate Shaping/00_数据采集.json

  [第 3 步] 行业概览 → Shaping/01_行业概览.md
  [第 4 步] 4P 分析 → Shaping/02_4P分析.md
  [第 5 步] 行业特征 → Shaping/03_行业特征.md
  [第 6 步] 行业竞争 → Shaping/04_行业竞争.md
  [第 7 步] 总结展望 → Shaping/05_总结与展望.md
  [第 8 步] 执行摘要 → Shaping/06_执行摘要.md

  [图表] 生成图表
    → python scripts/gen_chart.py Shaping/00_数据采集.json Shaping/charts/

  [合并] 合并报告
    → python scripts/build_report.py --mode merge Shaping/

  [导出] 生成 Word
    → node scripts/convert_report.js Shaping/{args.industry}_行业分析报告_{today}.md Shaping/{args.industry}_行业分析报告_{today}.docx

{'─' * 50}

📦 最终交付物：
  Shaping/{args.industry}_行业分析报告_{today}.docx  ← 正式报告
  Shaping/{args.industry}_行业分析报告_{today}.md    ← 速读版
  Shaping/charts/                                      ← 图表目录

💡 提示：本计划需由 WorkBuddy Agent 执行。
    直接对 Agent 说"执行以上计划"即可开始分析。
"""
    print(plan)


def check_environment():
    """检查运行环境"""
    issues = []
    
    # Check Python
    try:
        import sys
        if sys.version_info < (3, 8):
            issues.append("Python 版本过低（需要 3.8+）")
    except Exception:
        issues.append("无法检测 Python 版本")
    
    # Check scripts directory
    required_scripts = [
        "fetch_market_data.py",
        "build_report.py",
        "gen_chart.py",
        "convert_report.js",
    ]
    for script in required_scripts:
        if not (SCRIPT_DIR / script).exists():
            issues.append(f"缺少脚本：scripts/{script}")
    
    # Check references
    required_refs = [
        "market-sizing-framework.md",
        "competitive-landscape.md",
        "data-source-priority.md",
    ]
    refs_dir = PROJECT_DIR / "references"
    for ref in required_refs:
        if not (refs_dir / ref).exists():
            issues.append(f"缺少参考文档：references/{ref}")
    
    if issues:
        print("\n⚠️ 环境检查发现问题：")
        for issue in issues:
            print(f"  - {issue}")
        print("\n[提示] 部分功能可能无法正常使用，但核心流程不受影响。")
    else:
        print("✅ 环境检查通过")
    
    return len(issues) == 0


def main():
    print_header()
    
    parser = argparse.ArgumentParser(
        description="一键运行行业分析",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run_analysis.py 新能源汽车
  python run_analysis.py 半导体 --region 全球
  python run_analysis.py SaaS --audience 投资 --focus 竞争格局
        """
    )
    parser.add_argument("industry", nargs="?", default=None, help="行业名称（如：新能源汽车、SaaS、半导体）")
    parser.add_argument("--region", default="中国", help="地域范围（默认：中国）")
    parser.add_argument("--time-range", default="近5年", help="时间范围（默认：近5年）")
    parser.add_argument("--focus", nargs="*", default=None, help="关注维度（可选：行业概览 4P 行业特征 竞争分析）")
    parser.add_argument("--audience", default="战略", choices=["投资", "战略", "学习", "入门"],
                        help="目标读者（默认：战略）")
    parser.add_argument("--check-env", action="store_true", help="仅检查环境")
    parser.add_argument("--plan-only", action="store_true", help="仅打印执行计划")

    args = parser.parse_args()
    
    if args.check_env:
        check_environment()
        return
    
    if not args.industry:
        print("[提示] 请指定要分析的行业名称。")
        print("用法：python run_analysis.py <行业名>")
        print()
        print("示例：")
        print("  python run_analysis.py 新能源汽车")
        print("  python run_analysis.py 半导体 --region 全球")
        return
    
    check_environment()
    print_execution_plan(args)

    # Write the execution plan to a file for Agent to pick up
    plan_file = PROJECT_DIR / "Shaping" / ".execution_plan.json"
    try:
        plan_file.parent.mkdir(parents=True, exist_ok=True)
        plan_data = {
            "industry": args.industry,
            "region": args.region,
            "time_range": args.time_range,
            "focus": args.focus or ["行业概览", "4P", "行业特征", "竞争分析"],
            "audience": args.audience,
            "planned_at": datetime.now().isoformat(),
            "version": "1.1",
        }
        with open(plan_file, "w", encoding="utf-8") as f:
            json.dump(plan_data, f, ensure_ascii=False, indent=2)
        print(f"📝 执行计划已写入：{plan_file}")
    except Exception as e:
        print(f"[警告] 无法写入执行计划：{e}")

    print("\n🚀 下一步：将以上执行计划交给 WorkBuddy Agent 执行即可。")


if __name__ == "__main__":
    main()
