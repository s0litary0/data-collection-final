from src.scraper import scrape
from src.cleaner import clean
from src.conf import DATA_DIR


def pipeline():
    """Pipeline for executing scraping, cleaning and loading into database"""

    # scrape()
    cleaned_df = clean(raw_path=DATA_DIR / "games.json")
    # print(cleaned_df.iloc[1])
    # print(cleaned_df.dtypes)
    # print(cleaned_df.isna().sum())
    # print(cleaned_df["review_summary"].unique())
    
    # store(cleaned_df)


if __name__ == "__main__":
    pipeline()