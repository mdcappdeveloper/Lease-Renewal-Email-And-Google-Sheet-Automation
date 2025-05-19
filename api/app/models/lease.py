from pydantic import BaseModel, Field, validator
from datetime import date
from typing import Optional, Union, Any

class Lease(BaseModel):
    """
    Model representing a property lease.
    
    This model maps directly to the columns in the Excel file.
    Fields are validated to handle various input types from Excel.
    """
    id: str
    Property: str
    Unit: Optional[Union[str, int]] = None
    Tenant: str
    Rent: Union[float, str]
    LeaseStart: date
    LeaseEnd: date
    RenewalEmailSent: Optional[str] = ""
    Renewing: Optional[str] = ""
    MovedOut: Optional[str] = ""
    LeaseSent: Optional[str] = ""
    LeaseSigned: Optional[str] = ""
    MoveOutChecklistSent: Optional[str] = ""
    SecurityDepositEmailSent: Optional[str] = ""
    Notes: Optional[Any] = None
    RenewalEmailSentOwner: Optional[Any] = None
    NewRentAmount: Union[float, str]
    OwnerLandlord: Optional[str] = None
    TenantEmail: Optional[str] = None
    OwnerEmail: Optional[str] = None
    
    @validator('Unit', pre=True)
    def validate_unit(cls, v):
        if v is None:
            return None
        return str(v)
    
    @validator('Notes', 'RenewalEmailSentOwner', pre=True)
    def validate_string_fields(cls, v):
        import math
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return None
        return str(v) if v is not None else None
    
    class Config:
        from_attributes = True  # For Pydantic v2 (replaces orm_mode)
