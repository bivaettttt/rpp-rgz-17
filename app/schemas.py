from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

Role = Literal['author', 'editor', 'proofreader', 'lawyer', 'system']
Status = Literal['draft', 'on_review', 'revision', 'checking', 'ready', 'published', 'rejected', 'expired']
ReviewResult = Literal['approved', 'rejected']
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
ArticleText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ArticleCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: ShortText
    text: ArticleText
    author_name: ShortText


class ArticleResponse(ArticleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    number: str
    status: Status
    created_at: datetime
    updated_at: datetime
    proofreading_result: ReviewResult | None
    legal_result: ReviewResult | None


class ArticleList(BaseModel):
    items: list[ArticleResponse]
    total: int


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    comment: str | None = None
    title: ShortText | None = None
    text: ArticleText | None = None
    proofreading_result: ReviewResult | None = None
    legal_result: ReviewResult | None = None


class HistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    article_id: UUID
    action: str
    from_status: Status | None
    to_status: Status
    actor_role: Role
    actor: str
    comment: str | None
    occurred_at: datetime


class HealthResponse(BaseModel):
    status: str
    db: str
