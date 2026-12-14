from collections.abc import Iterator

from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from .config import get_settings

engine = create_engine(
    get_settings().database_url, connect_args={"check_same_thread": False}
)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    avatar_url: Mapped[str | None]
    cloud_id: Mapped[str]
    site_name: Mapped[str]
    site_url: Mapped[str]
    access_token: Mapped[str]  # encrypted
    refresh_token: Mapped[str | None]  # encrypted
    token_expires_at: Mapped[int]  # epoch seconds


class LoginSession(Base):
    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[int]  # epoch seconds
    user: Mapped[User] = relationship()


def init_db() -> None:
    Base.metadata.create_all(engine)


def get_db() -> Iterator[Session]:
    with Session(engine) as db:
        yield db
