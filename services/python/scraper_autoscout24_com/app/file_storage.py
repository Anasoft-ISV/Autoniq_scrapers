from storage import Storage
import json
from datetime import datetime

class FileStorage(Storage):
    def __init__(
            self,
            name: str
    ) -> None:
        self.name = name

    def save(self, scraped: datetime, data: object):
        with open(self.name + "_cars_" + scraped.isoformat() + ".json", 'w') as f: json.dump(data, f, indent = 4)
