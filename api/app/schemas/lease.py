from datetime import date
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr


class LeaseBase(BaseModel):
    property_address: str
    tenant_name: str
    tenant_email: EmailStr
    owner_name: str
    owner_email: EmailStr
    end_date: date
    monthly_rent: float


class LeaseInDB(LeaseBase):
    id: str
    property_id: str
    tenant_id: str
    tenant_phone: str
    owner_id: str
    start_date: date
    buildium_id: str

    class Config:
        orm_mode = True


class ExpiringLeaseResponse(BaseModel):
    lease_id: str
    property_address: str
    tenant_name: str
    owner_name: Optional[str] = ""
    days_until_expiry: int
    end_date: Any
    task_created: bool = False
    task_id: Optional[str] = None
    unit: Optional[str] = ""
    rent: Optional[Any] = ""
    lease_start: Optional[Any] = None
    renewal_email_sent: Optional[str] = ""
    renewing: Optional[str] = ""
    moved_out: Optional[str] = ""
    lease_sent: Optional[str] = ""
    lease_signed: Optional[str] = ""
    move_out_amount: Optional[str] = ""
    security_deposit: Optional[str] = ""
    notes: Optional[str] = ""
    renewal_email: Optional[str] = ""
    new_rent_amount: Optional[Any] = ""
    tenant_email: Optional[str] = ""
    owner_email: Optional[str] = ""
    error: Optional[str] = None


class ExpiringLeasesResponse(BaseModel):
    total_found: int
    processed: int
    leases: List[ExpiringLeaseResponse]
    
    @property
    def total(self) -> int:
        return self.total_found
