"""PDF Report export endpoint."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from app.database.mongodb import get_database
from app.services.pdf_report import generate_scan_pdf

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{scan_id}")
async def export_scan_report_pdf(scan_id: str) -> Response:
    db = get_database()
    scan = await db["scan_history"].find_one({"scan_id": scan_id}, {"_id": 0})
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")

    pdf_bytes = generate_scan_pdf(scan)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="phishguard-report-{scan_id[:8]}.pdf"'},
    )
