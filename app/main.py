from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import get_db
from app.models import Article, ArticleHistory, number_seq
from app.schemas import (
    ActionRequest, ArticleCreate, ArticleList, ArticleResponse, HealthResponse,
    HistoryResponse, Role, ShortText, Status,
)
from app.states import STATES

app = FastAPI(title='Редакция онлайн-издания')
DB = Annotated[Session, Depends(get_db)]
ActorRole = Annotated[Role, Header(alias='X-Role')]
ActorName = Annotated[ShortText, Header(alias='X-Actor')]
ERRORS = {403: 'forbidden', 404: 'not_found', 409: 'invalid_action', 422: 'validation_error', 503: 'db_unavailable'}


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={
        'error': ERRORS.get(exc.status_code, 'http_error'), 'detail': str(exc.detail),
    })


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    detail = '; '.join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
    return JSONResponse(status_code=422, content={'error': 'validation_error', 'detail': detail})


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse(status_code=503, content={'error': 'db_unavailable', 'detail': 'Ошибка БД'})


def find_article(db, article_id, lock=False):
    query = select(Article).where(Article.id == article_id)
    if lock:
        query = query.with_for_update()
    article = db.scalar(query)
    if article is None:
        raise HTTPException(404, 'Статья не найдена')
    return article


def add_history(db, article, action, previous, role, actor, comment=None):
    db.add(ArticleHistory(article_id=article.id, action=action, from_status=previous,
                          to_status=article.status, actor_role=role, actor=actor, comment=comment))


@app.post('/api/v1/articles', response_model=ArticleResponse, status_code=201)
def create_article(data: ArticleCreate, db: DB, role: ActorRole, actor: ActorName):
    if role != 'author':
        raise HTTPException(403, 'Статью создаёт автор')
    number = db.scalar(select(number_seq.next_value()))
    article = Article(**data.model_dump(), number=f'ART-{number:06d}', status='draft')
    db.add(article)
    db.flush()
    add_history(db, article, 'create', None, role, actor)
    db.commit()
    db.refresh(article)
    return article


@app.get('/api/v1/articles', response_model=ArticleList)
def list_articles(db: DB, status: Annotated[list[Status] | None, Query()] = None,
                  created_from: datetime | None = None, created_to: datetime | None = None,
                  author_name: str | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 20,
                  offset: Annotated[int, Query(ge=0)] = 0):
    filters = []
    if status:
        filters.append(Article.status.in_(status))
    if created_from:
        filters.append(Article.created_at >= created_from)
    if created_to:
        filters.append(Article.created_at <= created_to)
    if author_name:
        filters.append(Article.author_name == author_name)
    total = db.scalar(select(func.count()).select_from(Article).where(*filters))
    items = db.scalars(select(Article).where(*filters).order_by(Article.created_at.desc(), Article.id)
                       .limit(limit).offset(offset)).all()
    return {'items': items, 'total': total}


@app.get('/api/v1/articles/{id}', response_model=ArticleResponse)
def get_article(id: UUID, db: DB):
    return find_article(db, id)


@app.get('/api/v1/articles/{id}/actions', response_model=list[str])
def get_actions(id: UUID, db: DB, role: ActorRole):
    article = find_article(db, id)
    state = STATES[article.status]()
    return [action for action, allowed_role in state.actions.items() if allowed_role == role]


@app.post('/api/v1/articles/{id}/actions/{action}', response_model=ArticleResponse)
def execute_action(id: UUID, action: str, data: ActionRequest, db: DB, role: ActorRole, actor: ActorName):
    article = find_article(db, id, lock=True)
    previous = article.status
    allowed_fields = {'submit': {'title', 'text'}, 'proofread': {'proofreading_result'},
                      'legal_check': {'legal_result'}}
    state = STATES[previous]()
    state.check_action(action, role)
    if data.model_fields_set - {'comment'} - allowed_fields.get(action, set()):
        raise HTTPException(422, 'Поля не относятся к данному действию')
    state.execute(article, action, data)
    article.updated_at = datetime.now(timezone.utc)
    add_history(db, article, action, previous, role, actor, data.comment)
    db.commit()
    db.refresh(article)
    return article


@app.get('/api/v1/articles/{id}/history', response_model=list[HistoryResponse])
def get_history(id: UUID, db: DB):
    find_article(db, id)
    return db.scalars(select(ArticleHistory).where(ArticleHistory.article_id == id)
                      .order_by(ArticleHistory.id)).all()


@app.get('/health', response_model=HealthResponse)
def health(db: DB):
    db.execute(text('SELECT 1'))
    return {'status': 'ok', 'db': 'ok'}
