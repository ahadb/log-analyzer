from fastapi import APIRouter, UploadFile, File, Query
from app.services.log_analyzer import analyze_log_file
from app.models.responses import AnalysisResponse

router = APIRouter()


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(
    file: UploadFile = File(..., description="Log file in Apache Common Log Format"),
    start_date: str | None = Query(None, description="Filter from date (YYYY-MM-DD)"),
    end_date: str | None = Query(None, description="Filter to date (YYYY-MM-DD)"),
    status_code: int | None = Query(None, description="Filter by HTTP status code"),
    ip_address: str | None = Query(None, description="Filter by IP address"),
):
    """Analyze Apache log file and return statistics."""
    return await analyze_log_file(file, start_date, end_date, status_code, ip_address)
