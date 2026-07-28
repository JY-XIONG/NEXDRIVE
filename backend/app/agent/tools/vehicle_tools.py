import json

from langchain_core.tools import StructuredTool

from app.agent.context import AgentRuntimeContext
from app.agent.middleware import monitored_tool
from app.schemas.auth import UserResponse
from app.schemas.maintenance import MaintenanceResponse
from app.schemas.vehicle import VehicleResponse
from app.services.auth_service import AuthService
from app.services.maintenance_service import MaintenanceService
from app.services.vehicle_service import VehicleService


def build_vehicle_tools(context: AgentRuntimeContext) -> list[StructuredTool]:
    @monitored_tool("get_current_user")
    def get_current_user() -> str:
        """读取当前 JWT 用户的基本资料。无 user_id 参数。"""
        user = AuthService(context.db).get_user(context.user_id)
        data = UserResponse.model_validate(user).model_dump(mode="json") if user else None
        return json.dumps({"ok": bool(data), "user": data}, ensure_ascii=False)

    @monitored_tool("get_vehicle_profile")
    def get_vehicle_profile() -> str:
        """读取请求上下文中当前车辆的档案并强制校验所有权。"""
        if context.vehicle_id is None:
            return json.dumps({"ok": False, "error": "尚未选择车辆"}, ensure_ascii=False)
        vehicle = VehicleService(context.db).get(context.user_id, context.vehicle_id)
        data = VehicleResponse.model_validate(vehicle).model_dump(mode="json")
        return json.dumps({"ok": True, "vehicle": data}, ensure_ascii=False)

    @monitored_tool("get_maintenance_records")
    def get_maintenance_records() -> str:
        """查询当前 JWT 用户的保养记录，可由上下文当前车辆筛选。"""
        records = MaintenanceService(context.db).list(
            context.user_id, context.vehicle_id
        )
        data = [
            MaintenanceResponse.model_validate(item).model_dump(mode="json")
            for item in records
        ]
        return json.dumps({"ok": True, "records": data}, ensure_ascii=False)

    return [
        StructuredTool.from_function(get_current_user, name="get_current_user"),
        StructuredTool.from_function(get_vehicle_profile, name="get_vehicle_profile"),
        StructuredTool.from_function(
            get_maintenance_records, name="get_maintenance_records"
        ),
    ]
