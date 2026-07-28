from collections.abc import Callable

import streamlit as st

from api_client import ApiClient, ApiError
from views import assistant, dashboard, records, reports, vehicles

st.set_page_config(page_title="驭程 NEXDRIVE", page_icon="🚘", layout="wide")


def _render_brand() -> None:
    st.title("🚘 驭程 NEXDRIVE")
    st.caption("基于 RAG 与 ReAct Agent 的智能用车与车辆养护平台")


def _initialize_session_state() -> None:
    """Normalize current state names while retaining compatibility with existing sessions."""
    state = st.session_state
    if "access_token" not in state and state.get("token"):
        state.access_token = state.token
    if "current_user" not in state and state.get("user"):
        state.current_user = state.user
    if "current_vehicle" not in state:
        state.current_vehicle = None
    if state.current_vehicle is None and state.get("vehicle_id") is not None:
        state.current_vehicle = {"id": state.vehicle_id}
    state.setdefault("messages", [])


def _set_authenticated_session(result: dict) -> None:
    st.session_state.access_token = result["access_token"]
    st.session_state.current_user = result["user"]
    # Retain aliases used by sessions created before the navigation refactor.
    st.session_state.token = result["access_token"]
    st.session_state.user = result["user"]
    st.session_state.setdefault("current_vehicle", None)
    st.session_state.setdefault("messages", [])


def _clear_session() -> None:
    st.session_state.clear()


def _render_system_status(client: ApiClient) -> None:
    with st.expander("系统状态", icon=":material/monitor_heart:"):
        try:
            status = client.system_status()
        except ApiError as exc:
            st.warning(f"状态暂时无法读取：{exc}")
            return
        rag = status.get("rag") or {}
        rows = [
            ("FastAPI", status.get("fastapi_connected")),
            ("数据库", status.get("database_connected")),
            ("数据库表", status.get("database_tables_initialized")),
            ("DashScope", status.get("dashscope_configured")),
            ("高德位置", status.get("amap_configured")),
            ("和风天气", status.get("qweather_configured")),
            ("RAG 知识库", rag.get("initialized")),
        ]
        for label, ready in rows:
            st.caption(f"{'✅' if ready else '⚪'} {label}：{'已配置' if ready else '未配置'}")
        st.caption(f"聊天模型：{status.get('chat_model') or '未配置'}")
        st.caption(f"向量模型：{status.get('embedding_model') or '未配置'}")


def auth_view() -> None:
    _render_brand()
    login_tab, register_tab = st.tabs(["登录", "注册"])
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("用户名或邮箱")
            password = st.text_input("密码", type="password")
            if st.form_submit_button("登录", use_container_width=True):
                try:
                    result = ApiClient().login(username, password)
                    _set_authenticated_session(result)
                    st.rerun()
                except ApiError as exc:
                    st.error(str(exc))
    with register_tab:
        with st.form("register_form"):
            username = st.text_input("用户名", key="register_username")
            email = st.text_input("邮箱")
            password = st.text_input("密码（至少 8 位）", type="password", key="register_password")
            if st.form_submit_button("注册", use_container_width=True):
                try:
                    ApiClient().register(username, email, password)
                    st.success("注册成功，请切换到登录。")
                except ApiError as exc:
                    st.error(str(exc))


def _render_business_page(render_page: Callable[[], None]) -> None:
    _render_brand()
    try:
        render_page()
    except ApiError as exc:
        if exc.status_code == 401:
            _clear_session()
            st.warning("登录已失效，请重新登录。")
            st.rerun()
        st.error(str(exc))


def main() -> None:
    _initialize_session_state()
    if not st.session_state.get("access_token"):
        login_page = st.Page(
            auth_view,
            title="登录",
            icon=":material/login:",
            default=True,
        )
        st.navigation([login_page], position="hidden").run()
        return

    client = ApiClient(st.session_state.access_token)
    try:
        current_user = client.me()
        st.session_state.current_user = current_user
        st.session_state.user = current_user
    except ApiError as exc:
        if exc.status_code == 401:
            _clear_session()
            st.warning("登录已失效，请重新登录。")
            st.rerun()
        st.error(str(exc))
        return

    def render_vehicles() -> None:
        _render_business_page(lambda: vehicles.render(client))

    vehicle_page = st.Page(
        render_vehicles,
        title="车辆管理",
        icon=":material/directions_car:",
    )

    def render_dashboard() -> None:
        _render_business_page(
            lambda: dashboard.render(
                client,
                open_vehicle_page=lambda: st.switch_page(vehicle_page),
            )
        )

    def render_records() -> None:
        _render_business_page(lambda: records.render(client))

    def render_assistant() -> None:
        _render_business_page(lambda: assistant.render(client))

    def render_reports() -> None:
        _render_business_page(lambda: reports.render(client))

    pages = [
        st.Page(
            render_dashboard,
            title="用车仪表盘",
            icon=":material/space_dashboard:",
            default=True,
        ),
        vehicle_page,
        st.Page(
            render_records,
            title="记录管理",
            icon=":material/receipt_long:",
        ),
        st.Page(
            render_assistant,
            title="智能助手",
            icon=":material/smart_toy:",
        ),
        st.Page(
            render_reports,
            title="月度报告",
            icon=":material/assessment:",
        ),
    ]

    with st.sidebar:
        username = st.session_state.current_user.get("username", "")
        st.markdown(f"**当前用户：{username}**")
        current_vehicle = st.session_state.get("current_vehicle") or {}
        if current_vehicle.get("brand"):
            st.caption(
                f"当前车辆：{current_vehicle['brand']} "
                f"{current_vehicle.get('model', '')}"
            )
        _render_system_status(client)
        if st.button(
            "退出登录",
            icon=":material/logout:",
            use_container_width=True,
        ):
            _clear_session()
            st.rerun()

    st.navigation({"业务导航": pages}, expanded=True).run()


main()
