# gen_chart.py - Generate market size chart PNG for industry analysis report
import json, sys, os
from pathlib import Path

def generate_charts(data_json_path, charts_dir):
    # Validate input
    if not os.path.exists(data_json_path):
        print(f"[错误] 数据文件不存在：{data_json_path}")
        print("[建议] 请先完成数据采集步骤")
        return
    
    try:
        with open(data_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"[错误] JSON 解析失败：{e}")
        return
    except Exception as e:
        print(f"[错误] 读取数据文件失败：{e}")
        return
    
    os.makedirs(charts_dir, exist_ok=True)
    
    # Extract market data
    market = data.get("data", {}).get("市场规模", {})
    hist = market.get("historical_5y", [])
    if not hist:
        print("[跳过] 无历史数据")
        return
    
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.ticker as ticker
        
        # Chinese font
        matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
        matplotlib.rcParams["axes.unicode_minus"] = False
        
        COLORS = {"primary": "#1F4E79", "secondary": "#5B9BD5", "accent": "#ED7D31", "gray": "#A5A5A5"}
        
        years = [str(h["year"]) for h in hist]
        values = [h["value"] for h in hist]
        growths = [h.get("growth") for h in hist]
        
        fig, ax1 = plt.subplots(figsize=(10, 5.5))
        
        # Bars
        bars = ax1.bar(years, values, color=COLORS["primary"], width=0.55, label="销量（万辆）", zorder=2)
        ax1.set_ylabel("万辆", fontsize=11, color=COLORS["primary"])
        ax1.set_ylim(0, max(values) * 1.2)
        ax1.tick_params(axis="y", colors=COLORS["primary"])
        
        # Value labels on bars
        for bar, val in zip(bars, values):
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 20,
                     f"{val:.0f}", ha="center", va="bottom", fontsize=9, color=COLORS["primary"], fontweight="bold")
        
        # Growth rate line (skip None values)
        ax2 = ax1.twinx()
        valid_years = [y for y, g in zip(years, growths) if g is not None]
        valid_growths = [g for g in growths if g is not None]
        if valid_growths:
            ax2.plot(valid_years, valid_growths, color=COLORS["accent"], linewidth=2.5,
                     marker="o", markersize=6, label="同比增速（%）", zorder=3)
            for y, g in zip(valid_years, valid_growths):
                ax2.text(years.index(y), g + 5, f"{g:.1f}%", ha="center", fontsize=9, color=COLORS["accent"])
            ax2.set_ylabel("%", fontsize=11, color=COLORS["accent"])
            ax2.tick_params(axis="y", colors=COLORS["accent"])
            ax2.set_ylim(0, max(valid_growths) * 1.3)
        
        ax1.set_title("新能源汽车市场规模与增速（2020-2025）", fontsize=15, fontweight="bold", pad=15)
        ax1.grid(axis="y", color="#E8E8E8", linewidth=0.5, zorder=0)
        ax1.set_axisbelow(True)
        ax1.spines["top"].set_visible(False)
        ax2.spines["top"].set_visible(False)
        
        # Legend
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, fontsize=10)
        
        # Source note
        fig.text(0.99, 0.01, "数据来源：中国汽车工业协会、乘联会 | 2025年为估算值",
                 ha="right", fontsize=8, color="#888888")
        
        plt.tight_layout()
        chart_path = os.path.join(charts_dir, "market_size_chart.png")
        plt.savefig(chart_path, dpi=200, bbox_inches="tight", facecolor="white")
        plt.close()
        print(f"[OK] 图表已生成：{chart_path}")
        
        # Also generate market share pie chart if available
        competition = data.get("data", {}).get("竞争格局", {})
        top_players = competition.get("top_players", [])
        if top_players and len(top_players) >= 3:
            fig2, ax = plt.subplots(figsize=(8, 6))
            labels = [p["name"] for p in top_players[:5]]
            shares = [float(p.get("share_2026H1", p.get("share", "0")).replace("%", "")) for p in top_players[:5]]
            others_share = max(0, 100 - sum(shares))
            if others_share > 0:
                labels.append("其他")
                shares.append(others_share)
            
            pie_colors = [COLORS["primary"], COLORS["secondary"], COLORS["accent"], "#7B7B7B", "#A9D18E", "#D3D1C7"]
            wedges, texts, autotexts = ax.pie(
                shares, labels=labels, colors=pie_colors[:len(shares)],
                autopct="%1.1f%%", startangle=90, pctdistance=0.85
            )
            for t in autotexts:
                t.set_fontsize(10)
            ax.set_title("2026年H1 新能源汽车市场份额分布", fontsize=14, fontweight="bold", pad=15)
            fig2.text(0.99, 0.01, f"数据来源：乘联会 {data.get('collection_date', '')}",
                      ha="right", fontsize=8, color="#888888")
            plt.tight_layout()
            pie_path = os.path.join(charts_dir, "market_share_pie.png")
            plt.savefig(pie_path, dpi=200, bbox_inches="tight", facecolor="white")
            plt.close()
            print(f"[OK] 图表已生成：{pie_path}")
        
    except ImportError:
        print("[错误] matplotlib 未安装")
        print("[建议] 运行: pip install matplotlib")
        print("[跳过] 图表已跳过，报告将使用文字表格替代")
        return
    except Exception as e:
        print(f"[错误] 图表生成失败：{e}")
        import traceback; traceback.print_exc()
        print("[跳过] 报告文字部分不受影响")
        return

if __name__ == "__main__":
    data_json = sys.argv[1] if len(sys.argv) > 1 else "00_数据采集.json"
    charts_dir = sys.argv[2] if len(sys.argv) > 2 else "charts"
    generate_charts(data_json, charts_dir)
