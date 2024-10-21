import requests
import asyncio
import logging
import json
import datetime
from threading import Lock
from concurrent.futures.thread import ThreadPoolExecutor
import random

import jwt
import uuid
import re

from database import Database
from storage import Storage
from database_storage import DatabaseStorage
from file_storage import FileStorage

from json_formatter import JsonFormatter

from dotenv import dotenv_values
import sys
import os

from prometheus_client import start_http_server, Counter, Gauge, Summary, Info, Enum

INFO = Info('build_version', 'Autobazar.eu scraper')
INFO.info({'version': '0.0.1', 'buildhost': 'info@autoniq.sk'})
#SCRAPE_TIME = Summary('processing_seconds', 'Time spent scrape processing')
SCRAPE_TIME = Gauge('processing_seconds', 'Time spent by scraping')
ERROR_COUNT = Counter('error_count', 'Number of errors occured')
SCRAPING_STATE = Enum('scraping_state', 'Scraping state', states = ['idle', 'scraping'])
CAR_COUNT = Gauge('car_count', 'Number of cars scraped within the scape cycle')

SCRAPING_STATE.state('idle')

# env = {
#     "LOG_LEVEL": "Debug",
#     "DB_CONNECTION_STRING": "postgresql://root:lol@dev.autoniq.sk/autoniq",
#     "PROMETHEUS_METRICS_PORT": "8000"
# }
# env = dotenv_values('.env.local')
env = os.environ

handler = logging.StreamHandler(sys.stdout)
formatter = JsonFormatter({
    "date": "asctime",
    "message": "message",
    "module": "module",
    "level": "levelname",
    "data": "args",
    "python.loggerName": "name", 
    "python.processName": "processName",
    "python.processID": "process", 
    "python.threadName": "threadName", 
    "python.threadID": "thread",
    "exception.message": "exc_text",
    "exception.stack": "stack_text"
})
handler.setFormatter(formatter)

log_level = env['LOG_LEVEL'] # Trace, Debug, Information, Warning, Error, Critical
level = logging.DEBUG if log_level == "Trace" or log_level == "Debug" else logging.INFO if log_level == "Information" else logging.WARN if log_level == "Warning" else logging.ERROR if log_level == "Error" else logging.CRITICAL

logging.basicConfig(
    level = level, 
    handlers = [handler]
)

logger = logging.getLogger(__name__)

class Crowler:
    def __init__(self, storage: Storage) -> None:
        self.storage = storage
        self.name = "autobazar_eu"
        self.url = "https://www.autobazar.eu"
        self.config_file_name = self.name + ".json"
        self.params = None
        self.headers = { 
            "Accept": "*/*", 
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        }
        self.session = None
        self.max_try_count = 3
        self.load_configuration()

   

    async def get_brands(self, text: str):
        url = self.url + "/api/trpc/record.getAdvertisementsCount"

        input = {
            "category":"42491",
            "page":1,
            "desc":"",
            "sortBy":"",
            "order":"",
            "keyword":""
        }

        params = {
            "input": json.dumps(input)
        }
        
        try:
            response = self.session.get(url, headers = self.headers, params = params)

            if response.status_code == 200:
                data = response.json()
                if "message" in data and data["message"] == "Request Blocked for Security Reasons":
                    ERROR_COUNT.inc()
                    logger.error('Unable to get brands, request blocked for security reasons')
                    return None

                return [d['key'] for d in data['result']['data']['brandsAndModels']]
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get brands (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get brands', exc_info = e)
            
        return None

    async def get_models(self, brand):
        # it is also possible to get models for multiple bands see main_codetables.py method get_brands_and_models!!!
        url = self.url + "/api/trpc/record.getAdvertisementsCount"

        input = {
            "brand": brand,
            "category":"42491",
            "page":1,
            "desc":"",
            "sortBy":"",
            "order":"",
            "keyword":""
        }
        params = {
            "input": json.dumps(input)
        }
        
        try:
            response = self.session.get(url, headers = self.headers, params = params)

            if response.status_code == 200:
                data = response.json()
                return data['result']['data']['brandsAndModels'][0]
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get models (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get models', exc_info = e)
            
        return None

    async def get_jwt(self, key: str) -> str:
        try:
            iat_dt = datetime.datetime.now()
            iat = int(iat_dt.timestamp())
            nbf = int((iat_dt + datetime.timedelta(minutes = -60)).timestamp())
            exp = int((iat_dt + datetime.timedelta(minutes = 240)).timestamp())
            UUID = str(uuid.uuid4())
            
            return jwt.encode(
                { "id": UUID, "iat": iat, "nbf": nbf, "exp": exp},
                key,
                algorithm = "HS256"
            )
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to generate JWT token', exc_info = e)

    async def get_secret(self, html) -> str | None:
        try:
            m = re.search("[_]app[-][a-fA-F0-9]*", html)
            span = m.span()
            sPtr = html.rfind('"', 0, span[0])
            ePtr = html.find('"', span[1])
            r_url = html[sPtr + 1:ePtr]
            response = requests.get(self.url + r_url)

            if response.status_code == 200:
                script = response.text

                m = re.search("[-A-Za-z0-9+/]{43}[=]", script) # [-A-Za-z0-9+/]*={0,3}
                span = m.span()
                secret = script[span[0]:span[1]]
                return secret
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to crack secret (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to crack secret', exc_info = e)
        return None

    async def authorize(self):
        logging.debug('Authorizing ...')

        if self.session is not None: self.session.cookies.clear()
        else: self.session = requests.session()

        try:
            response = self.session.get(self.url, headers = self.headers, params = self.params)

            if response.status_code == 200:
                html = response.text

                # crack JWT
                secret = await self.get_secret(html)
                self.headers["X-Csrf-Token"] = await self.get_jwt(secret)

                logging.debug('Authorization finished')
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to authorize, could not open root page (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to authorize, could not open root page', exc_info = e)

    async def get_brands_and_models(self, url, params):
        try:
            response = self.session.get(url, headers = self.headers, params = params)

            if response.status_code == 200:

                text = response.text

                brands = await self.get_brands(text)

                for brand in brands:
                    if brand['id'] != "":
                        brand['models'] = await self.get_models(brand['id'])

                return brands
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get brands and models (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get brands and models', exc_info = e)

        return None
    
    async def fix_client_update_at(self, data):
        update_ats = [int(datetime.datetime.fromisoformat(d['clientUpdatedAt']).timestamp()) for d in data]
        update_at_diffs = [0 if i + 1 == len(update_ats) else update_ats[i] - update_ats[i + 1] for i in range(len(update_ats))]
        new_data = [data[i] for i in range(len(data)) if update_at_diffs[i] >= 0]
        
        return new_data

    async def search_cars_ordered(self, search_id, page: int = 1):
        # https://www.autobazar.eu/api/trpc/search.search?input={"category":"42491","categoriesSecondary":"","lang":"sk","page":1,"sortBy":"dateDesc","brand":"","model":"","damaged":"true","period":1,"brandSef":"","modelSef":"","paramSef":"","kindSef":"","bodyworkSef":"","subcategorySef":"","tireTypeSef":"","diskDiameterSef":"","tireWidthSef":"","tireProfileSef":"","tireDiameterSef":""}

        url =  self.url + "/api/trpc/search.search"

        input = {
            "category": "42491",
            "categoriesSecondary": "",
            "lang": "sk",
            "page": page,
            "sortBy": "dateDesc",
            "brand": "",
            "model": "",
            "damaged": "true",
            "period": 1,
            "brandSef": "",
            "modelSef": "",
            "paramSef": "",
            "kindSef": "",
            "bodyworkSef": "",
            "subcategorySef": "",
            "tireTypeSef": "",
            "diskDiameterSef": "",
            "tireWidthSef": "",
            "tireProfileSef": "",
            "tireDiameterSef": ""
        }

        params = {
            "input": json.dumps(input)
        }

        for i in range(self.max_try_count):
            await asyncio.sleep(i * 2)

            try:
                response = self.session.get(url, headers = self.headers, params = params)

                if response.status_code == 200:
                    data = response.json()
                    result = data['result']['data']

                    result['data'] = await self.fix_client_update_at(result['data'])

                    return result
                else:
                    ERROR_COUNT.inc()
                    logger.error('Unable to search cars (Status code: {}, Message: {})'.format(response.status_code, response.text))
            except Exception as e:
                ERROR_COUNT.inc()
                logger.error('Unable to search cars', exc_info = e)
        
        return None

    async def search_all_cars_newer_then(self, _date):
        cars = []
        page = 1
        row = 0
        search_id = ''.join(random.choices([c for c in '0123456789abcdefghijklmnopqrstuvwxyz'], k = 11))
        stop = False

        while True:
            sr = await self.search_cars_ordered(search_id, page)
            if sr == None: return None
            #page_number = int(sr['pageQuery']['page'])
            rows = sr['total']
            
            if len(sr['data']) == 0: break

            for item in sr['data']:
                id = item['id']
                updated = datetime.datetime.fromisoformat(item['clientUpdatedAt'])
                
                if _date != None and updated.timestamp() <= _date.timestamp():
                    return cars
                
                cars.append(item)
                row = row + 1
                has_next_page = row < rows

                # return first 100 cars if starting point is unknown
                if _date == None and len(cars) == 100:
                    return cars
                
                # return first 1000 cars if car_id not found
                if _date != None and len(cars) == 1000:
                    return cars
            
            if has_next_page == False:
                break

            page = page + 1 
        
        return cars

    async def scrape_newer_then(self, _date):
        tm_start = datetime.datetime.now()

        cars = []

        for t in range(self.max_try_count):
            await asyncio.sleep(t * 5)
            await self.authorize()
            cars = await self.search_all_cars_newer_then(_date)
            
            if cars != None: break

        tm_end = datetime.datetime.now()
        tm = tm_end - tm_start

        SCRAPE_TIME.set(tm.seconds + tm.microseconds / 1000000)
        CAR_COUNT.set(len(cars))

        return cars
    
    async def scrape(self):
        if self.config['last_scrape_date'] == None:
            # from_date = datetime.datetime.now() - datetime.timedelta(hours=0, minutes=5)
            from_date = None
        else:
            from_date = datetime.datetime.fromisoformat(self.config['last_scrape_date'])
        
        while True:
            to_date = datetime.datetime.now()

            SCRAPING_STATE.state('scraping')

            logger.info('Scraping data from {}'.format(from_date))

            cars = await self.scrape_newer_then(from_date)

            #with open(self.name + "_cars_" + (from_date.isoformat() if from_date != None else "NA") + "_" + to_date.isoformat() + ".json", 'w') as f: json.dump(cars, f, indent = 4)
            self.storage.save(to_date, cars)

            from_date = to_date
            self.config['last_scrape_date'] = to_date.isoformat()

            self.save_configuration()

            SCRAPING_STATE.state('idle')

            logger.info('Waiting 5 minutes for next scraping ...')
            await asyncio.sleep(300)

    def load_configuration(self):
        self.config = { "last_scrape_date": None }
        if os.path.exists(self.config_file_name):
            with open(self.config_file_name, 'r') as f: self.config = json.load(f)

    def save_configuration(self):
        with open(self.config_file_name, 'w') as f: json.dump(self.config, f, indent = 4)

# https://suchen.mobile.de/fahrzeuge/search.html?dam=false&isSearchRequest=true&od=down&ref=srpHead&s=Car&sb=doc&vc=Car
# https://suchen.mobile.de/fahrzeuge/search.html?dam=false&isSearchRequest=true&od=down&ref=srpHead&s=Car&sb=doc&vc=Car
if __name__ == "__main__":
    start_http_server(int(env["PROMETHEUS_METRICS_PORT"]))

    # db = Database(host = "dev.autoniq.sk", port = 5432, database = "autoniq", user = "root", password = "lol")
    db = Database(dsn = env["DB_CONNECTION_STRING"])
    storage = DatabaseStorage(db)
    # storage = FileStorage("autobazar_eu_storage")
    c = Crowler(storage)
    asyncio.run(c.scrape())