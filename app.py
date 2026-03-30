"""
Streamlit Token消耗监控Web应用
"""
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from io import BytesIO
import json

from config import PRICING, FILTER_MODELS, set_filter_models, update_pricing, reset_pricing_to_default, get_pricing_dict, load_pricing_from_dict, save_pricing
from parser import parse_session

st.set_page_config(
    page_title="Token消耗监控",
    page_icon="📊",
    layout="wide"
)

# 侧边栏配置
st.sidebar.title("⚙️ 配置")
st.sidebar.header("模型过滤")
all_models = list(PRICING.keys())
selected_models = st.sidebar.multiselect(
    "选择要监控的模型",
    all_models,
    default=all_models
)
st.sidebar.write(f"已选 {len(selected_models)}/{len(all_models)} 个模型")

if st.sidebar.button("应用配置"):
    set_filter_models(selected_models)
    st.sidebar.success("✅ 配置已更新")

st.sidebar.divider()
st.sidebar.header("日期范围")
today = datetime.now().date()
week_ago = today - timedelta(days=7)

start_date = st.sidebar.date_input("开始日期", value=week_ago)
end_date = st.sidebar.date_input("结束日期", value=today)

if start_date > end_date:
    st.sidebar.error("❌ 开始日期不能晚于结束日期")
    st.stop()

# 格式化日期
start_str = start_date.strftime("%Y-%m-%d")
end_str = end_date.strftime("%Y-%m-%d")

# 主界面
st.title("📊 Token消耗监控")

# 导出功能区
st.header("📥 数据导出")
export_col1, export_col2, export_col3 = st.columns(3)

with export_col1:
    if st.button("📄 导出CSV"):
        st.session_state.export_format = "csv"
with export_col2:
    if st.button("📊 导出Excel"):
        st.session_state.export_format = "excel"
with export_col3:
    if st.button("📋 导出JSON"):
        st.session_state.export_format = "json"

st.header("概览")

# 解析数据（聚合所有历史会话）
stats = parse_session(since=start_str, until=end_str)

# 过滤模型
filtered_stats = {k: v for k, v in stats.items() if k in selected_models}

# 计算总计
grand_total = {
    "input": 0,
    "output": 0,
    "cache": 0,
    "cost": 0.0
}

for model, data in filtered_stats.items():
    grand_total["input"] += data.total_input
    grand_total["output"] += data.total_output
    grand_total["cache"] += data.total_cache
    grand_total["cost"] += data.total_cost

# 显示总计卡片
col1, col2, col3, col4 = st.columns(4)
col1.metric("总费用", f"¥{grand_total['cost']:.4f}")
col2.metric("输入Token", f"{grand_total['input']:,}")
col3.metric("输出Token", f"{grand_total['output']:,}")
col4.metric("缓存命中", f"{grand_total['cache']:,}")

# 趋势图
st.subheader("💰 Token消耗趋势")
if filtered_stats:
    models = list(filtered_stats.keys())
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f"]

    fig = go.Figure()

    for i, model in enumerate(models):
        data = filtered_stats[model]
        if len(data.turns) > 1:
            fig.add_trace(go.Scatter(
                x=[t.timestamp for t in data.turns],
                y=[t.total_tokens for t in data.turns],
                mode='lines+markers',
                name=model,
                line=dict(color=colors[i % len(colors)])
            ))

    fig.update_layout(
        title="Token使用趋势",
        xaxis_title="时间",
        yaxis_title="Token数",
        hovermode="x unified"
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("ℹ️ 暂无数据，请等待会话产生Token消耗")

# 模型分布
st.subheader("📈 模型分布")
if filtered_stats:
    models = list(filtered_stats.keys())
    costs = [filtered_stats[m].total_cost for m in models]
    total_cost = sum(costs)

    fig = go.Figure(data=[go.Pie(
        labels=models,
        values=costs,
        hole=0.3
    )])
    fig.update_layout(
        title=f"费用分布 (总¥{total_cost:.4f})",
        showlegend=True
    )
    st.plotly_chart(fig, use_container_width=True)

# 模型详情表格
st.subheader("📋 模型详情")
if filtered_stats:
    table_data = []
    for model, data in filtered_stats.items():
        pricing = PRICING.get(model, None)
        avg_cost = data.total_cost / max(len(data.turns), 1)
        table_data.append({
            "模型": model,
            "轮次": len(data.turns),
            "总费用(¥)": f"{data.total_cost:.4f}",
            "均轮(¥)": f"{avg_cost:.4f}",
            "输入": f"{data.total_input:,}",
            "输出": f"{data.total_output:,}",
            "缓存": f"{data.total_cache:,}",
            "单价(输入/输出/缓存)": f"{pricing.input_price if pricing else '?'} / {pricing.output_price if pricing else '?'} / {pricing.cache_read_price if pricing else '?'}"
        })

    st.dataframe(
        table_data,
        column_config={
            "模型": st.column_config.TextColumn("模型", width="medium"),
            "轮次": st.column_config.NumberColumn("轮次", width="small"),
            "总费用(¥)": st.column_config.NumberColumn("总费用(¥)", format="%.4f", width="small"),
            "均轮(¥)": st.column_config.NumberColumn("均轮(¥)", format="%.4f", width="small"),
            "输入": st.column_config.NumberColumn("输入", format="%d"),
            "输出": st.column_config.NumberColumn("输出", format="%d"),
            "缓存": st.column_config.NumberColumn("缓存", format="%d"),
            "单价(输入/输出/缓存)": st.column_config.TextColumn("单价(输入/输出/缓存)", width="large")
        },
        use_container_width=True
    )
else:
    st.info("ℹ️ 暂无数据")

# 数据导出处理
if filtered_stats and 'export_format' in st.session_state:
    export_format = st.session_state.export_format
    
    # 准备导出数据
    export_data = []
    for model, data in filtered_stats.items():
        for turn in data.turns:
            export_data.append({
                "时间": turn.timestamp,
                "模型": model,
                "输入Token": turn.input_tokens,
                "输出Token": turn.output_tokens,
                "缓存Token": turn.cache_read_tokens,
                "总Token": turn.total_tokens,
                "费用(元)": turn.cost_cny
            })
    
    if export_data:
        df = pd.DataFrame(export_data)
        date_range = f"{start_str}_to_{end_str}"
        
        if export_format == "csv":
            csv = df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="⬇️ 下载CSV",
                data=csv,
                file_name=f"token_usage_{date_range}.csv",
                mime="text/csv"
            )
        elif export_format == "excel":
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Token消耗', index=False)
                # 添加汇总表
                summary_data = []
                for model, data in filtered_stats.items():
                    summary_data.append({
                        "模型": model,
                        "轮次": len(data.turns),
                        "总费用(元)": data.total_cost,
                        "总输入Token": data.total_input,
                        "总输出Token": data.total_output,
                        "总缓存Token": data.total_cache
                    })
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='汇总', index=False)
            
            st.download_button(
                label="⬇️ 下载Excel",
                data=buffer.getvalue(),
                file_name=f"token_usage_{date_range}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        elif export_format == "json":
            import json
            json_data = json.dumps(export_data, ensure_ascii=False, indent=2)
            st.download_button(
                label="⬇️ 下载JSON",
                data=json_data,
                file_name=f"token_usage_{date_range}.json",
                mime="application/json"
            )
    else:
        st.warning("⚠️ 当前选择范围内无数据可导出")

# 定价参考 - 可编辑
st.subheader("💰 定价参考 (元/百万Token)")
st.caption("📝 直接点击表格修改价格，修改后统计界面会自动重新计算")

# 初始化定价数据到session_state
if "pricing_data" not in st.session_state:
    st.session_state.pricing_data = []
    for model, pricing in PRICING.items():
        st.session_state.pricing_data.append({
            "模型": model,
            "输入": pricing.input_price,
            "输出": pricing.output_price,
            "缓存": pricing.cache_read_price,
            "reasoning": "✓" if pricing.reasoning else ""
        })

# 可编辑的定价表格
edited_pricing = st.data_editor(
    st.session_state.pricing_data,
    column_config={
        "模型": st.column_config.TextColumn("模型", width="medium", disabled=True),
        "输入": st.column_config.NumberColumn("输入", format="%.2f", width="small"),
        "输出": st.column_config.NumberColumn("输出", format="%.2f", width="small"),
        "缓存": st.column_config.NumberColumn("缓存", format="%.2f", width="small"),
        "reasoning": st.column_config.TextColumn("reasoning", width="small", disabled=True)
    },
    use_container_width=True,
    num_rows="fixed",
    key="pricing_editor"
)

# 检测价格变更并同步到config
pricing_changed = False
for row in edited_pricing:
    model = row["模型"]
    if model in PRICING:
        current = PRICING[model]
        if (abs(current.input_price - row["输入"]) > 0.001 or
            abs(current.output_price - row["输出"]) > 0.001 or
            abs(current.cache_read_price - row["缓存"]) > 0.001):
            update_pricing(model, row["输入"], row["输出"], row["缓存"])
            pricing_changed = True

# 重置按钮
col_reset, col_save = st.columns(2)
with col_reset:
    if st.button("🔄 重置为默认价格"):
        reset_pricing_to_default()
        save_pricing()
        st.session_state.pricing_data = []
        for model, pricing in PRICING.items():
            st.session_state.pricing_data.append({
                "模型": model,
                "输入": pricing.input_price,
                "输出": pricing.output_price,
                "缓存": pricing.cache_read_price,
                "reasoning": "✓" if pricing.reasoning else ""
            })
        st.rerun()

with col_save:
    # 导出当前定价配置
    pricing_json = json.dumps(get_pricing_dict(), ensure_ascii=False, indent=2)
    st.download_button(
        label="💾 导出定价配置",
        data=pricing_json,
        file_name="pricing_config.json",
        mime="application/json"
    )

if pricing_changed:
    st.success("✅ 价格已更新，正在重新计算费用...")
    # 更新session_state中的数据
    st.session_state.pricing_data = edited_pricing
    # 强制重新运行以更新统计界面
    st.rerun()
