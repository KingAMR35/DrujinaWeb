import smtplib
import random
from email.message import EmailMessage

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "ryabovandrew123@gmail.com"
APP_PASSWORD = "njya njjl kerb beys"

def generate_code():
    return str(random.randint(100000, 999999))

def send_code(to_email, code):
    msg = EmailMessage()
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = "Код подтверждения"
    msg.set_content(f"""
    <div style="font-family: Arial, sans-serif; background-color: #f7f9fc; padding: 24px;">
        <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 16px; overflow: hidden; border: 1px solid #e6eaf0;">
            <div style="background: linear-gradient(135deg, #6c63ff, #4b7bec); color: white; padding: 24px; text-align: center;">
                <h1 style="margin: 0; font-size: 26px;">Подтверждение почты</h1>
            </div>

            <div style="padding: 30px; color: #222;">
                <p style="font-size: 16px; margin-top: 0;">
                    <strong>Привет!</strong>
                </p>

                <p style="font-size: 15px; line-height: 1.6;">
                    Спасибо за регистрацию. Чтобы завершить создание аккаунта, введи код подтверждения ниже:
                </p>

                <div style="margin: 28px 0; text-align: center;">
                    <div style="display: inline-block; background: #f1f4ff; border: 2px dashed #6c63ff; color: #2c2c2c; font-size: 32px; letter-spacing: 6px; font-weight: bold; padding: 16px 28px; border-radius: 14px;">
                        {code}
                    </div>
                </div>

                <p style="font-size: 14px; line-height: 1.6; color: #555;">
                    Если ты не регистрировался в системе, просто проигнорируй это письмо.
                </p>

                <p style="font-size: 14px; line-height: 1.6; color: #555;">
                    Код действителен ограниченное время.
                </p>
            </div>

            <div style="background: #f7f9fc; padding: 16px 24px; text-align: center; color: #777; font-size: 12px;">
                Это автоматическое письмо, отвечать на него не нужно.
            </div>
        </div>
    </div>
""")

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)

if __name__ == "__main__":
    email = input("Email пользователя: ").strip()
    code = generate_code()

    send_code(email, code)
    print("Код отправлен на почту.")
    print("Тестовый код:", code)