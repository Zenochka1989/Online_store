FROM python:3.10-slim

RUN apt-get update && apt-get install -y build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src/deploying_with_container

COPY . .

RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/usr/src/deploying_with_container


EXPOSE 8000

CMD ["uvicorn", "deploying_with_container.app.main:app", "--host", "0.0.0.0", "--port", "8000"]