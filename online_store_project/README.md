# 🛒 Custom Online store

- Table of contents:
- Description
- Requirements
- Installation
- Configuration
- Working with the database
- Launching the application
- Administration
- Docker (optional)
- Frequently asked questions
- Contacts

Description
This is a custom online store with support for multiple delivery methods, integration with Telegram, Stripe and email.
The application is written in FastAPI, uses SQLAlchemy to work with the database, and Alembic for migrations.

Requirements
- Python 3.10+
- PostgreSQL / SQLite (default) or other DBMS with SQLAlchemy support
Git
- (Optional) Docker and Docker Compose

Installation
1. Cloning the repository
```bash```
   git clone https://github.com/Zenochka1989/Online_store.git
   cd Online_store

2. Setting up the environment
Copy the example file .env.example to .env:
```bash```
   cp .env.example .env

Edit .env and fill in all the necessary variables:
DATABASE_URL — database connection string. Example for PostgreSQL:
```bash```
   DATABASE_URL=postgresql://user:password@localhost:5432/dbname

STRIPE_PUBLIC_KEY, STRIPE_SECRET_KEY - Stripe keys for payments.
TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID - for notifications in Telegram.
ADMIN_EMAIL, ADMIN_PASSWORD - data for the first administrator.
EMAIL, PASSWORD_EMAIL - for sending mail (SMTP).
SECRET_KEY - secret key for sessions and JWT.
All other parameters are described in .env.example.

3. Creating a virtual environment and installing dependencies
```bash```
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt

Working with the database
4. Running Alembic migrations
To create and update the database structure, use Alembic:
```bash```
   alembic upgrade head

- If you have a new database, migrations will create all tables.
- If the schema has changed, migrations will update the database.
Important: If you change the DATABASE_URL, be sure to re-run the migrations.

Launching the application
5. Starting the server in development mode
```bash```
   uvicorn app.main:app --host $APP_HOST --port $APP_PORT --reload
- By default APP_HOST=0.0.0.0, APP_PORT=8000.
- --reload is needed to automatically reload when the code changes.

6. Launch into production (example)
It is recommended to use gunicorn with uvicorn worker:
```bash```
   gunicorn -k uvicorn.workers.UvicornWorker app.main:app --bind 0.0.0.0:8000 --workers 4

Administration
Automatic creation of an admin
When launched for the first time, the application will create an administrator with a login and password from .env (variables ADMIN_EMAIL and ADMIN_PASSWORD).

Docker (optional)
If you want to run your application via Docker:
7. Building a Docker image
In the project root, create a Dockerfile (if it doesn't already exist), for example:
    Dockerfile
    FROM python:3.11-slim
    
    WORKDIR /app
    
    COPY requirements.txt .
    RUN pip install --no-cache-dir -r requirements.txt
    
    COPY . .
    
    CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

8. Running with Docker
```bash```
   docker build -t Online_store .
   docker run -d -p 8000:8000 --env-file .env Online_store

Frequently asked questions

Is it possible to change the admin after the first launch?
Yes, you can create a new administrator through the admin panel or through a script, or directly in the database.

What to do if you need to change the database?
- Update SQLAlchemy models.
- Create migrations via Alembic:
```bash```
   alembic revision --autogenerate -m "Description of changes"
   alembic upgrade head

Do I need to change SECRET_KEY and Session Middleware secret_key?
Yes, it is recommended to change the SECRET_KEY and session key for security.


Contacts
For questions and support, write to: zenochka.zh1989@gmail.com





