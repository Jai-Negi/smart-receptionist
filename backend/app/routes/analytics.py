from fastapi import APIRouter, Depends

from app.auth import get_current_user, require_project_owner
from app.repositories.firestore_client import get_db
from app.services.analytics import Analytics, get_analytics

router = APIRouter()


@router.get("/api/projects/{project_id}/stats")
async def get_project_stats(
    project_id: str,
    days: int = 30,
    user=Depends(get_current_user),
    db=Depends(get_db),
    analytics: Analytics = Depends(get_analytics),
):
    """Get analytics stats for a project (owner only)"""
    require_project_owner(project_id, user, db)
    stats = await analytics.get_project_stats(project_id, days)
    return {"projectId": project_id, "stats": stats}
