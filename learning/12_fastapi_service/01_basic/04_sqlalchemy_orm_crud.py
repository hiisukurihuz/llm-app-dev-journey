"""01 · SQLAlchemy ORM + Pydantic v2 用户管理 CRUD（默认内存 SQLite，支持 .env 切 MySQL）

启动：
    cd learning/12_fastapi_service/01_basic
    uvicorn 04_sqlalchemy_orm_crud:app --reload
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Iterator, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

REPO_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(REPO_ROOT / ".env")


def _build_engine():
    # 默认使用内存 SQLite，保证零外部数据库环境亦可跑通；在 .env 配置 DATABASE_URL 即可切换 MySQL
    db_url = os.getenv("DATABASE_URL", "").strip() or "sqlite:///:memory:"
    if db_url.startswith("sqlite:///:memory:"):
        return create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    return create_engine(db_url, pool_pre_ping=True, pool_recycle=3600)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    email = Column(String(100), nullable=False, unique=True)


class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    email: str = Field(..., min_length=3, max_length=100)


class UserUpdate(BaseModel):
    # 踩坑：更新入参 Schema 绝不包含主键 id，防止客户端越权篡改主键
    name: Optional[str] = Field(default=None, min_length=1, max_length=50)
    email: Optional[str] = Field(default=None, min_length=3, max_length=100)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    # ★ 重点：FastAPI 新版用 lifespan 上下文管理器替代已弃用的 @app.on_event("startup")
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="SQLAlchemy ORM CRUD 示例", lifespan=lifespan)


@app.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id.asc()).all()


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    # 踩坑：邮箱查重应校验 User.email 而非 User.name，冲突应返回 409 Conflict 而非 404
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=409, detail="邮箱已注册")

    user = User(name=data.name, email=data.email)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    updates = data.model_dump(exclude_unset=True)
    if "email" in updates and updates["email"] != user.email:
        if db.query(User).filter(User.email == updates["email"]).first():
            raise HTTPException(status_code=409, detail="目标邮箱已被占用")

    for key, val in updates.items():
        setattr(user, key, val)
    db.commit()
    db.refresh(user)
    return user


@app.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)) -> dict:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    db.delete(user)
    db.commit()
    return {"message": f"用户 {user_id} 已删除"}
