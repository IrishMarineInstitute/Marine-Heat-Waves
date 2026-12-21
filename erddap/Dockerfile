FROM python:3.8

LABEL maintainer="diego.pereiro@marine.ie"

RUN apt-get update && apt-get -y install cron vim

RUN mkdir /log

WORKDIR /root

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY crontab /etc/cron.d/crontab
RUN chmod 0644 /etc/cron.d/crontab
RUN /usr/bin/crontab /etc/cron.d/crontab

# Copy in situ climatologies (NEW)
COPY ["*.csv", "/data/csv"]

COPY [ "*.py" , "/root/" ]

RUN echo $PYTHONPATH

CMD ["cron", "-f"]
