from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator
)


# ==========================================
# ENUMS
# ==========================================

class TicketCategory(str, Enum):
    Technical = "Technical"
    Billing = "Billing"
    General = "General"


class TicketPriority(str, Enum):
    Low = "Low"
    Medium = "Medium"
    High = "High"


class TicketStatus(str, Enum):
    Open = "Open"
    InProgress = "In Progress"
    Resolved = "Resolved"
    Closed = "Closed"


# ==========================================
# USER REGISTRATION
# ==========================================

class UserRegister(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Name cannot be empty")

        return value


# ==========================================
# USER LOGIN
# ==========================================

class UserLogin(BaseModel):

    email: EmailStr
    password: str


# ==========================================
# USER RESPONSE
# ==========================================

class UserResponse(BaseModel):

    id: int
    name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# TICKET BASE
# ==========================================

class TicketBase(BaseModel):

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    category: TicketCategory
    priority: TicketPriority

    @field_validator("title", "description")
    @classmethod
    def validate_text(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value


# ==========================================
# CREATE TICKET
# ==========================================

class TicketCreate(TicketBase):

    model_config = ConfigDict(extra="forbid")


# ==========================================
# COMPLETE UPDATE USING PUT
# ==========================================

class TicketUpdate(TicketBase):

    model_config = ConfigDict(extra="forbid")


# ==========================================
# PARTIAL UPDATE USING PATCH
# ==========================================

class TicketPatch(BaseModel):

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=200
    )

    description: Optional[str] = Field(
        default=None,
        min_length=1
    )

    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None

    @field_validator("title", "description")
    @classmethod
    def validate_optional_text(cls, value):

        if value is not None:

            value = value.strip()

            if not value:
                raise ValueError("Field cannot be empty")

        return value


# ==========================================
# ADMIN TICKET UPDATE
# ==========================================

class AdminTicketPatch(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None


# ==========================================
# TICKET RESPONSE
# ==========================================

class TicketResponse(BaseModel):

    id: int
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# ADMIN TICKET RESPONSE
# ==========================================

class AdminTicketResponse(TicketResponse):

    owner: UserResponse


# ==========================================
# USER DASHBOARD RESPONSE
# ==========================================

class UserDashboardResponse(BaseModel):

    welcome_message: str
    user_id: int
    user_name: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    recent_tickets: List[TicketResponse]


# ==========================================
# ADMIN DASHBOARD RESPONSE
# ==========================================

class AdminDashboardResponse(BaseModel):

    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int


# ==========================================
# SUCCESS MESSAGE RESPONSE
# ==========================================

class MessageResponse(BaseModel):

    message: str