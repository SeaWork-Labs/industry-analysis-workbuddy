#!/usr/bin/env python3
"""
行业数据采集脚手架 (fetch_market_data.py)
=========================================

【作用】
- 不直接抓取数据（避免抓取脚本脆弱、维护成本高）
- 提供「数据采集清单 + 数据模板」，引导 Agent 规范化采集
- 输出标准 JSON，方便下游脚本（build_report.py）使用

【用法】
1. 在 Skill 主流程第一步、第四步中调用
2. Agent 根据清单通过 WebSearch / WebFetch 填充数据
3. 保存为 JSON 文件，文件名规范：{行业名}_data_{日期}.json

【数据模板】
见下方 DATA_SCHEMA
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Any

# ============================================================
# 数据采集清单（Agent 据此检索）
# ============================================================

DATA_CHECKLIST = {
    "市场规模": {
        "必填": [
            {"字段": "current_size", "说明": "当前市场规模", "单位": "亿元/亿美元", "时间": "最新年份"},
            {"字段": "current_size_unit", "说明": "单位", "示例": ["亿元", "亿美元", "万辆", "万吨"]},
            {"字段": "historical_3y", "说明": "近 3 年市场规模", "格式": "[{'year': 2022, 'value': 1000}, ...]"},
            {"字段": "cagr_5y", "说明": "近 5 年 CAGR", "单位": "%"},
        ],
        "选填": [
            {"字段": "forecast_3y", "说明": "未来 3 年预测", "格式": "[{'year': 2026, 'value': 1500}, ...]"},
            {"字段": "global_size", "说明": "全球市场规模对照", "用途": "看中国占比"},
            {"字段": "market_segments", "说明": "细分市场占比", "格式": "[{'segment': 'A', 'share': 30}, ...]"},
        ],
    },
    "发展阶段": {
        "必填": [
            {"字段": "stage", "说明": "当前阶段", "枚举": ["导入期", "成长期", "成熟期", "衰退期"]},
            {"字段": "stage_evidence", "说明": "判定依据", "格式": "3 条以上数据支撑"},
        ],
    },
    "4P": {
        "Product": [
            {"字段": "product_categories", "说明": "产品分类", "格式": "[{'category': 'A', 'share': 30, 'representative_players': ['X', 'Y']}, ...]"},
            {"字段": "tech_barrier", "说明": "技术壁垒", "枚举": ["高", "中", "低"]},
            {"字段": "differentiation", "说明": "产品差异化", "枚举": ["高", "中", "低"]},
        ],
        "Price": [
            {"字段": "price_range", "说明": "价格区间", "格式": "{'min': 100, 'max': 1000, 'median': 500}"},
            {"字段": "pricing_strategy", "说明": "主流定价策略", "枚举": ["成本导向", "市场导向", "价值导向"]},
            {"字段": "price_war", "说明": "是否存在价格战", "类型": "bool"},
        ],
        "Place": [
            {"字段": "channel_mix", "说明": "渠道占比", "格式": "[{'channel': '线上', 'share': 40}, ...]"},
            {"字段": "channel_concentration", "说明": "渠道集中度", "枚举": ["高", "中", "低"]},
        ],
        "Promotion": [
            {"字段": "marketing_intensity", "说明": "营销费用率（行业均值）", "单位": "%"},
            {"字段": "main_channels", "说明": "主流营销渠道", "格式": "['广告', '内容营销', '直播', ...]"},
        ],
    },
    "行业特征": {
        "必填": [
            {"字段": "tech_barrier_level", "说明": "技术壁垒等级", "枚举": ["高", "中", "低"]},
            {"字段": "rd_intensity", "说明": "行业 R&D 投入占比均值", "单位": "%"},
            {"字段": "policy_environment", "说明": "政策环境", "枚举": ["鼓励", "中性", "限制"]},
        ],
        "选填": [
            {"字段": "value_chain", "说明": "价值链分布（上下游利润占比）", "格式": "{'upstream': 30, 'midstream': 40, 'downstream': 30}"},
            {"字段": "key_segments", "说明": "产业链关键环节", "格式": "['XX 设备', 'YY 材料']"},
        ],
    },
    "竞争格局": {
        "必填": [
            {"字段": "competition_type", "说明": "竞争类型", "枚举": ["完全竞争", "垄断竞争", "寡头垄断", "完全垄断"]},
            {"字段": "cr3", "说明": "CR3 集中度", "单位": "%"},
            {"字段": "top_players", "说明": "前 3-5 家企业", "格式": "[{'name': 'X', 'share': 25, 'revenue': 1000, 'highlight': '一句话核心竞争力'}, ...]"},
        ],
        "选填": [
            {"字段": "hhi", "说明": "HHI 指数"},
            {"字段": "main_strategies", "说明": "主流竞争策略", "格式": "['成本领先', '差异化']"},
        ],
    },
    "数据源": {
        "必填": [
            {"字段": "sources", "说明": "数据来源清单", "格式": "[{'org': 'XX', 'report': 'YY', 'date': '2024-01', 'url': '...', 'tier': 1}, ...]"},
        ],
    },
}


def create_data_template(industry: str) -> dict[str, Any]:
    """生成空白数据模板，供 Agent 填充"""
    template = {
        "industry": industry,
        "collection_date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "data": {},
        "sources": [],
        "notes": [],
    }
    return template


def detect_conflicts(data: dict[str, Any]) -> list[str]:
    """
    检测数据冲突（同一字段有多个来源且差异 >15%）。
    返回冲突描述列表，若无可信冲突则返回空。
    
    注意：此函数检测 DATA_CHECKLIST 中「选填」的 multi_source 字段，
    即 Agent 在填充 JSON 时可以附带 [{"source": "来源A", "value": 100}, {"source": "来源B", "value": 130}] 格式的数据。
    """
    warnings = []
    
    def check_field(name, sources, tolerance=0.15):
        if not sources or len(sources) < 2:
            return
        values = [s.get("value") for s in sources if s.get("value") is not None]
        if len(values) < 2:
            return
        max_v, min_v = max(values), min(values)
        if min_v == 0:
            return
        diff_pct = abs(max_v - min_v) / min_v
        if diff_pct > tolerance:
            source_names = [s.get("source", "?") for s in sources]
            warnings.append(
                f"⚠️ 数据冲突 [{name}]：来源差异 {diff_pct:.0%}（{', '.join(source_names)}），"
                f"取值范围 {min_v} ~ {max_v}"
            )
    
    market = data.get("data", {}).get("市场规模", {})
    check_field("市场规模", market.get("multi_source", []))
    check_field("CAGR", market.get("cagr_sources", []))
    
    competition = data.get("data", {}).get("竞争格局", {})
    check_field("CR3", competition.get("cr3_sources", []))
    
    return warnings


def save_data(data: dict[str, Any], output_dir: str = ".") -> str:
    """保存数据为 JSON 文件"""
    industry = data.get("industry", "unknown")
    date = data.get("collection_date", datetime.now().strftime("%Y-%m-%d"))
    filename = f"{industry}_data_{date}.json"
    filepath = Path(output_dir) / filename
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return str(filepath)


def print_checklist():
    """打印数据采集清单（供 Agent 参考）"""
    print("=" * 60)
    print("行业分析数据采集清单")
    print("=" * 60)
    for dimension, fields in DATA_CHECKLIST.items():
        print(f"\n【{dimension}】")
        for field in fields.get("必填", []):
            print(f"  必填：{field['字段']} - {field['说明']}")
        for field in fields.get("选填", []):
            print(f"  选填：{field['字段']} - {field['说明']}")


# ============================================================
# 命令行入口
# ============================================================

if __name__ == "__main__":
    import sys

    # Quick help for no-args
    if len(sys.argv) < 2:
        print("=" * 60)
        print("行业分析数据采集工具 (fetch_market_data.py)")
        print("=" * 60)
        print()
        print("用法：")
        print("  python fetch_market_data.py checklist              # 打印数据采集清单")
        print("  python fetch_market_data.py template <行业名>      # 生成空白数据模板")
        print("  python fetch_market_data.py validate <JSON文件>    # 验证已采集数据的完整性")
        print("  python fetch_market_data.py help                   # 显示此帮助")
        print()
        print("依赖：Python 3.8+（无外部依赖）")
        sys.exit(0)

    if sys.argv[1] == "help":
        print("=" * 60)
        print("行业分析数据采集工具 (fetch_market_data.py)")
        print("=" * 60)
        print()
        print("用法：")
        print("  python fetch_market_data.py checklist              # 打印数据采集清单")
        print("  python fetch_market_data.py template <行业名>      # 生成空白数据模板")
        print("  python fetch_market_data.py validate <JSON文件>    # 验证已采集数据的完整性")
        print()
        exit(0)

    if sys.argv[1] == "checklist":
        print_checklist()
    elif sys.argv[1] == "template":
        industry = sys.argv[2] if len(sys.argv) > 2 else "示例行业"
        template = create_data_template(industry)
        print(json.dumps(template, ensure_ascii=False, indent=2))
    elif sys.argv[1] == "validate":
        if len(sys.argv) < 3:
            print("[错误] validate 模式需要指定 JSON 文件路径")
            print("用法：python fetch_market_data.py validate Shaping/00_数据采集.json")
            sys.exit(1)
        json_path = sys.argv[2]
        if not Path(json_path).exists():
            print(f"[错误] 文件不存在：{json_path}")
            sys.exit(1)
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            issues = validate_data(data)
            if issues:
                print(f"[警告] 发现 {len(issues)} 个数据完整性问题：")
                for issue in issues:
                    print(f"  - {issue}")
            else:
                print("[OK] 数据完整性验证通过")
            
            # Also check for data conflicts
            conflicts = detect_conflicts(data)
            if conflicts:
                print(f"\n[警告] 发现 {len(conflicts)} 个数据冲突（差异 > 15%）：")
                for c in conflicts:
                    print(f"  {c}")
            else:
                print("[OK] 未发现数据冲突")
        except json.JSONDecodeError as e:
            print(f"[错误] JSON 解析失败：{e}")
            sys.exit(1)
    else:
        print(f"[错误] 未知命令：{sys.argv[1]}")
        print("可用命令：checklist, template, validate, help")
        sys.exit(1)
