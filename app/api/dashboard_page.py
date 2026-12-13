from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse


router = APIRouter()

DASHBOARD_FILE = (
    Path(__file__).resolve().parents[1]
    / "templates"
    / "dashboard.html"
)


@router.get("/dashboard", include_in_schema=False)
def dashboard_page():
    if not DASHBOARD_FILE.is_file():
        raise HTTPException(
            status_code=500,
            detail="Dashboard HTML file not found."
        )

    return FileResponse(
        path=DASHBOARD_FILE,
        media_type="text/html"
    )
