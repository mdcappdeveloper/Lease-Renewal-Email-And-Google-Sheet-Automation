import logging
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any, Optional
from pydantic import BaseModel

from app.services.clickup_service import ClickUpService

router = APIRouter()
logger = logging.getLogger(__name__)

class TaskRequest(BaseModel):
    """Request model for creating a ClickUp task"""
    lease_data: Dict[str, Any]
    check_existing: bool = True

@router.post("/create-task", status_code=status.HTTP_201_CREATED)
async def create_clickup_task(request: TaskRequest):
    """
    Create a task in ClickUp.
    
    This endpoint creates a task in ClickUp using the provided lease data.
    If check_existing is True (default), it will first check if a task already exists
    for this lease to prevent duplicates.
    """
    try:
        logger.info("Received request to create ClickUp task")
        clickup_service = ClickUpService()
        
        # Check for existing task if requested
        if request.check_existing:
            existing_task_id = clickup_service.find_existing_task(request.lease_data)
            if existing_task_id:
                logger.info(f"Found existing ClickUp task: {existing_task_id}")
                return {
                    "task_id": existing_task_id,
                    "created": False,
                    "message": "Task already exists"
                }
        
        # Create new task
        task_id = clickup_service.create_lease_renewal_task(request.lease_data)
        
        if task_id:
            logger.info(f"Successfully created ClickUp task: {task_id}")
            return {
                "task_id": task_id,
                "created": True,
                "message": "Task created successfully"
            }
        else:
            logger.error("Failed to create ClickUp task")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create ClickUp task"
            )
    
    except Exception as e:
        logger.error(f"Error creating ClickUp task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create ClickUp task: {str(e)}"
        )

@router.get("/task/{lease_id}", status_code=status.HTTP_200_OK)
async def get_task_by_lease_id(lease_id: str):
    """
    Get a ClickUp task by lease ID.
    
    This endpoint checks if a task exists for the given lease ID.
    """
    try:
        logger.info(f"Checking for existing task for lease ID: {lease_id}")
        clickup_service = ClickUpService()
        
        # Create a minimal lease data dict with just the ID
        lease_data = {"id": lease_id}
        
        task_id = clickup_service.find_existing_task(lease_data)
        
        if task_id:
            logger.info(f"Found existing task: {task_id}")
            return {"task_id": task_id, "exists": True}
        else:
            logger.info(f"No existing task found for lease ID: {lease_id}")
            return {"exists": False}
    
    except Exception as e:
        logger.error(f"Error checking for existing task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check for existing task: {str(e)}"
        ) 