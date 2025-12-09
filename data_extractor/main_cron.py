import datetime
import logging
import os.path
from csv import writer

from GQL_queries import ListingQuery
from data_classes import CarListing

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

URL = "https://www.otomoto.pl/osobowe/?search%5Bfilter_enum_has_vin%5D=1&search%5Border%5D=created_at_first%3Adesc"
DATA_DIR = "/root/scraper/data"
TODAY = datetime.date.today().strftime("%Y-%m-%d")
FILE = f"{DATA_DIR}/listings_{TODAY}.csv"

created = not bool(os.path.exists(FILE))
f_h = open(FILE, "a+", encoding="utf-8", newline="")
writer_object = writer(f_h)

if created:
    writer_object.writerow(CarListing.__annotations__.keys())


def main():
    try:
        query = ListingQuery.from_url(URL, with_redis=True)
        query.enable_redis()

        logging.debug("Starting the listing check process...")
        new_listings = list(query.get_data())
        if new_listings:
            logging.info(f"Found {len(new_listings)} new listings.")
            for listing in new_listings:
                writer_object.writerow(listing.to_dict().values())
            logging.info(f"New listings have been written to the CSV file {FILE}")
        else:
            query.reset_to_start()

        f_h.close()

    except Exception as exc:
        logging.exception(exc)
    finally:
        del query


if __name__ == "__main__":
    main()
