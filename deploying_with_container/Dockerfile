FROM python:3.10-slim

RUN apt-get update && apt-get install -y build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src/

COPY . /usr/src/deploying_with_container

COPY app/routes/dependencies /usr/src/deploying_with_container/app/routes/dependencies
COPY app/settings/user_settings.json /usr/src/deploying_with_container/app/settings/user_settings.json
COPY app/translations/translations.json /usr/src/deploying_with_container/app/translations/translations.json


RUN pip install --no-cache-dir -r /usr/src/deploying_with_container/requirements.txt

ENV PYTHONPATH=/usr/src


EXPOSE 8000

CMD ["uvicorn", "deploying_with_container.app.main:app", "--host", "0.0.0.0", "--port", "8000"]