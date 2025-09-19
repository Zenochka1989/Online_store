# 🛍️ FastAPI E-Commerce Template

A modern and fully customizable e-commerce template built with **FastAPI + Jinja2 + PostgreSQL**.  
Perfect for online shops with full admin control, product management, and a clean responsive UI.  

---

## 🚀 Features

- 🔄 Multi-language and multi-currency support  
- 🎨 Theme customization (colors, fonts, light/dark mode)  
- 🖼️ Upload and change logo, banner, background, and social icons  
- 📦 Product management with image slider and options (color, size, etc.)  
- ❤️ Wishlist and 🛒 shopping cart with global counters  
- 🔍 Product search and advanced filters (subcategory, price, size, color, availability)  
- ⭐ Product ratings with star calculation and reviews  
- 📑 Sidebar with overlay and modal review windows  
- ⚙️ Admin panel for full customization  
- 💾 PostgreSQL database support  

---

## 📋 Requirements

- Python **3.9+**  
- PostgreSQL **13+**  
- Node.js (optional, for assets build)  
- pip / virtualenv  

---

## ⚙️ Installation

### 1. Clone the project
```bash```
git clone https://Zenochka1989.com Online_store
cd ecommerce-fastapi

2. Create virtual environment
```bash```
python -m venv venv
source venv/bin/activate   # Linux / MacOS
venv\Scripts\activate      # Windows

3. Install dependencies
```bash```
pip install -r requirements.txt

4. Configure database
Create PostgreSQL database:
```sql```
CREATE DATABASE ecommerce_db;
Edit .env file:
```env```
DATABASE_URL=postgresql://username:password@localhost:5432/ecommerce_db
SECRET_KEY=your_secret_key

5. Run migrations
```bash```
alembic upgrade head

6. Start development server
```bash```
uvicorn deploying_with_container.app.main:app --reload

Open in browser:
👉 http://127.0.0.1:8000

🛠️ Admin Panel
Access the admin panel:
👉 http://127.0.0.1:8000/admin
Default credentials are set in .env or during first setup.

🌐 Demo
👉 Live demo available on Google Cloud: [http://34.68.215.176]

📄 License
This template is licensed for commercial use on CodeCanyon.



---

```markdown
# 🛍️ FastAPI E-Commerce Template

🚀 Build your online shop in minutes with this modern **FastAPI + PostgreSQL** template.  
It includes everything you need: product management, wishlist, shopping cart, advanced filters, reviews, admin panel, and full design customization.

---

## ✨ Key Features
- Multi-language & multi-currency support  
- Theme customization (light/dark, fonts, colors)  
- Product management with gallery, size & color options  
- Wishlist & cart with global counters  
- Search and advanced filters (price, category, availability)  
- Product reviews with star ratings  
- Sidebar with overlay and modals  
- Fully responsive design  
- Admin panel for complete control  

---

## 🛠️ Tech Stack
- Backend: **FastAPI**  
- Templates: **Jinja2 + TailwindCSS**  
- Database: **PostgreSQL**  
- Deployment: works with Docker, VPS, Google Cloud, AWS, etc.  

---

## 📦 Package Includes
- Full source code  
- Documentation (README installation guide)  
- SQL migrations  
- Demo configuration  

---

## 🌐 Live Demo
👉 Try before you buy: [http://34.68.215.176]
