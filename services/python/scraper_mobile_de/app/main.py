import requests
import asyncio
import logging
import json
import datetime
from threading import Lock
from concurrent.futures.thread import ThreadPoolExecutor
import execjs

from database import Database
from storage import Storage
from database_storage import DatabaseStorage
from file_storage import FileStorage

from json_formatter import JsonFormatter

from dotenv import dotenv_values
import sys
import os

from prometheus_client import start_http_server, Counter, Gauge, Summary, Info, Enum

INFO = Info('build_version', 'Mobile.de scraper')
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
#     "PROMETHEUS_METRICS_PORT": "8002"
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
        self.name = "mobile_de"
        self.url = "https://www.mobile.de"
        self.config_file_name = self.name + ".json"
        self.params = { "lang": "en" }
        self.headers = { 
            "Accept": "*/*", 
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        }
        self.session = None
        self.max_try_count = 3
        self.load_configuration()

    async def get_brands(self, text: str):
        sPtr = text.find('data-testid="qs-select-make"')
        if sPtr == -1: return None
        sPtr = text.find('>', sPtr) + 1
        ePtr = text.find('</select>', sPtr)
        options = text[sPtr:ePtr]

        brands = []
        sPtr = 0
        while True:
            sPtr = options.find('<option ', sPtr)
            if sPtr == -1: break
            vsPtr = options.find('value=', sPtr)
            vsPtr = options.find('"', vsPtr) + 1
            vePtr = options.find('"', vsPtr)
            item_value = options[vsPtr:vePtr]
            sPtr = options.find('>', sPtr) + 1
            ePtr = options.find('</option>',sPtr)
            item_label = options[sPtr:ePtr]
            brands.append({ "label": item_label, "value": item_value })
        
        return brands

    async def get_models(self, brand):
        url = "https://m.mobile.de/consumer/api/search/reference-data/models/" + brand

        try:
            response = self.session.get(url, headers = self.headers)

            if response.status_code == 200:
                models = response.json()
                return models
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get models (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get models', exc_info = e)
            
        return None

    async def get_search_results(self, text: str):
        sPtr = text.find('window.__INITIAL_STATE__')
        if sPtr == -1: return None
        sPtr = text.find('=', sPtr) + 1
        ePtr = text.find('window.__PUBLIC_CONFIG__', sPtr)
        if ePtr == -1: return None
        data = text[sPtr:ePtr]
        search_result = json.loads(data)

        return search_result['search']['srp']['data']['searchResults']

    async def search_cars(self, brand, model, page: int = 1):
        url = "https://suchen.mobile.de/fahrzeuge/search.html"

        params = {
            "dam": "false",
            "isSearchRequest": "true",
            "ms": brand + ";;" + model + ";",
            "od": "down",
            "ref": "srpHead",
            "s": "Car",
            "sb": "doc",
            "vc": "Car"
        }

        if page != 1:
            params["pageNumber"] = page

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

    async def authorize(self):
        logging.debug('Authorizing ...')

        if self.session is not None: self.session.cookies.clear()
        else: self.session = requests.session()

        try:
            response = self.session.get(self.url, headers = self.headers, params = self.params)

            if response.status_code == 200:
                text = response.text

                try:
                    sPtr = text.find("<script>") + 8
                    ePtr = text.find("</script>", sPtr)
                    script = text[sPtr:ePtr]

                    sPtr = text.find("JSON.stringify(")
                    ePtr = text.find(")", sPtr) + 1
                    script = script + "var p = " + text[sPtr:ePtr] + ";"

                    ctx = execjs.compile(script)
                    payload = json.loads(ctx.eval('p'))
                    
                    sPtr = text.find("xhr.open")
                    sPtr = text.find('"POST"', sPtr)
                    sPtr = text.find(',', sPtr)
                    sPtr = text.find('"', sPtr) + 1
                    ePtr = text.find('"', sPtr)
                    r_url = text[sPtr:ePtr]
                    
                    try:
                        response = self.session.post(self.url + r_url, headers = self.headers, json = payload)

                        if response.status_code == 200:
                            #result = response.json()

                            try:
                                response = self.session.get(self.url, headers = self.headers, params = self.params)

                                if response.status_code == 200:
                                    #text = response.text
                                    logging.debug('Authorization finished')
                                else:
                                    ERROR_COUNT.inc()
                                    logger.error('Unable to authorize, could not be finished (Status code: {}, Message: {})'.format(response.status_code, response.text))
                            except Exception as e:
                                ERROR_COUNT.inc()
                                logger.error('Unable to authorize, could not be finished', exc_info = e)
                        else:
                            ERROR_COUNT.inc()
                            logger.warn('Authorization could not be finished, unable to crack security (Status code: {}, Message: {})'.format(response.status_code, response.text))
                    except Exception as e:
                        ERROR_COUNT.inc()
                        logger.error('Unable to authorize, unable to crack security', exc_info = e)
                except Exception as e:
                    ERROR_COUNT.inc()
                    logger.warn('Unable to authorize, could altready be autorized', exc_info = e)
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
                    if brand['value'] != "":
                        brand['models'] = await self.get_models(brand['value'])

                return brands
            else:
                ERROR_COUNT.inc()
                logger.error('Unable to get brands and models (Status code: {}, Message: {})'.format(response.status_code, response.text))
        except Exception as e:
            ERROR_COUNT.inc()
            logger.error('Unable to get brands and models', exc_info = e)

        return None

    async def search_cars_ordered(self, page: int = 1):
        # https://suchen.mobile.de/fahrzeuge/search.html?dam=false&isSearchRequest=true&od=down&ref=srpHead&s=Car&sb=doc&vc=Car
        url = "https://suchen.mobile.de/fahrzeuge/search.html"

        params = {
            "dam": "false",
            "isSearchRequest": "true",
            "od": "down",
            "ref": "srpHead",
            "s": "Car",
            "sb": "doc",
            "vc": "Car"
        }

        if page != 1:
            params["pageNumber"] = page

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

    async def search_all_cars_newer_then(self, _date):
        cars = []
        page = 1
        stop = False

        while True:
            sr = await self.search_cars_ordered(page)
            if sr == None: return None
            page_number = sr['page']
            pages = sr['numPages']
            has_next_page = sr['hasNextPage']

            if len(sr['items']) == 0: break;

            for item in sr['items']:
                if item['type'] == 'ad':
                    online_since = item['onlineSince']
                    online_since = online_since.replace(" 24:", " 00:")
                    dt_online_since = datetime.datetime.strptime(online_since, '%m/%d/%Y, %H:%M')
                    #dt_online_since = datetime.datetime.strptime(online_since, '%d.%m.%Y, %H:%M')
                    if _date > dt_online_since:
                        stop = True
                        break
                    url = 'https://suchen.mobile.de' + item['relativeUrl']
                    item["url"] = url
                    item["online_since"] = dt_online_since.isoformat()
                    cars.append(item)
            
            if has_next_page == False or stop == True:# or page == page_number:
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
            from_date = datetime.datetime.now() - datetime.timedelta(hours=0, minutes=5)
        else:
            from_date = datetime.datetime.fromisoformat(self.config['last_scrape_date'])

        while True:
            to_date = datetime.datetime.now()

            SCRAPING_STATE.state('scraping')

            logger.info('Scraping data between {} and {}'.format(from_date.isoformat(), to_date.isoformat()))

            cars = await self.scrape_newer_then(from_date)

            # with open(self.name + "_cars_" + from_date.isoformat() + "_" + to_date.isoformat() + ".json", 'w') as f: json.dump(cars, f, indent = 4)
            self.storage.save(to_date, cars)

            from_date = to_date
            self.config['last_scrape_date'] = from_date.isoformat()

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
    asyncio.run(
        c.scrape()
    )