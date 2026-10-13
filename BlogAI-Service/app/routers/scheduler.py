from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.scheduler.manager import scheduler_manager
from app.auth import get_current_auth

router = APIRouter(
    prefix="/api/scheduler",
    tags=["scheduler"],
    dependencies=[Depends(get_current_auth)],
)


class ToggleRequest(BaseModel):
    is_enabled: bool = Field(..., description="True to enable scheduler, False to pause")


class UpdateConfigRequest(BaseModel):
    interval_minutes: Optional[int] = Field(None, ge=5, le=10080, description="Interval in minutes (min 5, max 7 days)")
    keywords: Optional[List[str]] = Field(None, description="List of keywords to track")


@router.get("/config")
def get_scheduler_config(db: Session = Depends(get_db)):
    """Get current scheduler configuration, ON/OFF state, and next run timestamp."""
    return scheduler_manager.get_status(db=db)


@router.post("/toggle")
def toggle_scheduler(payload: ToggleRequest, db: Session = Depends(get_db)):
    """Turn the autonomous discovery scheduler ON or OFF."""
    return scheduler_manager.toggle(payload.is_enabled, db=db)


@router.post("/config")
def update_scheduler_config(payload: UpdateConfigRequest, db: Session = Depends(get_db)):
    """Update scheduler frequency and target keywords."""
    return scheduler_manager.update_config(
        interval_minutes=payload.interval_minutes,
        keywords=payload.keywords,
        db=db,
    )


@router.post("/trigger")
async def trigger_scheduler_now():
    """Trigger an immediate out-of-band discovery run."""
    return scheduler_manager.trigger_now()


@router.get("/history")
def get_scheduler_history(limit: int = 20, db: Session = Depends(get_db)):
    """Get recent execution audit logs for autonomous discovery runs."""
    return scheduler_manager.get_history(limit=limit, db=db)


@router.get("/notifications")
def get_scheduler_notifications(limit: int = 10, db: Session = Depends(get_db)):
    """Get recent in-app notification alerts for the admin dashboard/studio."""
    return scheduler_manager.get_notifications(limit=limit, db=db)


@router.post("/notifications/clear")
def clear_scheduler_notifications(db: Session = Depends(get_db)):
    """Clear / dismiss all existing in-app discovery notifications."""
    return scheduler_manager.clear_notifications(db=db)


