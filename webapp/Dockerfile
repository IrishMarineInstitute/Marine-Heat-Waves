FROM tiangolo/uwsgi-nginx-flask:python3.8

LABEL maintainer="diego.pereiro@marine.ie"

ENV STATIC_URL=/static
ENV STATIC_PATH=/app/app/static

RUN apt-get update && \
    apt-get -y install gcc mono-mcs && \
    rm -rf /var/lib/apt/lists/*

RUN mkdir -p /usr/src/app
WORKDIR /usr/src/app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

RUN mkdir -p /app/app && \
    rm -rf /app/app/static && \
    ln -s /usr/src/app/app/static /app/app/static
