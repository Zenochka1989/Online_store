# 🛒 Интернет-магазин под ключ

## Установка

1. Clone the project:
```bash
git clone https://github.com/your-user/your-store.git
cd your-store


2. Create and populate the .env file:
cp .env.example .env

3. Edit .env and insert your values for API keys, mail, etc.
Install dependencies:
pip install -r requirements.txt

4. Start the server:
uvicorn app.main:app --host 0.0.0.0 --port 8000
