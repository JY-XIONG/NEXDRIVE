from fastapi import APIRouter, Query

from app.api.dependencies import CurrentUser, DbSession
from app.schemas.chat import MonthlyReportResponse
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["月度报告"])


@router.get("/monthly", response_model=MonthlyReportResponse)
def monthly_report(
    db: DbSession,
    current_user: CurrentUser,
    month: str = Query(pattern=r"^\d{4}-\d{2}$"),
    vehicle_id: int = Query(gt=0),
    generate_ai: bool = False,
) -> MonthlyReportResponse:
    service = ReportService(db)
    context = service.context(current_user.id, month, vehicle_id)
    analysis = None
    status = "未请求 AI 分析"
    if generate_ai:
        try:
            analysis = service.generate_ai_analysis(context)
            status = "AI 分析已生成"
        except ValueError as exc:
            status = str(exc)
    return MonthlyReportResponse(
        summary=context["summary"],
        maintenance_records=context["maintenance_records"],
        ai_analysis=analysis,
        ai_status=status,
    )
