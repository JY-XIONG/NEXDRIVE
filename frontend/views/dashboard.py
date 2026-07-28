from collections.abc import Callable
from datetime import datetime
from decimal import Decimal, InvalidOperation

import pandas as pd
import streamlit as st

from api_client import ApiClient, ApiError


def _number(value: object) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _money(value: object) -> str:
    return f"¥{_number(value):,.2f}"


def _kilometers(value: object) -> str:
    return f"{_number(value):,.2f} km"


def _set_current_vehicle(vehicle: dict) -> None:
    st.session_state.current_vehicle = vehicle
    st.session_state.vehicle_id = vehicle["id"]


def _safe_summary(client: ApiClient, month: str, vehicle_id: int) -> dict | None:
    try:
        return client.monthly_summary(month, vehicle_id)
    except ApiError as exc:
        st.warning(f"月度统计暂时无法读取：{exc}")
        return None


def _render_metrics(vehicle: dict, summary: dict | None, maintenance: list[dict]) -> None:
    data = summary or {}
    latest = maintenance[0] if maintenance else None
    last_mileage = _number(latest["mileage"]) if latest else None
    distance_since = (
        max(_number(vehicle["current_mileage"]) - last_mileage, Decimal("0"))
        if last_mileage is not None
        else None
    )
    average = data.get("average_fuel_consumption")
    rows = [
        [
            ("当前车辆", f"{vehicle['brand']} {vehicle['model']}"),
            ("当前里程", _kilometers(vehicle["current_mileage"])),
            ("本月行驶里程", _kilometers(data.get("total_distance"))),
            ("本月总费用", _money(data.get("total_cost"))),
        ],
        [
            ("本月记录数", str(data.get("trip_count", 0))),
            (
                "平均油耗",
                f"{_number(average):.2f} L/100km" if average is not None else "暂无数据",
            ),
            (
                "最近一次保养",
                latest["maintenance_date"] if latest else "暂无保养记录",
            ),
            (
                "距上次保养",
                _kilometers(distance_since) if distance_since is not None else "暂无数据",
            ),
        ],
        [
            ("本月燃油费", _money(data.get("fuel_cost"))),
            ("本月充电费", _money(data.get("charging_cost"))),
            ("本月停车费", _money(data.get("parking_cost"))),
            ("本月高速费", _money(data.get("toll_cost"))),
        ],
    ]
    for row in rows:
        for column, (label, value) in zip(st.columns(4), row, strict=True):
            column.metric(label, value)


def _render_charts(client: ApiClient, vehicle_id: int, summary: dict | None) -> None:
    st.subheader("近六个月趋势")
    try:
        trends = client.monthly_trends(vehicle_id, 6)
    except ApiError as exc:
        st.warning(f"趋势数据暂时无法读取：{exc}")
        return
    trend_frame = pd.DataFrame(
        [
            {
                "月份": item["month"],
                "行驶里程（km）": float(_number(item["total_distance"])),
                "总费用（元）": float(_number(item["total_cost"])),
            }
            for item in trends
        ]
    )
    left, right = st.columns(2)
    left.caption("行驶里程趋势")
    left.line_chart(trend_frame, x="月份", y="行驶里程（km）")
    right.caption("用车费用趋势")
    right.line_chart(trend_frame, x="月份", y="总费用（元）")

    st.subheader("本月费用构成")
    if not summary or _number(summary.get("total_cost")) == 0:
        st.caption("本月尚无费用数据。")
        return
    cost_frame = pd.DataFrame(
        {
            "费用类型": ["燃油", "充电", "停车", "高速"],
            "金额（元）": [
                float(_number(summary.get("fuel_cost"))),
                float(_number(summary.get("charging_cost"))),
                float(_number(summary.get("parking_cost"))),
                float(_number(summary.get("toll_cost"))),
            ],
        }
    )
    st.bar_chart(cost_frame, x="费用类型", y="金额（元）")


def _render_weather(client: ApiClient) -> None:
    st.subheader("位置与实时天气")
    location = st.session_state.get("location")
    if not location:
        first, second = st.columns(2)
        first.metric("当前定位状态", "尚未授权")
        second.metric("当前天气状态", "等待定位")
        st.caption("请到“智能助手”点击“获取当前位置”；远程部署时浏览器定位需要 HTTPS。")
        return
    first, second = st.columns(2)
    accuracy = location.get("accuracy")
    first.metric("当前定位状态", "已授权")
    second.metric("定位精度", f"约 {accuracy:.0f} 米" if accuracy is not None else "未知")
    if st.button("刷新天气", icon=":material/refresh:"):
        st.rerun()
    try:
        address = client.location(location["latitude"], location["longitude"])
    except ApiError as exc:
        st.warning(f"位置名称暂时无法读取：{exc}")
        address = {}
    try:
        weather = client.current_weather(location["latitude"], location["longitude"])
    except ApiError as exc:
        st.warning(f"实时天气暂时无法读取：{exc}")
        return
    place = address.get("district") or address.get("city") or address.get("province") or "当前位置"
    st.markdown(f"**{place}**")
    values = [
        ("天气状况", weather.get("weather") or "暂无数据"),
        ("当前温度", f"{weather.get('temperature') or '--'}℃"),
        ("体感温度", f"{weather.get('feels_like') or '--'}℃"),
        ("湿度", f"{weather.get('humidity') or '--'}%"),
        ("风向风力", f"{weather.get('wind_direction') or '--'} {weather.get('wind_scale') or '--'}级"),
        ("能见度", f"{weather.get('visibility') or '--'} km"),
        ("降水量", f"{weather.get('precipitation') or '--'} mm"),
        ("更新时间", weather.get("update_time") or weather.get("observation_time") or "暂无数据"),
    ]
    for column, (label, value) in zip(st.columns(4), values[:4], strict=True):
        column.metric(label, value)
    for column, (label, value) in zip(st.columns(4), values[4:], strict=True):
        column.metric(label, value)


def render(client: ApiClient, open_vehicle_page: Callable[[], None]) -> None:
    st.header("用车仪表盘")
    user = st.session_state.get("current_user") or st.session_state.get("user", {})
    st.caption(f"你好，{user.get('username', '')}。这里展示当前车辆的真实数据。")
    vehicles = client.vehicles()
    if not vehicles:
        st.session_state.current_vehicle = None
        st.session_state.vehicle_id = None
        with st.container(border=True):
            st.subheader("尚未添加车辆")
            st.write("添加第一辆车后，即可记录保养、行驶费用并生成月度报告。")
            if st.button(
                "立即添加车辆",
                type="primary",
                icon=":material/add_circle:",
                use_container_width=True,
            ):
                open_vehicle_page()
        return

    labels = {item["id"]: f"{item['brand']} {item['model']}" for item in vehicles}
    current = st.session_state.get("current_vehicle") or {}
    selected_id = current.get("id") or st.session_state.get("vehicle_id")
    ids = list(labels)
    selected_id = st.selectbox(
        "当前车辆",
        ids,
        index=ids.index(selected_id) if selected_id in ids else 0,
        format_func=labels.get,
    )
    vehicle = next(item for item in vehicles if item["id"] == selected_id)
    _set_current_vehicle(vehicle)
    month = datetime.now().strftime("%Y-%m")
    summary = _safe_summary(client, month, selected_id)
    try:
        maintenance = client.maintenance(selected_id)
    except ApiError as exc:
        st.warning(f"保养数据暂时无法读取：{exc}")
        maintenance = []

    _render_metrics(vehicle, summary, maintenance)
    _render_charts(client, selected_id, summary)
    _render_weather(client)
