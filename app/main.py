from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import Review

app = FastAPI(
    title="Книга отзывов",
    description="Внутренний сервис кофейни: гости оставляют отзывы о точках.",
    version="1.0.0",
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbDep = Annotated[Session, Depends(get_db)]


class ReviewCreate(BaseModel):
    author: str = Field(min_length=1, max_length=100, description="Имя гостя")
    text: str = Field(min_length=1, description="Текст отзыва")
    rating: int | None = Field(default=None, ge=1, le=5, description="Оценка от 1 до 5")


class ReviewRead(BaseModel):
    id: int
    author: str
    text: str
    rating: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


@app.get("/health", tags=["Сервис"], summary="Проверка здоровья")
def health(db: DbDep):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post(
    "/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Отзывы"],
    summary="Оставить отзыв",
)
def create_review(data: ReviewCreate, db: DbDep):
    review = Review(
        author=data.author,
        text=data.text,
        rating=data.rating,
        created_at=datetime.now(),
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@app.get("/reviews", response_model=list[ReviewRead], tags=["Отзывы"], summary="Список отзывов")
def list_reviews(db: DbDep):
    return db.execute(select(Review).order_by(Review.id)).scalars().all()
