from datetime import date
from pathlib import Path

from sqlalchemy import create_engine, Engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

from .conf import DATA_DIR, get_logger


logger = get_logger(__name__)


DB_PATH = DATA_DIR / "db.sqlite"


class Base(DeclarativeBase):
    """Base model"""
    
    pass


class Game(Base):
    """Model for steam games"""

    __tablename__ = "games"

    app_id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column()
    release_date: Mapped[date] = mapped_column()
    original_price: Mapped[float | None] = mapped_column()
    final_price: Mapped[float | None] = mapped_column()
    discount_pct: Mapped[float] = mapped_column(default=0)
    review_summary: Mapped[str | None] = mapped_column()
    review_pct: Mapped[int | None] = mapped_column()
    review_count: Mapped[int | None] = mapped_column()
    image_url: Mapped[str] = mapped_column()
    url: Mapped[str] = mapped_column()



def get_engine(db_path: Path = DB_PATH) -> Engine:
    """Create database engine"""

    return create_engine(f"sqlite:///{db_path}")


def create_tables(engine: Engine) -> None:
    """CREATE TABLE IF NOT EXISTS for every model"""

    Base.metadata.create_all(engine)

    logger.info("Tables created")


def get_existing_app_ids(engine: Engine) -> set[str]:
    """Get already inserted app ids"""

    with Session(engine) as session:
        return {
            str(app_id) for app_id in session.scalars(
                select(Game.app_id)
            )
        }