"""Pydantic (v2) request and response models."""
from datetime import datetime
from typing import Annotated, List, Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

# ---- Allowed values -------------------------------------------------------
Category = Literal["Technical", "Billing", "General"]
Priority = Literal["Low", "Medium", "High"]
Status = Literal["Open", "In Progress", "Resolved", "Closed"]

MIN_PASSWORD_LENGTH = 8

# Whitespace is stripped first, then the "not empty" rule is applied, so a value
# such as "   " is rejected.
NameStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TitleStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
DescriptionStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


# ===========================================================================
# REQUEST MODELS
# ===========================================================================
class UserRegister(BaseModel):
    """POST /register. 'extra=forbid' means a client sending e.g. {"role": "admin"}
    is rejected with HTTP 422 - public registration can never choose a role."""

    model_config = ConfigDict(extra="forbid")

    name: NameStr
    email: EmailStr
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password must be at most 72 bytes long")
        return value


class UserLogin(BaseModel):
    """POST /login."""

    email: EmailStr
    password: str = Field(min_length=1)


class TicketCreate(BaseModel):
    """POST /tickets. user_id is NOT a field: ownership comes from the session.
    Any user_id sent by the client is ignored."""

    title: TitleStr
    description: DescriptionStr
    category: Category
    priority: Priority


class TicketUpdate(BaseModel):
    """PUT /tickets/{id} - complete update of the editable fields."""

    title: TitleStr
    description: DescriptionStr
    category: Category
    priority: Priority


class TicketPatch(BaseModel):
    """PATCH /tickets/{id} - send only the field(s) to change."""

    title: Optional[TitleStr] = None
    description: Optional[DescriptionStr] = None
    category: Optional[Category] = None
    priority: Optional[Priority] = None

    @model_validator(mode="after")
    def at_least_one_valid_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class AdminTicketPatch(BaseModel):
    """PATCH /admin/tickets/{id} - administrator may change status and/or priority."""

    status: Optional[Status] = None
    priority: Optional[Priority] = None

    @model_validator(mode="after")
    def at_least_one_valid_field(self):
        if not self.model_fields_set:
            raise ValueError("Provide status and/or priority")
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


# ===========================================================================
# RESPONSE MODELS
# ===========================================================================
class UserResponse(BaseModel):
    """Never contains the password or the password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool


class TicketResponse(BaseModel):
    # from_attributes=True lets Pydantic v2 serialize SQLAlchemy objects
    # (the v2 replacement for Pydantic v1's orm_mode = True).
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: str
    priority: str
    status: str
    user_id: int
    created_at: datetime
    updated_at: datetime


class AdminTicketResponse(TicketResponse):
    """Ticket plus the information of the user who owns it."""

    user: UserResponse


class MessageResponse(BaseModel):
    message: str


class RegisterResponse(BaseModel):
    message: str
    user: UserResponse


class LoginResponse(BaseModel):
    message: str
    user: UserResponse


class DashboardResponse(BaseModel):
    message: str
    user_id: int
    user_name: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    recent_tickets: List[TicketResponse]


class AdminDashboardResponse(BaseModel):
    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
