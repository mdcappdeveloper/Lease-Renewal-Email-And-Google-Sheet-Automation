import logging
from typing import List, Optional
from datetime import datetime, date
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from functools import lru_cache
import time

from app.models.lease import Lease
from app.core.config import settings

logger = logging.getLogger(__name__)

class DataService:
    def __init__(self):
        """Initialize the data service with Google Sheets configuration using gspread."""
        # Define the scope
        scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/spreadsheets.readonly',
            'https://www.googleapis.com/auth/drive.readonly'
        ]
        
        try:
            # Authenticate using service account
            credentials = ServiceAccountCredentials.from_json_keyfile_name(
                settings.GOOGLE_CREDENTIALS_FILE, 
                scope
            )
            self.client = gspread.authorize(credentials)
            
            # Open spreadsheet by URL or key
            self.spreadsheet = self.client.open_by_key(settings.GOOGLE_SPREADSHEET_ID)
            logger.info('Successfully connected to Google Sheets')
            
            # Set up caching
            self._cache_timeout = 300  # 5 minutes cache
            self._last_fetch = 0
            self._cached_data = None
            
        except Exception as e:
            logger.error('Failed to initialize Google Sheets connection: %s', str(e))
            raise
    
    def read_lease_data(self) -> List[Lease]:
        """
        Read lease data from Google Sheets and convert to Lease objects.
        Implements caching to reduce API calls.
        
        Returns:
            List[Lease]: List of lease objects
        """
        # Check cache first
        current_time = time.time()
        if self._cached_data and (current_time - self._last_fetch) < self._cache_timeout:
            logger.info('Returning cached lease data')
            return self._cached_data

        try:
            logger.info('Starting to read lease data from Google Sheets')
            
            # Get all worksheets
            worksheets = self.spreadsheet.worksheets()
            
            # Skip the last sheet (assuming it's for configuration/notes)
            sheets_to_read = worksheets[:-1]
            logger.info('Found %d sheets to process', len(sheets_to_read))
            
            all_leases = []
            lease_counter = 1
            renewal_sent_count = 0
            moved_out_count = 0
            
            # Process each sheet
            for worksheet in sheets_to_read:
                logger.info('Processing sheet: %s', worksheet.title)
                
                try:
                    # Get all values from worksheet as dictionary
                    data = worksheet.get_all_records()
                    
                    # Convert to DataFrame for easier processing
                    df = pd.DataFrame(data)
                    logger.debug('Columns in sheet %s: %s', worksheet.title, df.columns.tolist())
                    
                    # Log the 'Renewal Email Sent' column values to diagnose issues
                    if 'Renewal Email Sent' in df.columns:
                        unique_values = df['Renewal Email Sent'].unique()
                        logger.info(f"Unique values in 'Renewal Email Sent' column: {unique_values}")
                        logger.info(f"Value types in 'Renewal Email Sent' column: {[type(v).__name__ for v in unique_values]}")
                    else:
                        logger.warning(f"'Renewal Email Sent' column not found in sheet {worksheet.title}")
                    
                    # Process each row
                    for _, row in df.iterrows():
                        try:
                            # Convert dates
                            start_date = self._parse_date(row.get('Lease start'))
                            end_date = self._parse_date(row.get('Lease end'))
                            
                            # Create lease ID
                            lease_id = f"tenant{lease_counter}"
                            lease_counter += 1
                            
                            # Log raw values for debugging
                            renewal_email_sent_raw = row.get('Renewal Email Sent', '')
                            moved_out_raw = row.get('Moved Out', '')
                            
                            # Log the raw values
                            logger.debug(f"Property: {row.get('Property', 'Unknown')}, " 
                                         f"Tenant: {row.get('Tenant', 'Unknown')}, "
                                         f"Renewal Email Sent (raw): '{renewal_email_sent_raw}', "
                                         f"Moved Out (raw): '{moved_out_raw}'")
                            
                            # Create Lease object keeping original string values
                            lease = Lease(
                                id=lease_id,
                                Property=row.get('Property', ''),
                                Unit=row.get('Unit'),
                                Tenant=row.get('Tenant', ''),
                                Rent=str(row.get('Rent', '')),
                                LeaseStart=start_date,
                                LeaseEnd=end_date,
                                RenewalEmailSent=row.get('Renewal Email Sent', ''),  # Keep as string
                                Renewing=row.get('Renewing ? ', ''),  # Keep as string
                                MovedOut=row.get('Moved Out', ''),  # Keep as string
                                LeaseSent=row.get('Lease Sent', ''),  # Keep as string
                                LeaseSigned=row.get('Lease Signed', ''),  # Keep as string
                                MoveOutChecklistSent=row.get('Move out checklist sent', ''),  # Keep as string
                                SecurityDepositEmailSent=row.get('Security Deposit Email Sent', ''),  # Keep as string
                                Notes=row.get('Notes'),
                                RenewalEmailSentOwner=row.get('Renewal Email Sent - Owner/Landlord'),
                                NewRentAmount=str(row.get('New Rent Amount', '')),
                                OwnerLandlord=row.get('Owner/Landlord'),
                                TenantEmail=row.get('Tenant Email'),
                                OwnerEmail=row.get('Owner Email')
                            )
                            all_leases.append(lease)
                            logger.info('Processed lease for tenant: %s', lease.Tenant)
                            logger.info('Lease End: %s', lease.LeaseEnd)
                            
                            if lease.RenewalEmailSent:
                                renewal_sent_count += 1
                            if lease.MovedOut:
                                moved_out_count += 1
                            
                        except Exception as e:
                            logger.error('Error processing row in sheet %s: %s', worksheet.title, str(e))
                            continue
                            
                except Exception as e:
                    logger.error('Error processing sheet %s: %s', worksheet.title, str(e))
                    continue
            
            logger.info('Successfully loaded %d leases from %d sheets', 
                       len(all_leases), len(sheets_to_read))
            
            # Update cache
            self._cached_data = all_leases
            self._last_fetch = current_time
            
            return all_leases
            
        except Exception as e:
            logger.error('Failed to read lease data from Google Sheets: %s', str(e))
            return []
    
    def _parse_date(self, date_value) -> date:
        """Parse date from various formats."""
        if isinstance(date_value, datetime) or isinstance(date_value, date):
            return date_value.date() if isinstance(date_value, datetime) else date_value
        
        if isinstance(date_value, str):
            try:
                return datetime.strptime(date_value, "%Y-%m-%d").date()
            except ValueError:
                try:
                    return datetime.strptime(date_value, "%m/%d/%Y").date()
                except ValueError:
                    logger.error('Could not parse date: %s', date_value)
        
        logger.warning('Using today\'s date as fallback for unparseable date: %s', date_value)
        return date.today()

    def update_lease_field(self, property_name: str, unit: str, tenant_name: str, field_name: str, new_value: str) -> bool:
        """
        Update a specific field for a lease in the Google Sheet.
        
        Args:
            property_name: Property name to identify the lease
            unit: Unit number to identify the lease
            tenant_name: Tenant name to identify the lease
            field_name: Column name to update
            new_value: New value to set
            
        Returns:
            bool: True if update was successful, False otherwise
        """
        try:
            logger.info(f"Updating {field_name} to '{new_value}' for {property_name}, Unit {unit}, Tenant {tenant_name}")
            
            # Get all worksheets
            worksheets = self.spreadsheet.worksheets()
            
            # Skip the last sheet (assuming it's for configuration/notes)
            sheets_to_search = worksheets[:-1]
            
            for worksheet in sheets_to_search:
                logger.debug(f"Searching in sheet: {worksheet.title}")
                
                # Get all values from worksheet as dictionary
                data = worksheet.get_all_records()
                
                # Convert to DataFrame for easier processing
                df = pd.DataFrame(data)
                
                # Check if required columns exist
                required_cols = ['Property', 'Unit', 'Tenant', field_name]
                if not all(col in df.columns for col in required_cols):
                    logger.warning(f"Sheet {worksheet.title} missing required columns: {[col for col in required_cols if col not in df.columns]}")
                    continue
                
                # Find the matching row
                matches = df[(df['Property'] == property_name) & 
                             (df['Unit'].astype(str) == str(unit)) & 
                             (df['Tenant'] == tenant_name)]
                
                if not matches.empty:
                    # Found a match, get the row index (add 2 because of header row and 0-indexing)
                    row_idx = matches.index[0] + 2
                    
                    # Find the column index
                    col_idx = df.columns.get_loc(field_name) + 1
                    
                    # Update the cell
                    worksheet.update_cell(row_idx, col_idx, new_value)
                    logger.info(f"Successfully updated {field_name} to '{new_value}' for {property_name}, Unit {unit}")
                    
                    # Clear cache to ensure fresh data on next read
                    self._cached_data = None
                    
                    return True
            
            logger.warning(f"No matching lease found for {property_name}, Unit {unit}, Tenant {tenant_name}")
            return False
            
        except Exception as e:
            logger.exception(f"Error updating lease field: {str(e)}")
            return False 