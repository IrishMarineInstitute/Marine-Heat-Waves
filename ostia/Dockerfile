FROM python:3.12

LABEL maintainer="diego.pereiro@marine.ie"

RUN apt-get update && apt-get -y install cron vim

RUN mkdir /log

WORKDIR /root

COPY [ "*.nc" , "." ]

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY crontab /etc/cron.d/crontab
RUN chmod 0644 /etc/cron.d/crontab
RUN /usr/bin/crontab /etc/cron.d/crontab

COPY [ "*.py" , "." ]

RUN echo $PYTHONPATH

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
CMD ["/entrypoint.sh"]
