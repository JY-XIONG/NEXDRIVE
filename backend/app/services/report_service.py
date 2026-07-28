from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.model_factory import create_chat_model
from app.schemas.maintenance import MaintenanceResponse
from app.services.driving_service import DrivingService
from app.services.maintenance_service import MaintenanceService


class ReportService:
    def __init__(self, db: Session, settings: Settings | None = None):
        self.db = db
        self.settings = settings or get_settings()

    def context(self, user_id: int, month: str, vehicle_id: int) -> dict[str, object]:
        summary = DrivingService(self.db).monthly_summary(user_id, month, vehicle_id)
        maintenance = MaintenanceService(self.db).list(user_id, vehicle_id)
        return {
            "summary": summary.model_dump(mode="json"),
            "maintenance_records": [
                MaintenanceResponse.model_validate(item).model_dump(mode="json")
                for item in maintenance
                if item.maintenance_date.strftime("%Y-%m") == month
            ],
        }

    def generate_ai_analysis(self, context: dict[str, object]) -> str:
        if not self.settings.dashscope_api_key:
            raise ValueError("缺少 DASHSCOPE_API_KEY，AI 分析未生成")
        prompt = (
            Path(__file__).resolve().parents[1] / "prompts" / "report_prompt.txt"
        ).read_text(encoding="utf-8")
        model = create_chat_model(self.settings)
        result = model.invoke(
            [
                ("system", prompt),
                ("human", f"以下是已验证的结构化数据：\n{context}"),
            ]
        )
        return str(result.content)
