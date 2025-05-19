import logging
import requests
from typing import Dict, Any, Optional, List
import os
from datetime import datetime, timedelta, date
import json

from app.core.config import settings

logger = logging.getLogger(__name__)


# Custom JSON encoder to handle date objects
class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (date, datetime)):
            return obj.isoformat()
        return super(DateTimeEncoder, self).default(obj)


class ClickUpService:
    def __init__(self):
        self.api_key = os.getenv("CLICKUP_API_KEY", "pk_82348024_48IPYMXJ0CW3AC60B9DELZHR10OQPT3H")
        self.list_id = os.getenv("CLICKUP_LIST_ID", "901408260090")
        self.base_url = "https://api.clickup.com/api/v2"
        self.headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json"
        }
        logger.info(f"ClickUp service initialized with list ID: {self.list_id}")
        
        # Get custom field IDs
        self.custom_fields = self.get_custom_fields()
        
    def get_custom_fields(self) -> Dict[str, str]:
        """
        Get custom field IDs from the list.
        
        Returns:
            Dict[str, str]: Dictionary mapping field names to IDs
        """
        try:
            url = f"{self.base_url}/list/{self.list_id}/field"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            fields_data = response.json()
            fields = {}
            
            # Log all available fields for debugging
            logger.debug(f"Available custom fields: {json.dumps(fields_data, indent=2)}")
            
            for field in fields_data.get("fields", []):
                field_name = field.get("name")
                field_id = field.get("id")
                fields[field_name] = field_id
                logger.info(f"Found custom field: {field_name} (ID: {field_id})")
            
            return fields
        except Exception as e:
            logger.error(f"Failed to get custom fields: {str(e)}")
            return {}
        
    def create_lease_renewal_task(self, lease_data: Dict[str, Any], overwrite: bool = False) -> Optional[str]:
        """
        Create a lease renewal task in ClickUp.
        
        Args:
            lease_data: Dictionary containing lease information
            overwrite: If True, update existing task instead of skipping
            
        Returns:
            str: Task ID if successful, None otherwise
        """
        try:
            # First check if a task already exists for this lease
            existing_task_id = self.find_existing_task(lease_data)
            
            # If task exists and overwrite is True, update the existing task
            if existing_task_id and overwrite:
                logger.info(f"Updating existing task for lease {lease_data.get('id')}: {existing_task_id}")
                return self.update_lease_renewal_task(existing_task_id, lease_data)
            # If task exists and overwrite is False, return the existing task ID
            elif existing_task_id:
                logger.info(f"Task already exists for lease {lease_data.get('id')}: {existing_task_id}")
                return existing_task_id
            
            # Prepare task data
            property_name = lease_data.get("Property", "")
            unit = lease_data.get("Unit", "")
            tenant_name = lease_data.get("Tenant", "")
            
            # Format task name
            if unit:
                task_name = f"Lease Renewal: {property_name} Unit {unit} - {tenant_name}"
            else:
                task_name = f"Lease Renewal: {property_name} - {tenant_name}"
            
            # Add lease ID and end date to task name for column visibility
            lease_id = lease_data.get("id", "")
            
            # Convert lease end date to string if it's a date object
            lease_end = lease_data.get("LeaseEnd", "")
            if isinstance(lease_end, (date, datetime)):
                lease_end_str = lease_end.strftime("%Y-%m-%d")
            else:
                lease_end_str = str(lease_end)
            
            task_name = f"[ID:{lease_id}] {task_name} (End: {lease_end_str})"
            
            # Format task description
            description = f"""
            Lease Renewal Task
            
            Property: {property_name}
            Unit: {unit}
            Tenant: {tenant_name}
            Lease End Date: {lease_end_str}
            Current Rent: ${lease_data.get("Rent", 0)}
            Owner/Landlord: {lease_data.get("OwnerLandlord", "")}
            
            Notes: {lease_data.get("Notes", "")}
            
            Lease ID: {lease_data.get("id", "")}
            """
            
            # Convert lease end date to timestamp for due date if it's a date object
            due_date = None
            if isinstance(lease_end, (date, datetime)):
                # Convert to milliseconds timestamp for ClickUp
                if isinstance(lease_end, date):
                    # Convert date to datetime
                    dt = datetime.combine(lease_end, datetime.min.time())
                else:
                    dt = lease_end
                due_date = int(dt.timestamp() * 1000)
            
            # Create task payload
            task_data = {
                "name": task_name,
                "description": description,
                "status": "to do",
                "priority": 3,  # High priority
                "due_date": due_date,  # Use lease end date as due date
                "tags": ["Lease Renewal"],
            }
            
            # Make API request to create task
            url = f"{self.base_url}/list/{self.list_id}/task"
            
            logger.info(f"Creating task in ClickUp: {task_name}")
            logger.debug(f"Task data: {task_data}")
            logger.debug(f"API URL: {url}")
            logger.debug(f"Using list ID: {self.list_id}")
            
            # Actually create the task - use json.dumps with custom encoder
            response = requests.post(
                url, 
                headers=self.headers, 
                data=json.dumps(task_data, cls=DateTimeEncoder)
            )
            
            # Log the response for debugging
            logger.debug(f"ClickUp API response status: {response.status_code}")
            logger.debug(f"ClickUp API response: {response.text}")
            
            response.raise_for_status()
            
            # Extract task ID from response
            response_data = response.json()
            task_id = response_data.get("id")
            
            logger.info(f"Successfully created task in ClickUp with ID: {task_id}")
            return task_id
            
        except Exception as e:
            logger.error(f"Failed to create ClickUp task: {str(e)}")
            return None
    
    def update_lease_renewal_task(self, task_id: str, lease_data: Dict[str, Any]) -> Optional[str]:
        """
        Update an existing lease renewal task in ClickUp.
        
        Args:
            task_id: ID of the task to update
            lease_data: Dictionary containing lease information
            
        Returns:
            str: Task ID if successful, None otherwise
        """
        try:
            # Prepare task data
            property_name = lease_data.get("Property", "")
            unit = lease_data.get("Unit", "")
            tenant_name = lease_data.get("Tenant", "")
            
            # Format task name
            if unit:
                task_name = f"Lease Renewal: {property_name} Unit {unit} - {tenant_name}"
            else:
                task_name = f"Lease Renewal: {property_name} - {tenant_name}"
            
            # Add lease ID and end date to task name for column visibility
            lease_id = lease_data.get("id", "")
            
            # Convert lease end date to string if it's a date object
            lease_end = lease_data.get("LeaseEnd", "")
            if isinstance(lease_end, (date, datetime)):
                lease_end_str = lease_end.strftime("%Y-%m-%d")
            else:
                lease_end_str = str(lease_end)
                
            task_name = f"[ID:{lease_id}] {task_name} (End: {lease_end_str})"
            
            # Format task description
            description = f"""
            Lease Renewal Task
            
            Property: {property_name}
            Unit: {unit}
            Tenant: {tenant_name}
            Lease End Date: {lease_end_str}
            Current Rent: ${lease_data.get("Rent", 0)}
            Owner/Landlord: {lease_data.get("OwnerLandlord", "")}
            
            Notes: {lease_data.get("Notes", "")}
            
            Lease ID: {lease_data.get("id", "")}
            """
            
            # Convert lease end date to timestamp for due date if it's a date object
            due_date = None
            if isinstance(lease_end, (date, datetime)):
                # Convert to milliseconds timestamp for ClickUp
                if isinstance(lease_end, date):
                    # Convert date to datetime
                    dt = datetime.combine(lease_end, datetime.min.time())
                else:
                    dt = lease_end
                due_date = int(dt.timestamp() * 1000)
            
            # Create task payload for update
            task_data = {
                "name": task_name,
                "description": description,
                "priority": 3,  # High priority
                "due_date": due_date,  # Use lease end date as due date
            }
            
            # Make API request to update task
            url = f"{self.base_url}/task/{task_id}"
            
            logger.info(f"Updating task in ClickUp: {task_name}")
            logger.debug(f"Task data: {task_data}")
            
            # Actually update the task - use json.dumps with custom encoder
            response = requests.put(
                url, 
                headers=self.headers, 
                data=json.dumps(task_data, cls=DateTimeEncoder)
            )
            
            # Log the response for debugging
            logger.debug(f"ClickUp API response status: {response.status_code}")
            logger.debug(f"ClickUp API response: {response.text}")
            
            response.raise_for_status()
            
            logger.info(f"Successfully updated task in ClickUp with ID: {task_id}")
            return task_id
            
        except Exception as e:
            logger.error(f"Failed to update ClickUp task: {str(e)}")
            return None
    
    def find_existing_task(self, lease_data: Dict[str, Any]) -> Optional[str]:
        """
        Check if a task already exists for the given lease.
        
        Args:
            lease_data: Dictionary containing lease information
            
        Returns:
            str: Task ID if found, None otherwise
        """
        try:
            lease_id = lease_data.get("id", "")
            property_name = lease_data.get("Property", "")
            
            # For now, we'll just search by name pattern
            # In a real implementation, you might use custom fields
            
            # Construct search query
            search_term = f"Lease Renewal: {property_name}"
            
            # API endpoint for searching tasks
            url = f"{self.base_url}/list/{self.list_id}/task"
            params = {
                "subtasks": True,
                "include_closed": True
            }
            
            logger.info(f"Checking for existing tasks for property: {property_name}")
            
            # Make API request to get tasks
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            
            # Parse response
            tasks = response.json().get("tasks", [])
            
            # Look for matching tasks
            for task in tasks:
                task_name = task.get("name", "")
                if search_term in task_name:
                    logger.info(f"Found existing task: {task_name} (ID: {task.get('id')})")
                    return task.get("id")
            
            logger.info(f"No existing task found for property: {property_name}")
            return None
            
        except Exception as e:
            logger.error(f"Failed to check for existing task: {str(e)}")
            return None

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a task by ID.
        
        Args:
            task_id: ClickUp task ID
            
        Returns:
            Dict[str, Any]: Task data if found, None otherwise
        """
        try:
            url = f"{self.base_url}/task/{task_id}"
            
            logger.info(f"Getting task from ClickUp: {task_id}")
            
            # Make API request
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            # Parse response
            task_data = response.json()
            
            logger.info(f"Successfully retrieved task from ClickUp: {task_id}")
            return task_data
            
        except Exception as e:
            logger.error(f"Failed to get task from ClickUp: {str(e)}")
            return None

    def update_task_description(self, task_id: str, description: str) -> bool:
        """
        Update a task's description.
        
        Args:
            task_id: ClickUp task ID
            description: New task description
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            url = f"{self.base_url}/task/{task_id}"
            
            # Create payload
            payload = {
                "description": description
            }
            
            logger.info(f"Updating task description in ClickUp: {task_id}")
            
            # Make API request
            response = requests.put(
                url, 
                headers=self.headers, 
                data=json.dumps(payload, cls=DateTimeEncoder)
            )
            response.raise_for_status()
            
            logger.info(f"Successfully updated task description in ClickUp: {task_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update task description in ClickUp: {str(e)}")
            return False 