from typing import Any, cast
from pathlib import Path

import pandas as pd
from sqlalchemy import func, select, Engine
from sqlalchemy.orm import Session

from .conf import get_logger
from src.models import DB_PATH, Game, create_tables, get_engine


logger = get_logger(__name__)


def load(engine: Engine, clean_df: pd.DataFrame, db_path: Path = DB_PATH) -> int:
    """Load all collected records into 'games' table"""
    # create_tables(engine)

    if clean_df.empty:
        logger.info("No new records to load")

        with Session(engine) as session:
            return session.scalar(
                select(func.count()).select_from(Game)
            ) or 0

    records = cast(list[dict[str, Any]], clean_df.to_dict("records"))

    with Session(engine) as session:
        for rec in records:
            session.merge(Game(**rec))
        session.commit()
        total = session.scalar(select(func.count()).select_from(Game))

    logger.info(f"Loaded {len(records)} rows this run; table steam_games now has {total} rows")

    return total or -1
