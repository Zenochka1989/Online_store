from passlib.context import CryptContext
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings_env
import jwt
from jwt import encode, decode
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = settings_env.SECRET_KEY
ALGORITHM = settings_env.ALGORITHM
EMAIL = settings_env.EMAIL
PASSWORD_EMAIL = settings_env.PASSWORD_EMAIL

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)



def create_reset_token(user_id: int) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=1)
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token

def verify_reset_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload.get("sub"))
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def send_reset_email(to_email: str, reset_link: str):
    from_email = EMAIL
    from_password = PASSWORD_EMAIL

    subject = "Password reset"
    body = f"""
    <html>
    <body>
        <p>You have requested a password reset. Click on the link below:</p>
        <a href="{reset_link}">{reset_link}</a>
    </body>
    </html>
    """

    message = MIMEMultipart()
    message["From"] = from_email
    message["To"] = to_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 465) as server:
            server.login(from_email, from_password)
            server.sendmail(from_email, [to_email], message.as_string())
    except Exception as e:
        print("Error while sending:", e)