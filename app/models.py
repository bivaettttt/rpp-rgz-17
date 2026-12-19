from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Sequence, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

STATUSES = ('draft', 'on_review', 'revision', 'checking', 'ready', 'published', 'rejected', 'expired')
number_seq = Sequence('article_number_seq', metadata=Base.metadata)


class Article(Base):
    __tablename__ = 'articles'
    __table_args__ = (
        CheckConstraint(f'status IN {STATUSES}', name='article_status_check'),
        CheckConstraint("proofreading_result IN ('approved', 'rejected')", name='proofreading_check'),
        CheckConstraint("legal_result IN ('approved', 'rejected')", name='legal_check'),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    number: Mapped[str] = mapped_column(String(30), unique=True)
    status: Mapped[str] = mapped_column(String(20), index=True, default='draft')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    title: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    author_name: Mapped[str] = mapped_column(String(200))
    proofreading_result: Mapped[str | None] = mapped_column(String(20))
    legal_result: Mapped[str | None] = mapped_column(String(20))


class ArticleHistory(Base):
    __tablename__ = 'article_history'

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[UUID] = mapped_column(ForeignKey('articles.id'), index=True)
    action: Mapped[str] = mapped_column(String(40))
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    actor_role: Mapped[str] = mapped_column(String(20))
    actor: Mapped[str] = mapped_column(String(200))
    comment: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
