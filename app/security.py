from passlib.context import CryptContext
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import jwt
from datetime import datetime, timedelta


SECRET_KEY = "6iul1989"
ALGORITHM = "HS256"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)



def create_reset_token(user_id: int, expires_delta: timedelta = timedelta(hours=1)) -> str:
    expire = datetime.utcnow() + expires_delta
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_reset_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload.get("sub"))
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def send_reset_email(to_email: str, reset_link: str):
    from_email = "zenochka.zh1989@gmail.com"  # ваш email (отправитель, не меняется)
    from_password = "vatb aclj ryxa afcv"    # пароль от вашего email

    subject = "Сброс пароля"
    body = f"""
    <html>
    <body>
        <p>Вы запросили сброс пароля. Нажмите ссылку ниже:</p>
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
            #server.starttls()
            server.login(from_email, from_password)
            server.sendmail(from_email, [to_email], message.as_string())
    except Exception as e:
        print("Ошибка при отправке:", e)