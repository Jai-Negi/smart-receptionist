import logging

from fastapi import APIRouter, Depends, HTTPException

from app.repositories.firestore_client import get_db

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/projects/{project_id}")
async def get_project(project_id: str, db=Depends(get_db)):
    """Public project metadata. No secrets are returned."""
    try:
        doc = db.collection("projects").document(project_id).get()
        if not doc.exists:
            raise HTTPException(status_code=404, detail="Project not found")

        data = doc.to_dict()
        return {
            "id": project_id,
            "name": data.get("name"),
            "description": data.get("description", ""),
            "status": data.get("status"),
            "createdAt": data.get("createdAt"),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

