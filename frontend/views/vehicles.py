from datetime import date

import pandas as pd
import streamlit as st

from api_client import ApiClient, ApiError

ENERGY_TYPES = ["汽油", "柴油", "混合动力", "纯电动", "其他"]


def _vehicle_table(items: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "品牌": item["brand"],
                "车型": item["model"],
                "年款": item["model_year"],
                "能源类型": item["fuel_type"],
                "当前里程（km）": float(item["current_mileage"]),
                "车牌号": item.get("license_plate") or "未填写",
                "VIN": item.get("vin") or "未填写",
                "购车日期": item.get("purchase_date") or "未填写",
            }
            for item in items
        ]
    )


def _create_form(client: ApiClient, expanded: bool) -> None:
    with st.expander("新增车辆", expanded=expanded):
        with st.form("vehicle_create"):
            brand = st.text_input("品牌")
            model = st.text_input("车型")
            model_year = st.number_input(
                "年款", 1886, date.today().year + 1, date.today().year
            )
            fuel_type = st.selectbox("能源类型", ENERGY_TYPES)
            current_mileage = st.number_input("当前里程（km）", min_value=0.0)
            license_plate = st.text_input("车牌号（可选）")
            vin = st.text_input("VIN（可选）")
            has_purchase_date = st.checkbox("填写购车日期")
            purchase_date = (
                st.date_input("购车日期", value=date.today())
                if has_purchase_date
                else None
            )
            submitted = st.form_submit_button(
                "保存车辆", type="primary", use_container_width=True
            )
            if submitted:
                if not brand.strip() or not model.strip():
                    st.error("品牌和车型不能为空。")
                    return
                client.create_vehicle(
                    {
                        "brand": brand.strip(),
                        "model": model.strip(),
                        "model_year": model_year,
                        "license_plate": license_plate.strip() or None,
                        "fuel_type": fuel_type,
                        "current_mileage": current_mileage,
                        "purchase_date": purchase_date.isoformat()
                        if purchase_date
                        else None,
                        "vin": vin.strip() or None,
                    }
                )
                st.success("车辆已新增。")
                st.rerun()


def _edit_form(client: ApiClient, vehicle: dict) -> None:
    with st.expander("编辑当前车辆"):
        with st.form(f"vehicle_update_{vehicle['id']}"):
            brand = st.text_input("品牌", value=vehicle["brand"])
            model = st.text_input("车型", value=vehicle["model"])
            model_year = st.number_input(
                "年款",
                1886,
                date.today().year + 1,
                int(vehicle["model_year"]),
            )
            energy_index = (
                ENERGY_TYPES.index(vehicle["fuel_type"])
                if vehicle["fuel_type"] in ENERGY_TYPES
                else len(ENERGY_TYPES) - 1
            )
            fuel_type = st.selectbox(
                "能源类型", ENERGY_TYPES, index=energy_index, key="edit_energy"
            )
            current_mileage = st.number_input(
                "当前里程（km）",
                min_value=0.0,
                value=float(vehicle["current_mileage"]),
            )
            license_plate = st.text_input(
                "车牌号（可选）", value=vehicle.get("license_plate") or ""
            )
            vin = st.text_input("VIN（可选）", value=vehicle.get("vin") or "")
            existing_date = vehicle.get("purchase_date")
            has_purchase_date = st.checkbox(
                "填写购车日期", value=bool(existing_date), key="edit_has_purchase"
            )
            purchase_date = (
                st.date_input(
                    "购车日期",
                    value=date.fromisoformat(existing_date)
                    if existing_date
                    else date.today(),
                    key="edit_purchase",
                )
                if has_purchase_date
                else None
            )
            if st.form_submit_button("保存修改", use_container_width=True):
                if not brand.strip() or not model.strip():
                    st.error("品牌和车型不能为空。")
                    return
                updated = client.update_vehicle(
                    vehicle["id"],
                    {
                        "brand": brand.strip(),
                        "model": model.strip(),
                        "model_year": model_year,
                        "license_plate": license_plate.strip() or None,
                        "fuel_type": fuel_type,
                        "current_mileage": current_mileage,
                        "purchase_date": purchase_date.isoformat()
                        if purchase_date
                        else None,
                        "vin": vin.strip() or None,
                    },
                )
                st.session_state.current_vehicle = updated
                st.success("车辆信息已更新。")
                st.rerun()


def _delete_panel(client: ApiClient, vehicle: dict, vehicles: list[dict]) -> None:
    with st.expander("删除当前车辆"):
        st.warning("删除车辆会同时删除该车辆的保养和行驶记录，此操作不可撤销。")
        confirmed = st.checkbox(
            f"我确认删除“{vehicle['brand']} {vehicle['model']}”",
            key=f"confirm_vehicle_{vehicle['id']}",
        )
        if st.button(
            "永久删除车辆",
            type="secondary",
            disabled=not confirmed,
            use_container_width=True,
        ):
            try:
                client.delete_vehicle(vehicle["id"])
            except ApiError:
                raise
            remaining = [item for item in vehicles if item["id"] != vehicle["id"]]
            next_vehicle = remaining[0] if remaining else None
            st.session_state.current_vehicle = next_vehicle
            st.session_state.vehicle_id = next_vehicle["id"] if next_vehicle else None
            st.success("车辆及其关联记录已删除。")
            st.rerun()


def render(client: ApiClient) -> None:
    st.header("车辆管理")
    vehicles = client.vehicles()
    _create_form(client, expanded=not vehicles)
    if not vehicles:
        st.session_state.current_vehicle = None
        st.session_state.vehicle_id = None
        with st.container(border=True):
            st.subheader("尚未添加车辆")
            st.write("请使用上方“新增车辆”表单创建第一份车辆档案。")
        return

    labels = {item["id"]: f"{item['brand']} {item['model']}" for item in vehicles}
    ids = list(labels)
    current = st.session_state.get("current_vehicle") or {}
    current_id = current.get("id") or st.session_state.get("vehicle_id")
    selected_id = st.selectbox(
        "当前车辆",
        ids,
        format_func=labels.get,
        index=ids.index(current_id) if current_id in ids else 0,
    )
    selected = next(item for item in vehicles if item["id"] == selected_id)
    st.session_state.current_vehicle = selected
    st.session_state.vehicle_id = selected_id
    st.caption("切换当前车辆后，仪表盘、记录和报告页面会沿用该选择。")
    st.dataframe(_vehicle_table(vehicles), use_container_width=True, hide_index=True)
    _edit_form(client, selected)
    _delete_panel(client, selected, vehicles)
