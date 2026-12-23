"""本人评估报告：在线查看和下载均使用同一份已回查的快照。"""

from fastapi import APIRouter, Depends, Response
from fastapi.responses import PlainTextResponse

from app.core.deps import get_owned_interview
from app.core.errors import STATE_INVALID, AppError
from app.models.orm import Interview
from app.models.schemas import InterviewReport
from app.services.report_markdown import render_markdown

router = APIRouter(prefix="/interviews", tags=["评估报告"])


def _report(interview: Interview = Depends(get_owned_interview)) -> InterviewReport:
    if (interview.status != "finished" or interview.report_status not in ("done", "partial")
            or not interview.report):
        raise AppError(STATE_INVALID, "报告尚不可用，请检查面试和报告生成状态",
                       detail={"report_status": interview.report_status}, status=422)
    return InterviewReport.model_validate(interview.report)


@router.get("/{interview_id}/report")
def get_report(response: Response, report: InterviewReport = Depends(_report)) -> InterviewReport:
    response.headers["Cache-Control"] = "no-store"
    return report


@router.get("/{interview_id}/report.md", response_class=PlainTextResponse)
def download_report(report: InterviewReport = Depends(_report)) -> PlainTextResponse:
    return PlainTextResponse(render_markdown(report), media_type="text/markdown", headers={
        "Content-Disposition": f'attachment; filename="interview-{report.interview_id}.md"',
        "Cache-Control": "no-store",
    })
