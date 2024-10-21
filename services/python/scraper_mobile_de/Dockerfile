FROM nikolaik/python-nodejs:python3.12-nodejs20-slim

WORKDIR /app

COPY ./requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade -r requirements.txt

COPY ./app ./app

WORKDIR /app/app

CMD [ "python", "main.py"]