import logging
import os
import smtplib
import imaplib
import email
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, date

from app.core.config import settings
from .llm_analysis_service import LLMAnalysisService
from .lease_service import LeaseService
logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self, lease_service=None):
        """
        Initialize email service with SMTP/IMAP configuration and optional lease service.
        
        Args:
            lease_service: Optional LeaseService dependency
        """
        # Email settings
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME", "Leasing@pre215.com")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "xdlf vqrn dhlp zwyf")
        self.from_email = os.getenv("FROM_EMAIL", "leasing@pre215.com")
        self.from_name = os.getenv("FROM_NAME", "Maurice Cornelius")
        self.imap_server = "imap.gmail.com"
        
        # Test email (hardcoded)
        self.test_email = "rajeshmane711@gmail.com"
        
        self.llm_service = LLMAnalysisService()
        self.lease_service = LeaseService()
        
        logger.info("Email service initialized")

    def send_tenant_renewal_notification(self, lease_data: Dict[str, Any]) -> bool:
        """Send lease renewal notification to tenant."""
        tenant_name = lease_data.get("Tenant", "")
        tenant_email = lease_data.get("TenantEmail", "")
        property_name = lease_data.get("Property", "")
        unit = lease_data.get("Unit", "")
        lease_end = lease_data.get("LeaseEnd", "")
        
        if isinstance(lease_end, (date, datetime)):
            lease_end_str = lease_end.strftime("%B %d, %Y")
        else:
            lease_end_str = str(lease_end)
        
        if not tenant_email:
            logger.warning(f"No email found for tenant {tenant_name} at {property_name}")
            return False
        
        subject = f"Lease Renewal Notification - {property_name}"
        
        # Create email body without leading/trailing spaces
        body = f"""Hello {tenant_name},

I hope this email finds you well. Your lease at {property_name}{f', Unit {unit}' if unit else ''} is coming up for renewal on {lease_end_str}.

We've enjoyed having you as a resident and would love to know if you're planning to renew your lease. A simple reply to this email with your intentions would be greatly appreciated.

If you have any questions or would like to discuss any aspects of your renewal, please don't hesitate to reach out.

Thank you for choosing our property for your home.

Warm regards,
{self.from_name}"""
        
        return self._send_email(tenant_email, subject, body)

    def send_owner_renewal_notification(self, lease_data: Dict[str, Any]) -> bool:
        """Send lease renewal notification to owner."""
        owner_name = lease_data.get("OwnerLandlord", "")
        owner_email = lease_data.get("OwnerEmail", "")
        property_name = lease_data.get("Property", "")
        unit = lease_data.get("Unit", "")
        tenant_name = lease_data.get("Tenant", "")
        current_rent = lease_data.get("Rent", 0)
        lease_end = lease_data.get("LeaseEnd", "")
        
        if isinstance(lease_end, (date, datetime)):
            lease_end_str = lease_end.strftime("%B %d, %Y")
        else:
            lease_end_str = str(lease_end)
        
        if not owner_email:
            logger.warning(f"No email found for owner {owner_name} for {property_name}")
            return False
        
        subject = f"Lease Renewal Decision - {property_name}"
        
        # Create email body without leading/trailing spaces
        body = f"""Hello {owner_name},

I'm reaching out regarding your property at {property_name}{f', Unit {unit}' if unit else ''}.

The current lease with {tenant_name} is set to expire on {lease_end_str}. The current monthly rent is ${current_rent}.

Please let me know:
1. Would you like to renew the lease with this tenant?
2. If yes, would you like to increase the rent? By how much?

Your prompt response will help us proceed with the renewal process smoothly.

Thank you for your continued partnership.

Best regards,
{self.from_name}"""
        
        return self._send_email(owner_email, subject, body)

    async def read_responses_from_email(self, from_email: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Read and process responses from a specific email address.
        
        Args:
            from_email: Email address to read responses from
            
        Returns:
            Dict with tenant and owner responses from this email
        """
        logger.info(f"Reading responses from: {from_email}")
        try:
            # Connect to IMAP
            mail = imaplib.IMAP4_SSL(self.imap_server)
            mail.login(self.smtp_username, self.smtp_password)
            mail.select('inbox')
            
            # Search for emails from the specified email
            search_criteria = f'(FROM "{from_email}")'
            _, message_numbers = mail.search(None, search_criteria)
            
            message_count = len(message_numbers[0].split())
            logger.info(f"Found {message_count} messages from {from_email}")
            
            tenant_responses = []
            owner_responses = []
            
            for num in message_numbers[0].split():
                try:
                    logger.debug(f"Processing message number: {num}")
                    _, msg_data = mail.fetch(num, '(RFC822)')
                    email_msg = email.message_from_bytes(msg_data[0][1])
                    
                    subject = email_msg['subject']
                    logger.info(f"Processing email with subject: {subject}")
                    
                    # Only process emails with specific subject lines
                    if "Lease Renewal Notification" in subject or "Lease Renewal Decision" in subject:
                        response = self._process_email(email_msg)
                        if response:
                            # Add the source email to the response
                            response['source_email'] = from_email
                            
                            if "Lease Renewal Notification" in response['subject']:
                                logger.info(f"Found tenant response for: {response['property_ref']} from {from_email}")
                                tenant_responses.append(response)
                            elif "Lease Renewal Decision" in response['subject']:
                                logger.info(f"Found owner response for: {response['property_ref']} from {from_email}")
                                owner_responses.append(response)
                            
                            # Mark as read
                            mail.store(num, '+FLAGS', '\\Seen')
                            logger.debug(f"Marked message {num} as read")
                    else:
                        logger.debug(f"Skipping email with subject: {subject} - not a lease renewal response")
                    
                except Exception as e:
                    logger.error(f"Error processing email {num}: {str(e)}", exc_info=True)
                    continue
            
            mail.close()
            mail.logout()
            
            return {
                'tenant_responses': tenant_responses,
                'owner_responses': owner_responses
            }
            
        except Exception as e:
            logger.error(f"Error reading emails from {from_email}: {str(e)}", exc_info=True)
            return {'tenant_responses': [], 'owner_responses': []}

    async def read_all_lease_responses(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Read responses from all tenant and owner emails in the lease data.
        
        Returns:
            Dict with all tenant and owner responses
        """
        if not self.lease_service:
            logger.error("Lease service not initialized. Cannot read lease responses.")
            return {'tenant_responses': [], 'owner_responses': []}
        
        try:
            # Get data service from lease service
            data_service = getattr(self.lease_service, 'data_service', None)
            if not data_service:
                logger.error("Data service not available in lease service")
                return {'tenant_responses': [], 'owner_responses': []}
            
            # Get all lease data
            all_leases = data_service.read_lease_data()
            logger.info(f"Retrieved {len(all_leases)} leases from data service")
            
            # Extract unique tenant and owner emails
            tenant_emails = set()
            owner_emails = set()
            
            for lease in all_leases:
                # Convert lease to dict if it's not already
                lease_dict = lease if isinstance(lease, dict) else lease.dict()
                
                tenant_email = lease_dict.get('TenantEmail')
                owner_email = lease_dict.get('OwnerEmail')
                
                if tenant_email and isinstance(tenant_email, str) and '@' in tenant_email:
                    tenant_emails.add(tenant_email)
                
                if owner_email and isinstance(owner_email, str) and '@' in owner_email:
                    owner_emails.add(owner_email)
            
            logger.info(f"Found {len(tenant_emails)} unique tenant emails and {len(owner_emails)} unique owner emails")
            
            # Read responses from all emails
            all_tenant_responses = []
            all_owner_responses = []
            
            # Process tenant emails
            for email_addr in tenant_emails:
                responses = await self.read_responses_from_email(email_addr)
                all_tenant_responses.extend(responses['tenant_responses'])
                all_owner_responses.extend(responses['owner_responses'])
            
            # Process owner emails
            for email_addr in owner_emails:
                responses = await self.read_responses_from_email(email_addr)
                all_tenant_responses.extend(responses['tenant_responses'])
                all_owner_responses.extend(responses['owner_responses'])
            
            logger.info(f"Processed {len(all_tenant_responses)} tenant responses and {len(all_owner_responses)} owner responses")
            
            return {
                'tenant_responses': all_tenant_responses,
                'owner_responses': all_owner_responses
            }
            
        except Exception as e:
            logger.error(f"Error reading all lease responses: {str(e)}", exc_info=True)
            return {'tenant_responses': [], 'owner_responses': []}

    async def read_responses(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Read and process both tenant and owner responses from all lease emails.
        
        Returns:
            Dict with tenant and owner responses
        """
        logger.info("Starting to read email responses from all lease contacts")
        return await self.read_all_lease_responses()

    def _send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Send an email using SMTP."""
        try:
            msg = MIMEMultipart()
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
                
            logger.info(f"Email sent to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False

    def _process_email(self, email_msg) -> Optional[Dict[str, Any]]:
        """Process an email message and analyze its content."""
        try:
            subject = email_msg['subject']
            sender = email_msg['from']
            sender_email = self._extract_email_address(sender)
            body = self._get_email_body(email_msg)
            date_received = email.utils.parsedate_to_datetime(email_msg['date'])
            
            # Extract property reference from subject
            property_ref = subject.split('-')[1].strip() if '-' in subject else ''
            
            # Analyze response
            analysis = self._analyze_response(body)
            
            return {
                'subject': subject,
                'sender': sender,
                'sender_email': sender_email,
                'property_ref': property_ref,
                'body': body,
                'date_received': date_received,
                'analysis': analysis
            }
            
        except Exception as e:
            logger.error(f"Error processing email: {str(e)}")
            return None

    def _extract_email_address(self, sender_string: str) -> str:
        """Extract email address from a sender string like 'Name <email@example.com>'."""
        try:
            # Try to extract email from format "Name <email@example.com>"
            if '<' in sender_string and '>' in sender_string:
                start = sender_string.find('<') + 1
                end = sender_string.find('>')
                return sender_string[start:end]
            
            # If no angle brackets, look for anything that looks like an email
            import re
            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            match = re.search(email_pattern, sender_string)
            if match:
                return match.group(0)
            
            # If no email pattern found, return the original string
            return sender_string
        except Exception as e:
            logger.error(f"Error extracting email address: {str(e)}")
            return sender_string

    async def _analyze_response(self, body: str) -> Dict[str, Any]:
        """Analyze email content using LLM service."""
        return await self.llm_service.analyze_email(body)

    def _get_email_body(self, email_msg) -> str:
        """Extract email body text."""
        if email_msg.is_multipart():
            for part in email_msg.walk():
                if part.get_content_type() == "text/plain":
                    return part.get_payload(decode=True).decode()
        return email_msg.get_payload(decode=True).decode()

    async def send_pending_renewal_notifications(self, days_min: int = 60, days_max: int = 75):
        """
        Send renewal notifications to tenants with expiring leases who haven't received one yet.
        Updates the Google Sheet with 'YES' after successful notification.
        
        Args:
            days_min: Minimum days until expiry (default 60)
            days_max: Maximum days until expiry (default 75)
            
        Returns:
            Dict: Summary of sent emails
        """
        if not self.lease_service:
            logger.error("Lease service not initialized. Cannot send pending notifications.")
            return {"success": False, "error": "Lease service not initialized", "sent_count": 0}
        
        try:
            # Get data service from lease service
            data_service = getattr(self.lease_service, 'data_service', None)
            if not data_service:
                logger.error("Data service not available in lease service")
                return {"success": False, "error": "Data service not available", "sent_count": 0}
            
            # Get all lease data
            all_leases = data_service.read_lease_data()
            logger.info(f"Retrieved {len(all_leases)} leases from data service")
            
            # Find expiring leases
            expiring_leases_data = self.lease_service.find_expiring_leases(all_leases, days_min, days_max)
            logger.info(f"Found {len(expiring_leases_data)} leases expiring between {days_min} and {days_max} days")
            
            # Log the status of each expiring lease to diagnose why none are being processed
            for idx, lease in enumerate(expiring_leases_data):
                renewal_sent = lease.get('RenewalEmailSent', '')
                moved_out = lease.get('MovedOut', '')
                property_name = lease.get('Property', 'Unknown')
                tenant_name = lease.get('Tenant', 'Unknown')
                
                logger.info(f"Lease #{idx+1}: {property_name} - {tenant_name} - RenewalEmailSent: '{renewal_sent}', MovedOut: '{moved_out}'")
            
            # Filter for leases that need renewal emails - only check for RenewalEmailSent
            pending_leases = [
                lease for lease in expiring_leases_data 
                if not lease.get('RenewalEmailSent') or lease.get('RenewalEmailSent', '').upper() == 'NO'
            ]
            
            logger.info(f"Found {len(pending_leases)} expiring leases pending renewal notifications")
            
            # Additional diagnostic info if no pending leases
            if len(pending_leases) == 0 and len(expiring_leases_data) > 0:
                # Count leases with RenewalEmailSent values that aren't empty or 'NO'
                renewal_sent_count = sum(1 for lease in expiring_leases_data 
                                        if lease.get('RenewalEmailSent') and lease.get('RenewalEmailSent', '').upper() != 'NO')
                
                logger.info(f"No pending notifications because: {renewal_sent_count} already have RenewalEmailSent set")
                
                # Log unique values to help diagnose issues
                renewal_values = set(lease.get('RenewalEmailSent', '') for lease in expiring_leases_data)
                logger.info(f"Unique RenewalEmailSent values: {renewal_values}")
            
            sent_count = 0
            failed_count = 0
            owner_sent_count = 0
            updated_count = 0
            
            # Send emails for each pending lease
            for lease_data in pending_leases:
                try:
                    property_name = lease_data.get('Property', '')
                    unit = lease_data.get('Unit', '')
                    tenant_name = lease_data.get('Tenant', '')
                    
                    # Send email to tenant
                    success = self.send_tenant_renewal_notification(lease_data)
                    
                    if success:
                        sent_count += 1
                        logger.info(f"Sent renewal notification to {tenant_name} for {property_name}")
                        
                        # Update Google Sheet to mark email as sent
                        update_success = data_service.update_lease_field(
                            property_name=property_name,
                            unit=unit,
                            tenant_name=tenant_name,
                            field_name='Renewal Email Sent',
                            new_value='YES'
                        )
                        
                        if update_success:
                            updated_count += 1
                            logger.info(f"Updated Google Sheet for {property_name}, Unit {unit} - RenewalEmailSent: YES")
                        else:
                            logger.error(f"Failed to update Google Sheet for {property_name}, Unit {unit}")
                        
                        # Also send email to owner
                        owner_success = self.send_owner_renewal_notification(lease_data)
                        if owner_success:
                            owner_sent_count += 1
                            logger.info(f"Sent owner notification to {lease_data.get('OwnerLandlord')} for {property_name}")
                            
                            # Update owner notification status
                            owner_update = data_service.update_lease_field(
                                property_name=property_name,
                                unit=unit,
                                tenant_name=tenant_name,
                                field_name='Renewal Email Sent - Owner/Landlord',
                                new_value='YES'
                            )
                            
                            if not owner_update:
                                logger.error(f"Failed to update owner notification status for {property_name}, Unit {unit}")
                        else:
                            logger.error(f"Failed to send owner notification to {lease_data.get('OwnerLandlord')} for {property_name}")
                    else:
                        failed_count += 1
                        logger.error(f"Failed to send renewal notification to {tenant_name} for {property_name}")
                        
                except Exception as e:
                    failed_count += 1
                    logger.exception(f"Error sending renewal notification for {lease_data.get('Property')}: {str(e)}")
            
            return {
                "success": True,
                "tenant_notifications_sent": sent_count,
                "owner_notifications_sent": owner_sent_count,
                "failed_count": failed_count,
                "pending_count": len(pending_leases),
                "total_expiring": len(expiring_leases_data),
                "spreadsheet_updates": updated_count,
                "days_range": f"{days_min}-{days_max}"
            }
            
        except Exception as e:
            logger.exception(f"Error in send_pending_renewal_notifications: {str(e)}")
            return {"success": False, "error": str(e), "sent_count": 0}

    async def process_lease_renewal_responses(self) -> Dict[str, Any]:
        """
        Process all lease renewal responses and return analysis results.
        
        Returns:
            Dict with analysis results
        """
        try:
            # Read all responses
            all_responses = await self.read_all_lease_responses()
            
            tenant_responses = all_responses.get('tenant_responses', [])
            owner_responses = all_responses.get('owner_responses', [])
            
            logger.info(f"Processing {len(tenant_responses)} tenant responses and {len(owner_responses)} owner responses")
            
            # Process tenant responses
            tenant_analyses = []
            tenant_needs_review = 0
            
            for response in tenant_responses:
                analysis = response.get('analysis', {})
                
                # Extract key information
                wants_to_renew = analysis.get('intent') == 'renew'
                is_clear = not analysis.get('needs_clarification', False)
                
                # Extract rent increase if available
                rent_increase = None
                if wants_to_renew and 'rent_details' in analysis:
                    rent_increase = analysis['rent_details'].get('increase_amount', None)
                
                # Check if needs clarification
                needs_clarification = analysis.get('needs_clarification', False)
                if needs_clarification:
                    tenant_needs_review += 1
                
                # Add to analyses
                tenant_analyses.append({
                    'wants_to_renew': wants_to_renew,
                    'is_clear': is_clear,
                    'rent_increase': rent_increase,
                    'original_text': response.get('body', ''),
                    'analysis': analysis,
                    'needs_clarification': needs_clarification,
                    'sender_email': response.get('source_email', response.get('sender_email', ''))
                })
            
            # Process owner responses
            owner_analyses = []
            owner_needs_review = 0
            
            for response in owner_responses:
                analysis = response.get('analysis', {})
                
                # Extract key information
                wants_to_renew = analysis.get('intent') == 'renew'
                is_clear = not analysis.get('needs_clarification', False)
                
                # Extract rent increase if available
                rent_increase = None
                if wants_to_renew and 'rent_details' in analysis:
                    rent_increase = analysis['rent_details'].get('increase_amount', None)
                
                # Check if needs clarification
                needs_clarification = analysis.get('needs_clarification', False)
                if needs_clarification:
                    owner_needs_review += 1
                
                # Add to analyses
                owner_analyses.append({
                    'wants_to_renew': wants_to_renew,
                    'is_clear': is_clear,
                    'rent_increase': rent_increase,
                    'original_text': response.get('body', ''),
                    'analysis': analysis,
                    'needs_clarification': needs_clarification,
                    'sender_email': response.get('source_email', response.get('sender_email', ''))
                })
            
            # Prepare results
            results = {
                'tenant': {
                    'processed': len(tenant_responses),
                    'needs_review': tenant_needs_review,
                    'total_responses': len(tenant_responses)
                },
                'owner': {
                    'processed': len(owner_responses),
                    'needs_review': owner_needs_review,
                    'total_responses': len(owner_responses)
                }
            }
            
            return {
                'status': 'success',
                'results': results,
                'detailed_analyses': {
                    'tenant': tenant_analyses,
                    'owner': owner_analyses
                }
            }
            
        except Exception as e:
            logger.error(f"Error processing lease renewal responses: {str(e)}", exc_info=True)
            return {
                'status': 'error',
                'message': f"Error processing responses: {str(e)}",
                'detailed_analyses': {
                    'tenant': [],
                    'owner': []
                }
            } 