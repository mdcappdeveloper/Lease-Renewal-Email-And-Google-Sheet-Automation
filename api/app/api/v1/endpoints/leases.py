import logging
from datetime import date
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.lease import Lease
from app.schemas.lease import ExpiringLeasesResponse
from app.services.lease_service import LeaseService
from app.services.data_service import DataService

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/check-expiring-leases", response_model=ExpiringLeasesResponse, status_code=status.HTTP_200_OK)
async def check_expiring_leases():
    """
    Check for leases expiring in the next 60-75 days and create ClickUp tasks.
    
    This endpoint:
    1. Identifies leases nearing expiration (60-75 days)
    2. Creates tasks in ClickUp to initiate the renewal process
    3. Returns a summary of the leases found and tasks created
    
    Note: This endpoint checks if a task already exists for a lease before creating
    a new one to prevent duplicate tasks.
    """
    try:
        logger.info("Received request to check expiring leases")
        
        # Initialize services
        data_service = DataService()
        lease_service = LeaseService()
        
        # Fetch lease data from Excel file
        leases = data_service.read_lease_data()
        logger.info(f"Fetched {len(leases)} leases from data service")
        
        # Process leases and create tasks only if they don't already exist
        result = lease_service.process_expiring_leases(leases)
        
        logger.info(f"Found {result.total_found} expiring leases, created {result.processed} tasks")
        return result
    
    except Exception as e:
        logger.error(f"Error processing expiring leases: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process expiring leases: {str(e)}"
        )

@router.get("/all", response_model=List[dict], status_code=status.HTTP_200_OK)
async def get_all_leases():
    """
    Get all leases from the data source.
    
    This endpoint fetches all lease data from the Excel file and returns it.
    """
    try:
        logger.info("Received request to get all leases")
        
        # Initialize data service
        data_service = DataService()
        
        # Fetch lease data from Excel file
        leases = data_service.read_lease_data()
        logger.info(f"Fetched {len(leases)} leases from data service")
        
        # Convert Lease objects to dictionaries
        lease_dicts = [lease.dict() for lease in leases]
        
        return lease_dicts
    
    except Exception as e:
        logger.error(f"Error fetching leases: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch leases: {str(e)}"
        ) 