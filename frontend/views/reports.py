from datetime import date, datetime
from decimal import Decimal

import streamlit as st

from api_client import ApiClient


def _money(value: object) -> str:
    return f"¥{Decimal(str(value or 0)):,.2f}"


def _markdown(
    report: dict, month: str, vehicle_name: str, generated_at: str
) -> str:
    summary = report["summary"]
    maintenance = report["maintenance_records"]
    average = summary.get("average_fuel_consumption")
    maintenance_lines = (
        "\n".join(
            f"- {item['maintenance_date']}：{item['item']}，"
            f"{item['mileage']} km，费用 {_money(item['cost'])}"
            for item in maintenance
        )
        if maintenance
        else "本月无保养记录。"
    )
    ai_text = report.get("ai_analysis")
    risk_text = (
        ai_text
        if ai_text
        else f"未生成 AI 分析：{report.get('ai_status', '未请求 AI 分析')}。"
    )
    no_data = summary["trip_count"] == 0 and not maintenance
    return "\n".join(
        [
            "# 驭程 NEXDRIVE 月度用车与车辆状态分析报告",
            "",
            f"- 车辆：{vehicle_name}",
            f"- 数据范围：{month}-01 至该月最后一日",
            f"- 生成时间：{generated_at}",
            "",
            "## 1. 月度用车概况",
            (
                "本月没有行驶或保养数据，以下统计均按真实空数据展示。"
                if no_data
                else f"共记录 {summary['trip_count']} 次行驶，"
                f"累计 {summary['total_distance']} km。"
            ),
            "",
            "## 2. 能耗情况",
            (
                f"有记录行程的平均油耗为 {average} L/100km。"
                if average is not None
                else "暂无可用于计算平均油耗的数据。"
            ),
            "",
            "## 3. 费用分析",
            f"- 燃油费：{_money(summary['fuel_cost'])}",
            f"- 充电费：{_money(summary['charging_cost'])}",
            f"- 停车费：{_money(summary['parking_cost'])}",
            f"- 高速费：{_money(summary['toll_cost'])}",
            f"- 总费用：{_money(summary['total_cost'])}",
            (
                f"- 每公里费用：{_money(summary['cost_per_kilometer'])}"
                if summary.get("cost_per_kilometer") is not None
                else "- 每公里费用：暂无数据（总里程为 0）"
            ),
            "",
            "## 4. 保养记录与状态",
            maintenance_lines,
            "",
            "## 5. 异常与风险提示",
            risk_text,
            "",
            "## 6. 下月建议",
            (
                "继续如实记录里程、能耗、费用和保养；发现制动、转向、轮胎、"
                "泄漏、冒烟或强烈异味等异常时，应安全停车并联系专业人员。"
            ),
        ]
    )


def render(client: ApiClient) -> None:
    st.header("月度报告")
    vehicles = client.vehicles()
    if not vehicles:
        with st.container(border=True):
            st.subheader("尚未添加车辆")
            st.write("请先建立车辆档案，再生成结构化月度报告。")
        return
    labels = {item["id"]: f"{item['brand']} {item['model']}" for item in vehicles}
    ids = list(labels)
    current = st.session_state.get("current_vehicle") or {}
    current_id = current.get("id") or st.session_state.get("vehicle_id")
    vehicle_id = st.selectbox(
        "车辆",
        ids,
        format_func=labels.get,
        index=ids.index(current_id) if current_id in ids else 0,
        key="report_vehicle",
    )
    selected = next(item for item in vehicles if item["id"] == vehicle_id)
    st.session_state.current_vehicle = selected
    st.session_state.vehicle_id = vehicle_id
    month_date = st.date_input(
        "月份", date.today().replace(day=1), key="report_month"
    )
    generate_ai = st.checkbox("同时生成 AI 分析（需要 DashScope 配置）")
    if st.button("生成报告", type="primary", use_container_width=True):
        month = month_date.strftime("%Y-%m")
        with st.spinner("正在读取真实记录并生成报告……"):
            report = client.monthly_report(month, vehicle_id, generate_ai)
        generated_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
        content = _markdown(report, month, labels[vehicle_id], generated_at)
        st.session_state.report_result = {
            "content": content,
            "generated_at": generated_at,
            "month": month,
            "vehicle_id": vehicle_id,
            "ai_status": report.get("ai_status"),
        }
    result = st.session_state.get("report_result")
    if not result:
        st.caption("选择车辆和月份后生成报告；即使未配置 AI Key，基础统计仍可查看。")
        return
    st.caption(
        f"生成时间：{result['generated_at']}｜"
        f"数据范围：{result['month']}｜"
        f"AI 状态：{result.get('ai_status') or '未请求'}"
    )
    st.markdown(result["content"])
    st.download_button(
        "下载 Markdown 报告",
        data=result["content"],
        file_name=f"NEXDRIVE_{result['month']}_月度报告.md",
        mime="text/markdown",
        use_container_width=True,
    )
