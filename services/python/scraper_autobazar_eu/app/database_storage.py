from storage import Storage
from database import Database
from datetime import datetime

class DatabaseStorage(Storage):
    def __init__(
            self,
            database: Database
    ) -> None:
        self.database = database

    def save(self, scraped: datetime, data: object):
        self.database.connect()

        self.database.execute_stored_procedure("scrape.land_autobazar_eu", (scraped.timestamp(), data))

        self.database.disconnect()
