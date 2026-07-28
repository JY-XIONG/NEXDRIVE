import streamlit as st

from api_client import ApiClient, ApiError

TOOL_STATUS = {
    "rag_summarize": "正在检索车辆知识库",
    "get_user_location": "正在读取当前位置",
    "get_weather": "正在获取实时天气",
    "get_current_user": "正在读取当前用户",
    "get_vehicle_profile": "正在读取车辆档案",
    "get_maintenance_records": "正在查询保养记录",
    "get_monthly_driving_summary": "正在统计月度用车数据",
    "fill_context_for_report": "正在生成分析报告",
}

GEOLOCATION_SCRIPT = """
new Promise((resolve) => {
    if (!window.isSecureContext) {
        resolve({
            ok: false,
            error: {
                code: 4,
                message: "浏览器定位要求 HTTPS 或 localhost 安全上下文"
            }
        });
        return;
    }
    if (!navigator.geolocation) {
        resolve({
            ok: false,
            error: {code: 0, message: "当前浏览器不支持定位"}
        });
        return;
    }
    navigator.geolocation.getCurrentPosition(
        (position) => resolve({
            ok: true,
            coords: {
                latitude: position.coords.latitude,
                longitude: position.coords.longitude,
                accuracy: position.coords.accuracy
            },
            timestamp: position.timestamp
        }),
        (error) => resolve({
            ok: false,
            error: {code: error.code, message: error.message}
        }),
        {
            enableHighAccuracy: true,
            timeout: 15000,
            maximumAge: 60000
        }
    );
})
"""

LOCATION_ERRORS = {
    0: "当前浏览器不支持定位",
    1: "定位权限已被拒绝，请在浏览器地址栏的网站权限中允许“位置”",
    2: "系统暂时无法确定当前位置，请确认 Windows 定位服务已开启",
    3: "定位请求超时，请稍后重试",
    4: "浏览器定位要求 HTTPS；本机可使用 localhost 访问",
}


def _capture_location() -> None:
    try:
        from streamlit_js_eval import streamlit_js_eval

        request_id = st.session_state.get("location_request_id", 0)
        result = streamlit_js_eval(
            js_expressions=GEOLOCATION_SCRIPT,
            key=f"browser_geolocation_{request_id}",
        )
        if result is None:
            return

        st.session_state.location_requested = False
        if result.get("ok") and "coords" in result:
            coords = result["coords"]
            st.session_state.location = {
                "latitude": coords["latitude"],
                "longitude": coords["longitude"],
                "accuracy": coords.get("accuracy"),
            }
            st.session_state.location_status = "已授权"
            st.session_state.location_error = None
        else:
            error = result.get("error") or {}
            message = LOCATION_ERRORS.get(
                error.get("code"),
                error.get("message") or "未获得当前位置",
            )
            st.session_state.location = None
            st.session_state.location_status = "定位失败"
            st.session_state.location_error = message
        st.rerun()
    except Exception:
        st.session_state.location_requested = False
        st.session_state.location_status = "组件不可用"
        st.session_state.location_error = "浏览器定位组件暂时不可用，请手动输入城市。"


def render(client: ApiClient) -> None:
    st.header("智能用车助手")
    st.caption("AI 建议仅作辅助参考，不能替代用户手册、专业维修诊断或紧急救援。")
    controls = st.columns([1, 2])
    if controls[0].button("获取当前位置", icon=":material/my_location:"):
        st.session_state.location_requested = True
        st.session_state.location_request_id = (
            st.session_state.get("location_request_id", 0) + 1
        )
        st.session_state.location_status = "正在请求定位"
        st.session_state.location_error = None
    manual_city = controls[1].text_input(
        "手动输入城市（定位拒绝时使用）",
        value=st.session_state.get("manual_city", ""),
    )
    st.session_state.manual_city = manual_city
    if st.session_state.get("location_requested"):
        _capture_location()
    location = st.session_state.get("location") or {}
    if location:
        accuracy = location.get("accuracy")
        st.success(
            "定位状态：已授权"
            + (f"，精度约 {accuracy:.0f} 米" if accuracy is not None else "")
        )
    else:
        status = st.session_state.get("location_status", "尚未授权")
        st.info(
            f"定位状态：{status}。远程部署需使用 HTTPS；"
            "拒绝授权后仍可用手动城市查询真实天气。"
        )
        if st.session_state.get("location_requested"):
            st.caption("请在浏览器弹出的权限提示中选择“允许”，正在等待定位结果……")
        elif error := st.session_state.get("location_error"):
            st.warning(error)
    if st.button("清空会话", icon=":material/delete_sweep:"):
        st.session_state.messages = []
        st.rerun()
    messages = st.session_state.setdefault("messages", [])
    for item in messages:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    prompt = st.chat_input("询问故障灯、天气、车辆记录或生成月报")
    if not prompt:
        return
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    current_vehicle = st.session_state.get("current_vehicle") or {}
    data = {
        "message": prompt,
        "vehicle_id": current_vehicle.get("id") or st.session_state.get("vehicle_id"),
        "latitude": location.get("latitude"),
        "longitude": location.get("longitude"),
        "accuracy": location.get("accuracy"),
        "manual_city": manual_city or None,
    }
    text_parts: list[str] = []
    with st.chat_message("assistant"):
        placeholder = st.empty()
        try:
            for event, payload in client.chat_stream(data):
                if event == "message":
                    content = payload.get("content", "")
                    current = "".join(text_parts)
                    if not content or current.endswith(content):
                        continue
                    if content.startswith(current):
                        text_parts = [content]
                    else:
                        text_parts.append(content)
                    placeholder.markdown("".join(text_parts))
                elif event == "tool":
                    name = payload.get("name", "")
                    st.caption(f"⏳ {TOOL_STATUS.get(name, '正在处理请求')}")
                elif event == "error":
                    st.error(payload.get("message", "智能助手调用失败"))
        except ApiError as exc:
            st.error(str(exc))
    if text_parts:
        messages.append({"role": "assistant", "content": "".join(text_parts)})
