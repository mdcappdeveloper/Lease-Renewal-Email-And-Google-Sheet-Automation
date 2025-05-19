import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from app.services.email_service import EmailService
from app.services.clickup_service import ClickUpService

logger = logging.getLogger(__name__)

class RenewalNotificationService:
    def __init__(self, email_service: EmailService, clickup_service: ClickUpService):
        """
        Initialize the renewal notification service.
        
        Args:
            email_service: Email service for sending notifications
            clickup_service: ClickUp service for updating tasks
        """
        self.email_service = email_service
        self.clickup_service = clickup_service
        logger.info("Renewal notification service initialized")
    
    def send_renewal_notifications(self, lease_data: Dict[str, Any], task_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Send renewal notifications to tenant and owner, and update ClickUp task.
        
        Args:
            lease_data: Dictionary containing lease information
            task_id: ClickUp task ID (optional)
            
        Returns:
            Dict[str, Any]: Result of the notification process
        """
        result = {
            "tenant_email_sent": False,
            "owner_email_sent": False,
            "clickup_updated": False,
            "task_id": task_id
        }
        
        try:
            # Send tenant notification
            tenant_email_sent = self.email_service.send_tenant_renewal_notification(lease_data)
            result["tenant_email_sent"] = tenant_email_sent
            
            # Send owner notification
            owner_email_sent = self.email_service.send_owner_renewal_notification(lease_data)
            result["owner_email_sent"] = owner_email_sent
            
            # Create or update ClickUp task
            if not task_id:
                task_id = self.clickup_service.create_lease_renewal_task(lease_data)
                result["task_id"] = task_id
            
            # Update ClickUp task with notification status
            if task_id:
                self._update_clickup_task_status(task_id, tenant_email_sent, owner_email_sent)
                result["clickup_updated"] = True
            
            logger.info(f"Renewal notifications sent for lease {lease_data.get('id')}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to send renewal notifications: {str(e)}")
            return result
    
    def send_batch_renewal_notifications(self, leases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Send renewal notifications for multiple leases.
        
        Args:
            leases: List of dictionaries containing lease information
            
        Returns:
            List[Dict[str, Any]]: Results of the notification processes
        """
        results = []
        
        for lease_data in leases:
            try:
                # Get or create ClickUp task
                task_id = self.clickup_service.find_existing_task(lease_data)
                
                # Send notifications
                result = self.send_renewal_notifications(lease_data, task_id)
                
                # Add lease ID to result
                result["lease_id"] = lease_data.get("id", "")
                results.append(result)
                
            except Exception as e:
                logger.error(f"Failed to process lease {lease_data.get('id')}: {str(e)}")
                results.append({
                    "lease_id": lease_data.get("id", ""),
                    "tenant_email_sent": False,
                    "owner_email_sent": False,
                    "clickup_updated": False,
                    "error": str(e)
                })
        
        return results
    
    def _update_clickup_task_status(self, task_id: str, tenant_email_sent: bool, owner_email_sent: bool) -> None:
        """
        Update ClickUp task with notification status.
        
        Args:
            task_id: ClickUp task ID
            tenant_email_sent: Whether tenant email was sent successfully
            owner_email_sent: Whether owner email was sent successfully
        """
        try:
            # Get current task data
            task_data = self.clickup_service.get_task(task_id)
            if not task_data:
                logger.error(f"Failed to get task data for task ID: {task_id}")
                return
            
            # Update description with notification status
            description = task_data.get("description", "")
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            status_update = f"""
            
            --- Notification Status (Updated: {timestamp}) ---
            Tenant Email Sent: {"✅" if tenant_email_sent else "❌"}
            Owner Email Sent: {"✅" if owner_email_sent else "❌"}
            """
            
            # Append status update to description
            if "--- Notification Status" in description:
                # Replace existing status section
                description_parts = description.split("--- Notification Status")
                description = description_parts[0] + status_update
            else:
                # Append new status section
                description += status_update
            
            # Update task
            self.clickup_service.update_task_description(task_id, description)
            
            # Update task status if both emails were sent
            if tenant_email_sent and owner_email_sent:
                self.clickup_service.update_task_status(task_id, "Notifications Sent")
            
            logger.info(f"Updated ClickUp task {task_id} with notification status")
            
        except Exception as e:
            logger.error(f"Failed to update ClickUp task status: {str(e)}") 