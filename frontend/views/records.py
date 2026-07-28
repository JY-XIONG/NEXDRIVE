from datetime import date
from decimal import Decimal

import pandas as pd
import streamlit as st

from api_client import ApiClient


def _maintenance_table(items: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "日期": item["maintenance_date"],
                "里程（km）": float(item["mileage"]),
                "保养项目": item["item"],
                "费用（元）": float(item["cost"]),
                "服务商": item.get("service_provider") or "未填写",
                "备注": item.get("remark") or "无",
            }
            for item in items
        ]
    )


def _driving_table(items: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "日期": item["record_date"],
                "里程（km）": float(item["distance"]),
                "平均油耗": item.get("fuel_consumption") or "暂无数据",
                "燃油费（元）": float(item["fuel_cost"]),
                "充电费（元）": float(item["charging_cost"]),
                "停车费（元）": float(item["parking_cost"]),
                "高速费（元）": float(item["toll_cost"]),
                "备注": item.get("remark") or "无",
            }
            for item in items
        ]
    )


def _maintenance_create(client: ApiClient, vehicle_id: int) -> None:
    with st.expander("新增保养记录"):
        with st.form("maintenance_create"):
            maintenance_date = st.date_input("保养日期", key="maintenance_create_date")
            mileage = st.number_input(
                "保养里程（km）", min_value=0.0, key="maintenance_create_mileage"
            )
            item = st.text_input("保养项目", key="maintenance_create_item")
            cost = st.number_input(
                "费用（元）", min_value=0.0, key="maintenance_create_cost"
            )
            provider = st.text_input(
                "服务商（可选）", key="maintenance_create_provider"
            )
            remark = st.text_area("备注（可选）", key="maintenance_create_remark")
            if st.form_submit_button(
                "保存保养记录", type="primary", use_container_width=True
            ):
                if not item.strip():
                    st.error("保养项目不能为空。")
                    return
                client.create_maintenance(
                    {
                        "vehicle_id": vehicle_id,
                        "maintenance_date": maintenance_date.isoformat(),
                        "mileage": mileage,
                        "item": item.strip(),
                        "cost": cost,
                        "service_provider": provider.strip() or None,
                        "remark": remark.strip() or None,
                    }
                )
                st.success("保养记录已新增。")
                st.rerun()


def _maintenance_manage(
    client: ApiClient, vehicle_id: int, items: list[dict]
) -> None:
    if not items:
        with st.container(border=True):
            st.subheader("暂无保养记录")
            st.write("使用上方表单记录首次保养，仪表盘会同步显示最近保养信息。")
        return
    total = sum((Decimal(str(item["cost"])) for item in items), Decimal("0"))
    first, second = st.columns(2)
    first.metric("最近保养日期", items[0]["maintenance_date"])
    second.metric("累计保养费用", f"¥{total:,.2f}")
    st.dataframe(_maintenance_table(items), use_container_width=True, hide_index=True)
    labels = {
        item["id"]: f"{item['maintenance_date']} · {item['item']}" for item in items
    }
    record_id = st.selectbox(
        "选择要编辑或删除的保养记录",
        list(labels),
        format_func=labels.get,
        key="maintenance_selected",
    )
    record = next(item for item in items if item["id"] == record_id)
    with st.expander("编辑所选保养记录"):
        with st.form(f"maintenance_edit_{record_id}"):
            maintenance_date = st.date_input(
                "保养日期",
                value=date.fromisoformat(record["maintenance_date"]),
                key=f"maintenance_edit_date_{record_id}",
            )
            mileage = st.number_input(
                "保养里程（km）",
                min_value=0.0,
                value=float(record["mileage"]),
                key=f"maintenance_edit_mileage_{record_id}",
            )
            item = st.text_input(
                "保养项目",
                value=record["item"],
                key=f"maintenance_edit_item_{record_id}",
            )
            cost = st.number_input(
                "费用（元）",
                min_value=0.0,
                value=float(record["cost"]),
                key=f"maintenance_edit_cost_{record_id}",
            )
            provider = st.text_input(
                "服务商（可选）",
                value=record.get("service_provider") or "",
                key=f"maintenance_edit_provider_{record_id}",
            )
            remark = st.text_area(
                "备注（可选）",
                value=record.get("remark") or "",
                key=f"maintenance_edit_remark_{record_id}",
            )
            if st.form_submit_button("保存修改", use_container_width=True):
                client.update_maintenance(
                    record_id,
                    {
                        "vehicle_id": vehicle_id,
                        "maintenance_date": maintenance_date.isoformat(),
                        "mileage": mileage,
                        "item": item.strip(),
                        "cost": cost,
                        "service_provider": provider.strip() or None,
                        "remark": remark.strip() or None,
                    },
                )
                st.success("保养记录已更新。")
                st.rerun()
    with st.expander("删除所选保养记录"):
        confirmed = st.checkbox(
            "我确认删除这条保养记录", key=f"maintenance_delete_confirm_{record_id}"
        )
        if st.button(
            "永久删除保养记录",
            disabled=not confirmed,
            key=f"maintenance_delete_{record_id}",
            use_container_width=True,
        ):
            client.delete_maintenance(record_id)
            st.success("保养记录已删除。")
            st.rerun()


def _driving_create(client: ApiClient, vehicle_id: int) -> None:
    with st.expander("新增行驶与费用记录"):
        with st.form("driving_create"):
            record_date = st.date_input("日期", key="driving_create_date")
            distance = st.number_input(
                "行驶里程（km）", min_value=0.0, key="driving_create_distance"
            )
            has_consumption = st.checkbox(
                "填写平均油耗", key="driving_create_has_consumption"
            )
            consumption = (
                st.number_input(
                    "平均油耗（L/100km）",
                    min_value=0.0,
                    key="driving_create_consumption",
                )
                if has_consumption
                else None
            )
            fuel_cost = st.number_input(
                "燃油费（元）", min_value=0.0, key="driving_create_fuel"
            )
            charging_cost = st.number_input(
                "充电费（元）", min_value=0.0, key="driving_create_charge"
            )
            parking_cost = st.number_input(
                "停车费（元）", min_value=0.0, key="driving_create_parking"
            )
            toll_cost = st.number_input(
                "高速费（元）", min_value=0.0, key="driving_create_toll"
            )
            remark = st.text_area("备注（可选）", key="driving_create_remark")
            if st.form_submit_button(
                "保存行驶记录", type="primary", use_container_width=True
            ):
                client.create_driving_record(
                    {
                        "vehicle_id": vehicle_id,
                        "record_date": record_date.isoformat(),
                        "distance": distance,
                        "fuel_consumption": consumption,
                        "fuel_cost": fuel_cost,
                        "charging_cost": charging_cost,
                        "parking_cost": parking_cost,
                        "toll_cost": toll_cost,
                        "remark": remark.strip() or None,
                    }
                )
                st.success("行驶记录已新增。")
                st.rerun()


def _driving_manage(client: ApiClient, vehicle_id: int, items: list[dict]) -> None:
    month_filter = st.date_input(
        "筛选月份", value=date.today().replace(day=1), key="driving_month_filter"
    )
    month_text = month_filter.strftime("%Y-%m")
    filtered = [item for item in items if item["record_date"].startswith(month_text)]
    if not filtered:
        with st.container(border=True):
            st.subheader("该月份暂无行驶记录")
            st.write("新增记录后，可在这里查看、编辑并汇总各类费用。")
        return
    st.dataframe(_driving_table(filtered), use_container_width=True, hide_index=True)
    labels = {
        item["id"]: f"{item['record_date']} · {item['distance']} km"
        for item in filtered
    }
    record_id = st.selectbox(
        "选择要编辑或删除的行驶记录",
        list(labels),
        format_func=labels.get,
        key="driving_selected",
    )
    record = next(item for item in filtered if item["id"] == record_id)
    with st.expander("编辑所选行驶记录"):
        with st.form(f"driving_edit_{record_id}"):
            record_date = st.date_input(
                "日期",
                value=date.fromisoformat(record["record_date"]),
                key=f"driving_edit_date_{record_id}",
            )
            distance = st.number_input(
                "行驶里程（km）",
                min_value=0.0,
                value=float(record["distance"]),
                key=f"driving_edit_distance_{record_id}",
            )
            consumption = st.number_input(
                "平均油耗（L/100km，0 表示未填写）",
                min_value=0.0,
                value=float(record.get("fuel_consumption") or 0),
                key=f"driving_edit_consumption_{record_id}",
            )
            costs: dict[str, float] = {}
            for field, label in [
                ("fuel_cost", "燃油费（元）"),
                ("charging_cost", "充电费（元）"),
                ("parking_cost", "停车费（元）"),
                ("toll_cost", "高速费（元）"),
            ]:
                costs[field] = st.number_input(
                    label,
                    min_value=0.0,
                    value=float(record[field]),
                    key=f"driving_edit_{field}_{record_id}",
                )
            remark = st.text_area(
                "备注（可选）",
                value=record.get("remark") or "",
                key=f"driving_edit_remark_{record_id}",
            )
            if st.form_submit_button("保存修改", use_container_width=True):
                client.update_driving_record(
                    record_id,
                    {
                        "vehicle_id": vehicle_id,
                        "record_date": record_date.isoformat(),
                        "distance": distance,
                        "fuel_consumption": consumption or None,
                        **costs,
                        "remark": remark.strip() or None,
                    },
                )
                st.success("行驶记录已更新。")
                st.rerun()
    with st.expander("删除所选行驶记录"):
        confirmed = st.checkbox(
            "我确认删除这条行驶记录", key=f"driving_delete_confirm_{record_id}"
        )
        if st.button(
            "永久删除行驶记录",
            disabled=not confirmed,
            key=f"driving_delete_{record_id}",
            use_container_width=True,
        ):
            client.delete_driving_record(record_id)
            st.success("行驶记录已删除。")
            st.rerun()


def _summary(client: ApiClient, vehicle_id: int) -> None:
    month_date = st.date_input(
        "汇总月份", date.today().replace(day=1), key="summary_month"
    )
    summary = client.monthly_summary(month_date.strftime("%Y-%m"), vehicle_id)
    metrics = [
        ("总里程", f"{Decimal(str(summary['total_distance'])):,.2f} km"),
        ("记录数", str(summary["trip_count"])),
        ("总费用", f"¥{Decimal(str(summary['total_cost'])):,.2f}"),
        (
            "每公里费用",
            f"¥{Decimal(str(summary['cost_per_kilometer'])):,.2f}"
            if summary.get("cost_per_kilometer") is not None
            else "暂无数据",
        ),
    ]
    for column, (label, value) in zip(st.columns(4), metrics, strict=True):
        column.metric(label, value)
    if summary["trip_count"] == 0:
        st.info("该月份没有行驶数据，费用和每公里成本不会被推算。")
        return
    costs = pd.DataFrame(
        {
            "费用类型": ["燃油", "充电", "停车", "高速"],
            "金额（元）": [
                float(summary["fuel_cost"]),
                float(summary["charging_cost"]),
                float(summary["parking_cost"]),
                float(summary["toll_cost"]),
            ],
        }
    )
    st.bar_chart(costs, x="费用类型", y="金额（元）")


def render(client: ApiClient) -> None:
    st.header("记录管理")
    vehicles = client.vehicles()
    if not vehicles:
        with st.container(border=True):
            st.subheader("请先添加车辆")
            st.write("车辆档案创建后，才能录入保养和行驶记录。")
        return
    labels = {item["id"]: f"{item['brand']} {item['model']}" for item in vehicles}
    ids = list(labels)
    current = st.session_state.get("current_vehicle") or {}
    current_id = current.get("id") or st.session_state.get("vehicle_id")
    vehicle_id = st.selectbox(
        "当前车辆",
        ids,
        format_func=labels.get,
        index=ids.index(current_id) if current_id in ids else 0,
    )
    st.session_state.current_vehicle = next(
        item for item in vehicles if item["id"] == vehicle_id
    )
    st.session_state.vehicle_id = vehicle_id
    maintenance_tab, driving_tab, summary_tab = st.tabs(
        ["保养记录", "行驶与费用记录", "月度汇总"]
    )
    with maintenance_tab:
        _maintenance_create(client, vehicle_id)
        _maintenance_manage(client, vehicle_id, client.maintenance(vehicle_id))
    with driving_tab:
        _driving_create(client, vehicle_id)
        _driving_manage(client, vehicle_id, client.driving_records(vehicle_id))
    with summary_tab:
        _summary(client, vehicle_id)
