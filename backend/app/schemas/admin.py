"""Admin payload schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class PageOut(BaseModel):
    total: int
    page: int
    limit: int


class AdminUserRow(BaseModel):
    id: int
    email: str
    username: str
    role: str
    is_active: bool
    created_at: datetime
    project_count: int


class AdminUserList(BaseModel):
    items: List[AdminUserRow]
    page: PageOut


class AdminProjectRow(BaseModel):
    id: int
    title: str
    owner_id: int
    owner_username: Optional[str]
    status: str
    created_at: datetime


class AdminProjectList(BaseModel):
    items: List[AdminProjectRow]
    page: PageOut


class AdminRenderRow(BaseModel):
    id: int
    project_id: int
    status: str
    progress: int
    preset: str
    created_at: datetime
    finished_at: Optional[datetime]


class AdminRenderList(BaseModel):
    items: List[AdminRenderRow]
    page: PageOut


class AdminLogRow(BaseModel):
    id: int
    request_id: Optional[str]
    level: str
    source: str
    message: str
    created_at: datetime


class AdminLogList(BaseModel):
    items: List[AdminLogRow]
    page: PageOut


class AdminPaymentRow(BaseModel):
    id: int
    user_id: int
    plan: str
    amount_cents: int
    currency: str
    status: str
    created_at: datetime


class AdminPaymentList(BaseModel):
    items: List[AdminPaymentRow]
    page: PageOut


class SlowApiRow(BaseModel):
    path: str
    method: str
    avg_ms: float
    max_ms: int
    count: int


class SlowApiList(BaseModel):
    items: List[SlowApiRow]
