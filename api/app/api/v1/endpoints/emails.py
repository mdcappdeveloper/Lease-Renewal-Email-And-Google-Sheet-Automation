import logging
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Body, status, Query, Depends

from app.services.email_service import EmailService
from app.services.clickup_service import ClickUpService
from app.services.lease_service import LeaseService

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/send-tenant-notification", status_code=status.HTTP_200_OK)
async def send_tenant_renewal_notification(
    task_id: str = Body(...),
    tenant_email: Optional[str] = Body(None)
):
    """
    Send a tenant renewal notification using data from a ClickUp task.
    
    Args:
        task_id: ClickUp task ID
        tenant_email: Override tenant email (optional)
        
    Returns:
        Dict[str, Any]: Result of the email sending process
    """
    # Initialize services
    email_service = EmailService()
    clickup_service = ClickUpService()
    
    # Get task data
    task_data = clickup_service.get_task(task_id)
    if not task_data:
        raise HTTPException(status_code=404, detail=f"Task with ID {task_id} not found")
    
    # Extract task information
    task_name = task_data.get("name", "")
    task_description = task_data.get("description", "")
    
    # Parse task name to extract property name
    property_name = ""
    if "Lease Renewal:" in task_name:
        property_name = task_name.split("Lease Renewal:")[1].strip()
    
    # Extract lease information from task description
    lease_data = {
        "Property": property_name,
        "id": task_id  # Use task ID as lease ID
    }
    
    # Extract tenant information
    if "Tenant:" in task_description:
        tenant_line = [line for line in task_description.split("\n") if "Tenant:" in line]
        if tenant_line:
            lease_data["Tenant"] = tenant_line[0].split("Tenant:")[1].strip()
    
    # Extract unit information
    if "Unit:" in task_description:
        unit_line = [line for line in task_description.split("\n") if "Unit:" in line]
        if unit_line:
            lease_data["Unit"] = unit_line[0].split("Unit:")[1].strip()
    else:
        lease_data["Unit"] = ""  # Empty string if no unit
    
    # Extract lease end date
    if "Lease End Date:" in task_description:
        lease_end_line = [line for line in task_description.split("\n") if "Lease End Date:" in line]
        if lease_end_line:
            lease_data["LeaseEnd"] = lease_end_line[0].split("Lease End Date:")[1].strip()
    
    # Use provided tenant email or extract from description
    if tenant_email:
        lease_data["TenantEmail"] = tenant_email
    elif "Tenant Email:" in task_description:
        email_line = [line for line in task_description.split("\n") if "Tenant Email:" in line]
        if email_line:
            lease_data["TenantEmail"] = email_line[0].split("Tenant Email:")[1].strip()
    else:
        raise HTTPException(status_code=400, detail="Tenant email not found in task and not provided")
    
    # Validate required fields
    required_fields = ["Tenant", "TenantEmail", "Property", "LeaseEnd"]
    for field in required_fields:
        if field not in lease_data or not lease_data[field]:
            raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
    
    # Send tenant notification
    tenant_email_sent = email_service.send_tenant_renewal_notification(lease_data)
    
    if not tenant_email_sent:
        raise HTTPException(status_code=500, detail="Failed to send tenant renewal notification")
    
    # Update task with email sent status
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    email_status = f"""
    
    --- Tenant Notification Status (Updated: {timestamp}) ---
    Tenant Email Sent: ✅
    To: {lease_data["TenantEmail"]}
    """
    
    # Check if status already exists in description
    if "--- Tenant Notification Status" in task_description:
        # Replace existing status section
        parts = task_description.split("--- Tenant Notification Status")
        updated_description = parts[0] + email_status
    else:
        # Append new status section
        updated_description = task_description + email_status
    
    clickup_service.update_task_description(task_id, updated_description)
    
    return {
        "success": True, 
        "message": f"Tenant renewal notification sent successfully to {lease_data['TenantEmail']}",
        "task_id": task_id,
        "lease_data": lease_data
    }

@router.post("/send-owner-notification", status_code=status.HTTP_200_OK)
async def send_owner_renewal_notification(
    task_id: str = Body(...),
    owner_email: Optional[str] = Body(None)
):
    """
    Send an owner renewal notification using data from a ClickUp task.
    
    Args:
        task_id: ClickUp task ID
        owner_email: Override owner email (optional)
        
    Returns:
        Dict[str, Any]: Result of the email sending process
    """
    logger.info('Starting owner notification process for task ID: %s', task_id)
    
    try:
        # Initialize services
        logger.debug('Initializing email and ClickUp services')
        email_service = EmailService()
        clickup_service = ClickUpService()
        
        # Get task data
        logger.info('Fetching ClickUp task data for ID: %s', task_id)
        task_data = clickup_service.get_task(task_id)
        if not task_data:
            logger.error('Task not found with ID: %s', task_id)
            raise HTTPException(status_code=404, detail=f"Task with ID {task_id} not found")
        
        logger.debug('Task data retrieved: %s', task_data.get('name', 'Unnamed task'))
        
        # Extract task information
        task_name = task_data.get("name", "")
        task_description = task_data.get("description", "")
        
        # Parse task name to extract property name
        property_name = ""
        if "Lease Renewal:" in task_name:
            property_name = task_name.split("Lease Renewal:")[1].strip()
            logger.debug('Extracted property name from task: %s', property_name)
        
        lease_data = {"Property": property_name, "id": task_id}
        
        # Extract tenant information
        if "Tenant:" in task_description:
            tenant_line = [line for line in task_description.split("\n") if "Tenant:" in line]
            if tenant_line:
                lease_data["Tenant"] = tenant_line[0].split("Tenant:")[1].strip()
                logger.debug('Extracted tenant name: %s', lease_data["Tenant"])
        
        # Extract unit information
        if "Unit:" in task_description:
            unit_line = [line for line in task_description.split("\n") if "Unit:" in line]
            if unit_line:
                lease_data["Unit"] = unit_line[0].split("Unit:")[1].strip()
                logger.debug('Extracted unit number: %s', lease_data["Unit"])
        else:
            lease_data["Unit"] = ""
            logger.debug('No unit information found in task description')
        
        # Extract lease end date
        if "Lease End Date:" in task_description:
            lease_end_line = [line for line in task_description.split("\n") if "Lease End Date:" in line]
            if lease_end_line:
                lease_data["LeaseEnd"] = lease_end_line[0].split("Lease End Date:")[1].strip()
                logger.debug('Extracted lease end date: %s', lease_data["LeaseEnd"])
        
        # Extract rent information
        if "Current Rent:" in task_description:
            rent_line = [line for line in task_description.split("\n") if "Current Rent:" in line]
            if rent_line:
                rent_str = rent_line[0].split("Current Rent:")[1].strip()
                logger.debug('Raw rent string extracted: %s', rent_str)
                if rent_str.startswith("$"):
                    rent_str = rent_str[1:]
                try:
                    lease_data["Rent"] = float(rent_str)
                    logger.info('Successfully parsed rent amount: $%.2f', lease_data["Rent"])
                except ValueError:
                    lease_data["Rent"] = 0
                    logger.warning('Failed to parse rent value: %s', rent_str)
        
        # Extract owner information
        if "Owner:" in task_description:
            owner_line = [line for line in task_description.split("\n") if "Owner:" in line]
            if owner_line:
                lease_data["OwnerLandlord"] = owner_line[0].split("Owner:")[1].strip()
                logger.debug('Extracted owner name: %s', lease_data["OwnerLandlord"])
        
        # Handle owner email
        if owner_email:
            lease_data["OwnerEmail"] = owner_email
            logger.info('Using provided owner email override: %s', owner_email)
        elif "Owner Email:" in task_description:
            email_line = [line for line in task_description.split("\n") if "Owner Email:" in line]
            if email_line:
                lease_data["OwnerEmail"] = email_line[0].split("Owner Email:")[1].strip()
                logger.debug('Extracted owner email from task: %s', lease_data["OwnerEmail"])
        else:
            logger.error('No owner email found in task or provided input')
            raise HTTPException(status_code=400, detail="Owner email not found in task and not provided")
        
        # Validate required fields
        required_fields = ["OwnerEmail", "Property", "Tenant", "LeaseEnd", "Rent"]
        logger.debug('Validating required fields: %s', required_fields)
        
        for field in required_fields:
            if field not in lease_data or not lease_data[field]:
                logger.error('Missing required field: %s', field)
                raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
        
        logger.info('All required fields validated successfully')
        
        # Send owner notification
        logger.info('Attempting to send owner notification to: %s', lease_data["OwnerEmail"])
        owner_email_sent = email_service.send_owner_renewal_notification(lease_data)
        
        if not owner_email_sent:
            logger.error('Failed to send owner notification to: %s', lease_data["OwnerEmail"])
            raise HTTPException(status_code=500, detail="Failed to send owner renewal notification")
        
        logger.info('Successfully sent owner notification to: %s', lease_data["OwnerEmail"])
        
        # Update task with email sent status
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        email_status = f"\n\n--- Owner Notification Status (Updated: {timestamp}) ---\nOwner Email Sent: ✅\nTo: {lease_data['OwnerEmail']}"
        
        logger.debug('Preparing task description update')
        if "--- Owner Notification Status" in task_description:
            parts = task_description.split("--- Owner Notification Status")
            updated_description = parts[0] + email_status
            logger.debug('Replaced existing status section in task description')
        else:
            updated_description = task_description + email_status
            logger.debug('Appended new status section to task description')
        
        logger.info('Updating ClickUp task description for ID: %s', task_id)
        clickup_service.update_task_description(task_id, updated_description)
        logger.debug('Task description updated successfully')
        
        return {
            "success": True, 
            "message": f"Owner renewal notification sent successfully to {lease_data['OwnerEmail']}",
            "task_id": task_id,
            "lease_data": lease_data
        }
    
    except Exception as e:
        logger.exception('Unexpected error in send_owner_renewal_notification: %s', str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        ) 

@router.post("/send-renewal-notifications", status_code=status.HTTP_200_OK, response_model=Dict)
async def send_renewal_notifications(
    days_min: int = Query(60, description="Minimum days until lease expiry"),
    days_max: int = Query(75, description="Maximum days until lease expiry")
):
    """
    Send renewal notifications to tenants with leases expiring in the specified time range.
    
    Args:
        days_min: Minimum days until expiry (default 60)
        days_max: Maximum days until expiry (default 75)
        
    Returns:
        Dict: Summary of sent emails
    """
    try:
        # Initialize services
        lease_service = LeaseService()
        email_service = EmailService(lease_service=lease_service)
        
        result = await email_service.send_pending_renewal_notifications(days_min=days_min, days_max=days_max)
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
            
        return result
    
    except Exception as e:
        logger.exception(f"Error sending renewal notifications: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send renewal notifications: {str(e)}"
        ) 