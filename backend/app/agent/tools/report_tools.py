import json
from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.tools import StructuredTool

from app.agent.context import AgentRuntimeContext
from app.agent.middleware import monitored_tool
from app.core.config import get_settings
from app.services.driving_service import DrivingService
from app.services.report_service import ReportService


def current_month() -> str:
    return datetime.now(ZoneInfo(get_settings().timezone)).strftime("%Y-%m")


def build_report_tools(context: AgentRuntimeContext) -> list[StructuredTool]:
    @monitored_tool("get_monthly_driving_summary")
    def get_monthly_driving_summary() -> str:
        """查询真实系统当前月份的行驶和费用汇总。"""
        summary = DrivingService(context.db).monthly_summary(
            context.user_id, current_month(), context.vehicle_id
        )
        return json.dumps(
            {"ok": True, "summary": summary.model_dump(mode="json")},
            ensure_ascii=False,
        )

    @monitored_tool("fill_context_for_report")
    def fill_context_for_report() -> str:
        """填充月度报告私有数据，并将本请求后续提示词切换为报告模式。"""
        if context.vehicle_id is None:
            return json.dumps({"ok": False, "error": "尚未选择车辆"}, ensure_ascii=False)
        context.report = True
        report_context = ReportService(context.db).context(
            context.user_id, current_month(), context.vehicle_id
        )
        return json.dumps(
            {"ok": True, "month": current_month(), **report_context},
            ensure_ascii=False,
        )

    return [
        StructuredTool.from_function(
            get_monthly_driving_summary,
            name="get_monthly_driving_summary",
            description="查询当前用户当前自然月的行驶与费用汇总，无参数。",
        ),
        StructuredTool.from_function(
            fill_context_for_report,
            name="fill_context_for_report",
            description="生成月度报告前必须调用；填充可信数据并切换报告提示词，无参数。",
        ),
    ]
