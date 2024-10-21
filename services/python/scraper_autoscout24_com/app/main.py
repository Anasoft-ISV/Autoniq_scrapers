import requests
import asyncio
import logging
import json
import datetime
from threading import Lock
from concurrent.futures.thread import ThreadPoolExecutor
import random

from database import Database
from storage import Storage
from database_storage import DatabaseStorage
from file_storage import FileStorage

from json_formatter import JsonFormatter

from dotenv import dotenv_values
import sys
import os

from prometheus_client import start_http_server, Counter, Gauge, Summary, Info, Enum

INFO = Info('build_version', 'Autoscout24.com scraper')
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
#     "PROMETHEUS_METRICS_PORT": "8001"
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
        self.name = "autoscout24_com"
        self.url = "https://www.autoscout24.com"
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
        url = self.url

        try:
            response = self.session.get(url, headers = self.headers)

            if response.status_code == 200:
                text = response.text

                sPtr = text.find("window.__INITIAL_STATE__")
                sPtr = text.find("=", sPtr)
                ePtr = text.find("window.__TRANSLATIONS__")

                data = json.loads(text[sPtr:ePtr].replace("undefined", "null"))

                return data['searchMask']['availableFilters']['makes']['topMakes']['makes'] + data['searchMask']['availableFilters']['makes']['otherMakes']['makes']
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get brands (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get brands', exc_info = e)
            
        return None

    async def get_models(self, brand):
        #https://www.autoscout24.com/as24-home/api/taxonomy/cars/makes/43/models
        url = self.url + "/as24-home/api/taxonomy/cars/makes/" + brand + "/models"

        try:
            response = self.session.get(url, headers = self.headers)

            if response.status_code == 200:
                models = response.json()
                return models['models']['model']['values']
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get models (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get models', exc_info = e)
            
        return None

    async def get_search_results(self, text: str):
        ptr = text.find("__NEXT_DATA__")
        sPtr = text.find(">", ptr) + 1
        ePtr = text.find("</script>", sPtr)

        search_result = json.loads(text[sPtr : ePtr])
        return search_result['props']['pageProps']

    # async def search_cars(self, brand, model, page: int = 1):
    #     #https://www.autoscout24.com/lst?adage=1&atype=C&cy=D,A,B,E,F,I,L,NL&damaged_listing=exclude&desc=1&powertype=kw&search_id=20jx8ob6bwl&sort=age&source=detailsearch&ustate=N,U
    #     url =  self.url + "/lst"

    #     params = {
    #         "adage": 1, # only new
    #         "type": "C",
    #         "cy": "D,A,B,E,F,I,L,NL", #country
    #         "damaged_listing": "exclude",
    #         "desc": 1,
    #         "powertype": "kw",
    #         "search_id": "20jx8ob6bwl",
    #         "sort": "age",
    #         "source": "detailsearch",
    #         "ustate": "N,U"
    #     }

    #     if page != 1:
    #         params["page"] = page

    #     for i in range(self.max_try_count):
    #         await asyncio.sleep(i * 2)

    #         try:
    #             response = self.session.get(url, headers = self.headers, params = params)

    #             if response.status_code == 200:
    #                 text = response.text
    #                 result = await self.get_search_results(text)

    #                 if result != None: return result
    #             else:
    #                 logger.error('Unable to search cars (Status code: {}, Message: {})'.format(response.status_code, response.text))
    #         except Exception as e:
    #             logger.error('Unable to search cars', exc_info = e)
        
    #     return None

    async def authorize(self):
        logging.debug('Authorizing ...')

        if self.session is not None: self.session.cookies.clear()
        else: self.session = requests.session()

        try:
            response = self.session.get(self.url, headers = self.headers, params = self.params)

            if response.status_code == 200:
                #text = response.text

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

    async def search_cars_ordered(self, search_id, page: int = 1):
        #https://www.autoscout24.com/lst?adage=1&atype=C&cy=D,A,B,E,F,I,L,NL&damaged_listing=exclude&desc=1&powertype=kw&search_id=20jx8ob6bwl&sort=age&source=detailsearch&ustate=N,U
        url =  self.url + "/lst"

        params = {
            "adage": 1, # only new
            "type": "C",
            "cy": "D,A,B,E,F,I,L,NL", #country
            "damaged_listing": "exclude",
            "desc": 1,
            "powertype": "kw",
            "search_id": search_id,
            "sort": "age",
            "source": "detailsearch",
            "ustate": "N,U"
        }

        if page != 1:
            params["page"] = page

        for i in range(self.max_try_count):
            await asyncio.sleep(i * 2)

            try:
                response = self.session.get(url, headers = self.headers, params = params)

                if response.status_code == 200:
                    text = response.text
                    result = await self.get_search_results(text)

                    if result != None: return result
                else:
                    ERROR_COUNT.inc()
                    logger.error('Unable to search cars (Status code: {}, Message: {})'.format(response.status_code, response.text))
            except Exception as e:
                ERROR_COUNT.inc()
                logger.error('Unable to search cars', exc_info = e)
        
        return None

    async def search_all_cars_newer_then(self, car_id):
        cars = []
        page = 1
        search_id = ''.join(random.choices([c for c in '0123456789abcdefghijklmnopqrstuvwxyz'], k = 11))
        stop = False

        while True:
            sr = await self.search_cars_ordered(search_id, page)
            if sr == None: return None
            #page_number = int(sr['pageQuery']['page'])
            pages = sr['numberOfPages']
            has_next_page = page < pages

            if len(sr['listings']) == 0: break;

            for item in sr['listings']:
                id = item['id']
                if id == car_id:
                    return cars
                
                cars.append(item)

                # return first 100 cars if starting point is unknown
                if car_id == None and len(cars) == 100:
                    return cars
                
                # return first 1000 cars if car_id not found
                if car_id != None and len(cars) == 1000:
                    return cars
            
            if has_next_page == False:
                break

            page = page + 1 
        
        return cars

    async def scrape_newer_then(self, car_id):
        tm_start = datetime.datetime.now()

        cars = []

        for t in range(self.max_try_count):
            await asyncio.sleep(t * 5)
            await self.authorize()
            cars = await self.search_all_cars_newer_then(car_id)
            
            if cars != None: break

        tm_end = datetime.datetime.now()
        tm = tm_end - tm_start

        SCRAPE_TIME.set(tm.seconds + tm.microseconds / 1000000)
        CAR_COUNT.set(len(cars))

        return cars

    async def scrape(self):
        car_id = self.config['car_id']

        while True:
            to_date = datetime.datetime.now()

            SCRAPING_STATE.state('scraping')

            logger.info('Scraping data from car {}'.format(self.config['car_id']))

            cars = await self.scrape_newer_then(self.config['car_id'])

            # with open(self.name + "_cars_" + to_date.isoformat() + ".json", 'w') as f: json.dump(cars, f, indent = 4)
            self.storage.save(to_date, cars)
            
            self.config['car_id'] = cars[0]['id'] if len(cars) > 0 else self.config['car_id']
            self.config['last_scrape_date'] = to_date.isoformat()

            self.save_configuration()

            SCRAPING_STATE.state('idle')

            logger.info('Waiting 5 minutes for next scraping ...')
            await asyncio.sleep(300)

    def load_configuration(self):
        self.config = { "car_id": None, "last_scrape_date": None }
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
    asyncio.run(
        c.scrape()
    )