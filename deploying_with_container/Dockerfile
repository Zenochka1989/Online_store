FROM python:3.10-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev && \
    apt-get clean && rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

WORKDIR /usr/src/deploying_with_container

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt


COPY app ./app

COPY app/settings/user_settings.json /usr/src/deploying_with_container/app/settings/user_settings.json
COPY app/translations/translations.json /usr/src/deploying_with_container/app/translations/translations.json


ENV PYTHONPATH=/usr/src


EXPOSE 8000

CMD ["uvicorn", "deploying_with_container.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]