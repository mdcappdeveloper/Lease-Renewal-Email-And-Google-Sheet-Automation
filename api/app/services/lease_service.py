import logging
from datetime import date
from typing import List, Dict, Any

from app.models.lease import Lease
from app.schemas.lease import ExpiringLeaseResponse, ExpiringLeasesResponse
from app.services.clickup_service import ClickUpService
from app.services.data_service import DataService

logger = logging.getLogger(__name__)


class LeaseService:
    def __init__(self, data_service=None):
        """
        Initialize LeaseService with ClickUpService and DataService.
        
        Args:
            data_service: Optional DataService instance
        """
        self.clickup_service = ClickUpService()
        # Initialize data_service if not provided
        self.data_service = data_service or DataService()
        logger.info("LeaseService initialized with data service")
    
    def _generate_lease_id(self, lease) -> str:
        """Generate a unique identifier for a lease using Property and Unit"""
        return f"{lease.Property}_{lease.Unit}"
    
    def find_expiring_leases(self, leases: List[Lease], days_min: int = 60, days_max: int = 75) -> List[Dict[str, Any]]:
        """
        Find leases that are expiring within the specified range of days.
        
        Args:
            leases: List of lease objects
            days_min: Minimum days until expiry
            days_max: Maximum days until expiry
            
        Returns:
            List of leases expiring within the specified range
        """
        today = date.today()
        expiring_leases = []
        
        for lease in leases:
            days_until_expiry = (lease.LeaseEnd - today).days
            
            if days_min <= days_until_expiry <= days_max:
                lease_id = self._generate_lease_id(lease)
                logger.info(f"Lease {lease_id} expires in {days_until_expiry} days")
                expiring_lease_data = lease.dict()
                expiring_lease_data['days_until_expiry'] = days_until_expiry
                expiring_lease_data['id'] = lease_id  # Add generated ID to the data
                expiring_leases.append(expiring_lease_data)
        
        return expiring_leases
    
    def process_expiring_leases(self, leases: List[Lease]) -> ExpiringLeasesResponse:
        """
        Process all expiring leases and create ClickUp tasks.
        
        Args:
            leases: List of lease objects
            
        Returns:
            ExpiringLeasesResponse with processing results
        """
        logger.info(f"Processing expiring leases from {len(leases)} total leases")
        expiring_leases = self.find_expiring_leases(leases)
        
        processed_leases = []
        processed_count = 0
        
        logger.info(f"Creating ClickUp tasks for {len(expiring_leases)} expiring leases")
        for lease_data in expiring_leases:
            logger.debug(f"Processing lease: {lease_data['id']} - {lease_data['Property']} Unit {lease_data.get('Unit', '')}")
            
            response = ExpiringLeaseResponse(
                lease_id=lease_data["id"],
                property_address=lease_data["Property"],
                tenant_name=lease_data["Tenant"],
                owner_name=lease_data["OwnerLandlord"],
                days_until_expiry=lease_data["days_until_expiry"],
                end_date=lease_data["LeaseEnd"],
                task_created=False,
                unit=lease_data.get("Unit", ""),
                rent=lease_data.get("Rent", ""),
                lease_start=lease_data.get("LeaseStart", None),
                renewal_email_sent=lease_data.get("RenewalEmailSent", ""),
                renewing=lease_data.get("Renewing", ""),
                moved_out=lease_data.get("MovedOut", ""),
                lease_sent=lease_data.get("LeaseSent", ""),
                lease_signed=lease_data.get("LeaseSigned", ""),
                move_out_amount=lease_data.get("MoveOutAmount", ""),
                security_deposit=lease_data.get("SecurityDeposit", ""),
                notes=lease_data.get("Notes", ""),
                renewal_email=lease_data.get("RenewalEmail", ""),
                new_rent_amount=lease_data.get("NewRentAmount", ""),
                tenant_email=lease_data.get("TenantEmail", ""),
                owner_email=lease_data.get("OwnerEmail", "")
            )
            
            # First check if a task already exists
            existing_task_id = self.clickup_service.find_existing_task(lease_data)
            
            if existing_task_id:
                # Use existing task
                logger.info(f"Found existing renewal task (ID: {existing_task_id}) for {lease_data['Property']} Unit {lease_data.get('Unit', '')}")
                response.task_created = True
                response.task_id = existing_task_id
                processed_count += 1
            else:
                # Create new task only if one doesn't exist
                task_id = self.clickup_service.create_lease_renewal_task(lease_data)
                
                if task_id:
                    response.task_created = True
                    response.task_id = task_id
                    processed_count += 1
                    logger.info(f"Created renewal task (ID: {task_id}) for {lease_data['Property']} Unit {lease_data.get('Unit', '')}")
                else:
                    response.error_message = "Failed to create ClickUp task"
                    logger.error(f"Failed to create renewal task for {lease_data['Property']} Unit {lease_data.get('Unit', '')}")
            
            processed_leases.append(response)
        
        logger.info(f"Lease processing complete. Found: {len(expiring_leases)}, Successfully processed: {processed_count}")
        return ExpiringLeasesResponse(
            total_found=len(expiring_leases),
            processed=processed_count,
            leases=processed_leases
        )
