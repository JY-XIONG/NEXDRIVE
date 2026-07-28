import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from streamlit.testing.v1 import AppTest

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

import api_client  # noqa: E402
from views import assistant  # noqa: E402


class FakeSessionState(dict):
    def __getattr__(self, name: str):
        return self[name]

    def __setattr__(self, name: str, value) -> None:
        self[name] = value


class FakeApiClient:
    def __init__(self, token: str | None = None):
        self.token = token

    def me(self) -> dict:
        return {
            "id": 1,
            "username": "前端测试用户",
            "email": "frontend@example.com",
        }

    def vehicles(self) -> list[dict]:
        return []

    def system_status(self) -> dict:
        return {
            "fastapi_connected": True,
            "database_connected": True,
            "database_tables_initialized": True,
            "dashscope_configured": False,
            "amap_configured": False,
            "qweather_configured": False,
            "rag": {"initialized": False},
            "chat_model": "qwen-plus",
            "embedding_model": "text-embedding-v4",
        }


def test_login_page_has_no_business_navigation() -> None:
    with patch.object(api_client, "ApiClient", FakeApiClient):
        app = AppTest.from_file(FRONTEND_DIR / "app.py")
        app.run(timeout=20)
    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["登录", "注册"]
    rendered = str(app)
    for hidden_name in [
        "assistant",
        "dashboard",
        "records",
        "reports",
        "vehicles",
        "init",
    ]:
        assert hidden_name not in rendered


def test_logged_in_navigation_and_empty_vehicle_jump() -> None:
    with patch.object(api_client, "ApiClient", FakeApiClient):
        app = AppTest.from_file(FRONTEND_DIR / "app.py")
        app.session_state["access_token"] = "test-token"
        app.run(timeout=20)
        assert not app.exception
        assert any(header.value == "用车仪表盘" for header in app.header)
        assert any(
            subheader.value == "尚未添加车辆" for subheader in app.subheader
        )
        add_button = next(
            button for button in app.button if button.label == "立即添加车辆"
        )
        add_button.click().run(timeout=20)
    assert not app.exception
    assert any(header.value == "车辆管理" for header in app.header)
    assert any(
        subheader.value == "尚未添加车辆" for subheader in app.subheader
    )


def test_browser_location_result_is_saved() -> None:
    session_state = FakeSessionState(location_request_id=1, location_requested=True)
    fake_st = SimpleNamespace(session_state=session_state, rerun=Mock())
    fake_component = Mock(
        return_value={
            "ok": True,
            "coords": {
                "latitude": 28.68,
                "longitude": 115.86,
                "accuracy": 20.0,
            },
        }
    )
    fake_module = SimpleNamespace(streamlit_js_eval=fake_component)

    with (
        patch.object(assistant, "st", fake_st),
        patch.dict(sys.modules, {"streamlit_js_eval": fake_module}),
    ):
        assistant._capture_location()

    assert session_state["location_requested"] is False
    assert session_state["location_status"] == "已授权"
    assert session_state["location"] == {
        "latitude": 28.68,
        "longitude": 115.86,
        "accuracy": 20.0,
    }
    fake_st.rerun.assert_called_once()


def test_browser_location_permission_error_is_visible() -> None:
    session_state = FakeSessionState(location_request_id=2, location_requested=True)
    fake_st = SimpleNamespace(session_state=session_state, rerun=Mock())
    fake_module = SimpleNamespace(
        streamlit_js_eval=Mock(
            return_value={
                "ok": False,
                "error": {"code": 1, "message": "User denied Geolocation"},
            }
        )
    )

    with (
        patch.object(assistant, "st", fake_st),
        patch.dict(sys.modules, {"streamlit_js_eval": fake_module}),
    ):
        assistant._capture_location()

    assert session_state["location_requested"] is False
    assert session_state["location_status"] == "定位失败"
    assert "地址栏" in session_state["location_error"]
    fake_st.rerun.assert_called_once()
