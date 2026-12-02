from src.scraper import scrape
from src.cleaner import clean
from src.models import get_existing_app_ids, get_engine, create_tables
from src.loader import load
from src.conf import DATA_DIR


def pipeline():
    """Pipeline for executing scraping, cleaning and loading into database"""

    engine = get_engine()
    create_tables(engine)

    scrape(target=200, max_scrolls=100, existing_app_ids=get_existing_app_ids(engine))
    
    clean_df = clean(raw_path=DATA_DIR / "games.json")

    load(engine=engine, clean_df=clean_df)


if __name__ == "__main__":
    pipeline()