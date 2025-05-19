import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body, status
import json
import requests

from app.services.email_service import EmailService
from app.services.clickup_service import ClickUpService
from app.services.renewal_notification_service import RenewalNotificationService
from app.services.llm_analysis_service import LLMAnalysisService
from app.api.deps import get_email_service, get_clickup_service, get_llm_service

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/send-notifications", status_code=status.HTTP_200_OK)
async def send_renewal_notifications(
    lease_data: Dict[str, Any] = Body(...),
    task_id: Optional[str] = None
):
    """
    Send renewal notifications to tenant and owner for a single lease.
    
    Args:
        lease_data: Dictionary containing lease information
        task_id: ClickUp task ID (optional)
        
    Returns:
        Dict[str, Any]: Result of the notification process
    """
    # Validate required fields
    required_fields = ["Tenant", "TenantEmail", "OwnerLandlord", "OwnerEmail", "Property", "LeaseEnd"]
    for field in required_fields:
        if field not in lease_data or not lease_data[field]:
            raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
    
    try:
        # Initialize services
        email_service = EmailService()
        clickup_service = ClickUpService()
        notification_service = RenewalNotificationService(email_service, clickup_service)
        
        # Send notifications
        result = notification_service.send_renewal_notifications(lease_data, task_id)
        
        # Check if notifications were sent
        if not result["tenant_email_sent"] and not result["owner_email_sent"]:
            raise HTTPException(status_code=500, detail="Failed to send renewal notifications")
        
        return result
    
    except Exception as e:
        logger.error(f"Failed to send renewal notifications: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send renewal notifications: {str(e)}"
        )

@router.post("/send-batch-notifications", status_code=status.HTTP_200_OK)
async def send_batch_renewal_notifications(
    leases: List[Dict[str, Any]] = Body(...)
):
    """
    Send renewal notifications to tenants and owners for multiple leases.
    
    Args:
        leases: List of dictionaries containing lease information
        
    Returns:
        List[Dict[str, Any]]: Results of the notification processes
    """
    # Validate input
    if not leases:
        raise HTTPException(status_code=400, detail="No leases provided")
    
    try:
        # Initialize services
        email_service = EmailService()
        clickup_service = ClickUpService()
        notification_service = RenewalNotificationService(email_service, clickup_service)
        
        # Send notifications
        results = notification_service.send_batch_renewal_notifications(leases)
        
        return results
    
    except Exception as e:
        logger.error(f"Failed to send batch renewal notifications: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send batch renewal notifications: {str(e)}"
        )

@router.post("/send-tenant-notification", status_code=status.HTTP_200_OK)
async def send_tenant_renewal_notification(
    lease_data: Dict[str, Any] = Body(...),
    task_id: Optional[str] = None
):
    """
    Send renewal notification to tenant only.
    
    Args:
        lease_data: Dictionary containing lease information
        task_id: ClickUp task ID (optional)
        
    Returns:
        Dict[str, Any]: Result of the notification process
    """
    # Validate required fields
    required_fields = ["Tenant", "TenantEmail", "Property", "LeaseEnd"]
    for field in required_fields:
        if field not in lease_data or not lease_data[field]:
            raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
    
    try:
        # Initialize services
        email_service = EmailService()
        clickup_service = ClickUpService()
        
        # Send tenant notification
        tenant_email_sent = email_service.send_tenant_renewal_notification(lease_data)
        
        # Update ClickUp task if provided
        clickup_updated = False
        if task_id and tenant_email_sent:
            try:
                # Get current task data
                task_data = clickup_service.get_task(task_id)
                if task_data:
                    # Update description with notification status
                    description = task_data.get("description", "")
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    status_update = f"""
                    
                    --- Tenant Notification Status (Updated: {timestamp}) ---
                    Tenant Email Sent: {"✅" if tenant_email_sent else "❌"}
                    """
                    
                    # Append status update to description
                    if "--- Tenant Notification Status" in description:
                        # Replace existing status section
                        description_parts = description.split("--- Tenant Notification Status")
                        description = description_parts[0] + status_update
                    else:
                        # Append new status section
                        description += status_update
                    
                    # Update task
                    clickup_service.update_task_description(task_id, description)
                    clickup_updated = True
            except Exception as e:
                logger.error(f"Failed to update ClickUp task: {str(e)}")
        
        # Return result
        result = {
            "tenant_email_sent": tenant_email_sent,
            "clickup_updated": clickup_updated,
            "task_id": task_id
        }
        
        if not tenant_email_sent:
            raise HTTPException(status_code=500, detail="Failed to send tenant renewal notification")
        
        return result
    
    except Exception as e:
        logger.error(f"Failed to send tenant renewal notification: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send tenant renewal notification: {str(e)}"
        )

@router.post("/send-owner-notification", status_code=status.HTTP_200_OK)
async def send_owner_renewal_notification(
    lease_data: Dict[str, Any] = Body(...),
    task_id: Optional[str] = None
):
    """
    Send renewal notification to owner only.
    
    Args:
        lease_data: Dictionary containing lease information
        task_id: ClickUp task ID (optional)
        
    Returns:
        Dict[str, Any]: Result of the notification process
    """
    # Validate required fields
    required_fields = ["OwnerLandlord", "OwnerEmail", "Property", "Tenant", "LeaseEnd", "Rent"]
    for field in required_fields:
        if field not in lease_data or not lease_data[field]:
            raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
    
    try:
        # Initialize services
        email_service = EmailService()
        clickup_service = ClickUpService()
        
        # Send owner notification
        owner_email_sent = email_service.send_owner_renewal_notification(lease_data)
        
        # Update ClickUp task if provided
        clickup_updated = False
        if task_id and owner_email_sent:
            try:
                # Get current task data
                task_data = clickup_service.get_task(task_id)
                if task_data:
                    # Update description with notification status
                    description = task_data.get("description", "")
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    status_update = f"""
                    
                    --- Owner Notification Status (Updated: {timestamp}) ---
                    Owner Email Sent: {"✅" if owner_email_sent else "❌"}
                    """
                    
                    # Append status update to description
                    if "--- Owner Notification Status" in description:
                        # Replace existing status section
                        description_parts = description.split("--- Owner Notification Status")
                        description = description_parts[0] + status_update
                    else:
                        # Append new status section
                        description += status_update
                    
                    # Update task
                    clickup_service.update_task_description(task_id, description)
                    clickup_updated = True
            except Exception as e:
                logger.error(f"Failed to update ClickUp task: {str(e)}")
        
        # Return result
        result = {
            "owner_email_sent": owner_email_sent,
            "clickup_updated": clickup_updated,
            "task_id": task_id
        }
        
        if not owner_email_sent:
            raise HTTPException(status_code=500, detail="Failed to send owner renewal notification")
        
        return result
    
    except Exception as e:
        logger.error(f"Failed to send owner renewal notification: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send owner renewal notification: {str(e)}"
        )

@router.post("/check-responses", status_code=status.HTTP_200_OK)
async def check_responses(
    email_service: EmailService = Depends(get_email_service),
    clickup_service: ClickUpService = Depends(get_clickup_service),
    llm_service: LLMAnalysisService = Depends(get_llm_service)
):
    """Process tenant and owner responses to renewal notifications using LLM analysis."""
    try:
        responses = await email_service.read_responses()
        
        results = {
            'tenant': {'processed': 0, 'needs_review': 0, 'analyses': []},
            'owner': {'processed': 0, 'needs_review': 0, 'analyses': []}
        }
        
        # Process tenant responses
        for response in responses['tenant_responses']:
            analysis = await llm_service.analyze_email(response['body'])
            results['tenant']['analyses'].append(analysis)
            
            if analysis['is_clear']:
                status_text = "Tenant Approved" if analysis['wants_to_renew'] else "Move-Out"
                notes = (
                    f"Tenant response analyzed by LLM:\n"
                    f"Intent: {analysis['analysis']['intent']}\n"
                    f"Confidence: {analysis['analysis']['confidence']}\n"
                    f"Key phrases: {', '.join(analysis['analysis']['key_phrases'])}\n"
                    f"Original text: {analysis['original_text']}"
                )
                
                # await clickup_service.update_task_status(
                #     property_ref=response['property_ref'],
                #     status=status_text,
                #     notes=notes
                # )
                results['tenant']['processed'] += 1
            else:
                # Commented out ClickUp review task creation
                # await clickup_service.create_review_task(
                #     f"Review Tenant Response - {response['property_ref']}",
                #     f"LLM Analysis:\n{json.dumps(analysis['analysis'], indent=2)}\n\n"
                #     f"Original Response:\n{analysis['original_text']}"
                # )
                results['tenant']['needs_review'] += 1
        
        # Process owner responses
        for response in responses['owner_responses']:
            analysis = await llm_service.analyze_email(response['body'])
            results['owner']['analyses'].append(analysis)
            
            if analysis['is_clear']:
                status_text = "Owner Approved" if analysis['wants_to_renew'] else "Move-Out"
                notes = (
                    f"Owner response analyzed by LLM:\n"
                    f"Intent: {analysis['analysis']['intent']}\n"
                    f"Confidence: {analysis['analysis']['confidence']}\n"
                    f"Rent details: {analysis['analysis']['rent_details']}\n"
                    f"Additional requests: {', '.join(analysis['analysis']['additional_requests'])}\n"
                    f"Original text: {analysis['original_text']}"
                )
                
                if analysis['rent_increase']:
                    notes += f"\nRequested rent increase: ${analysis['rent_increase']}"
                
                # await clickup_service.update_task_status(
                #     property_ref=response['property_ref'],
                #     status=status_text,
                #     notes=notes
                # )
                results['owner']['processed'] += 1
            else:
                # Commented out ClickUp review task creation
                # await clickup_service.create_review_task(
                #     f"Review Owner Response - {response['property_ref']}",
                #     f"LLM Analysis:\n{json.dumps(analysis['analysis'], indent=2)}\n\n"
                #     f"Original Response:\n{analysis['original_text']}"
                # )
                results['owner']['needs_review'] += 1
        
        return {
            "status": "success",
            "results": {
                "tenant": {
                    "processed": results['tenant']['processed'],
                    "needs_review": results['tenant']['needs_review'],
                    "total_responses": len(results['tenant']['analyses'])
                },
                "owner": {
                    "processed": results['owner']['processed'],
                    "needs_review": results['owner']['needs_review'],
                    "total_responses": len(results['owner']['analyses'])
                }
            },
            "detailed_analyses": {
                "tenant": results['tenant']['analyses'],
                "owner": results['owner']['analyses']
            }
        }
        
    except Exception as e:
        logger.error(f"Error processing responses: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.post("/update-renewal-status", status_code=status.HTTP_200_OK)
async def update_renewal_status(
    task_id: str = Body(...),
    is_renewing: bool = Body(...),
    new_rent_amount: Optional[float] = Body(None)
):
    """
    Update the renewal status and optionally the new rent amount for a lease.
    
    Args:
        task_id: ClickUp task ID
        is_renewing: Whether the tenant is renewing
        new_rent_amount: New rent amount (if renewing)
        
    Returns:
        Dict: Result of the update operation
    """
    try:
        # Initialize services
        clickup_service = ClickUpService()
        
        # Update renewal status in ClickUp
        status_updated = clickup_service.update_renewal_status(task_id, is_renewing)
        
        # If renewing and new rent amount provided, update that too
        rent_updated = False
        if is_renewing and new_rent_amount:
            # Get custom fields
            field_mapping = clickup_service._get_custom_fields()
            rent_field_id = field_mapping.get("New Rent Amount")
            
            if rent_field_id:
                # Update new rent amount
                update_data = {
                    "custom_fields": {
                        rent_field_id: new_rent_amount
                    }
                }
                
                url = f"{clickup_service.base_url}/task/{task_id}"
                response = requests.put(url, headers=clickup_service.headers, json=update_data)
                rent_updated = response.status_code == 200
        
        return {
            "task_id": task_id,
            "status_updated": status_updated,
            "rent_updated": rent_updated,
            "is_renewing": is_renewing,
            "new_rent_amount": new_rent_amount if is_renewing and new_rent_amount else None
        }
        
    except Exception as e:
        logger.error(f"Failed to update renewal status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update renewal status: {str(e)}"
        ) 