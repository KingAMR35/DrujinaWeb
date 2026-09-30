from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from smtplib import SMTPAuthenticationError, SMTPException
from sqlalchemy.exc import IntegrityError
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from werkzeug.security import generate_password_hash, check_password_hash
from email.message import EmailMessage
from dotenv import load_dotenv
import os
import re
import smtplib
import random
import html

load_dotenv()
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///USER.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_USERNAME')


mail = Mail(app)
db = SQLAlchemy(app)


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = os.getenv('MAIL_USERNAME')
APP_PASSWORD = os.getenv('APP_PASSWORD')


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    login = db.Column(db.String(30), nullable=False, unique=True)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(30), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


with app.app_context():
    db.create_all()


def get_serializer():
    return URLSafeTimedSerializer(app.config['SECRET_KEY'])


def generate_reset_token(email):
    return get_serializer().dumps(email, salt='reset-password')


def verify_reset_token(token, max_age=3600):
    try:
        return get_serializer().loads(token, salt='reset-password', max_age=max_age)
    except Exception:
        return None


def send_reset_email(user):
    token = generate_reset_token(user.email)
    link = url_for('registration_confirm', token=token, _external=True)
    msg = Message('Сброс пароля', recipients=[user.email])
    msg.body = f"""Здравствуйте!


Для сброса пароля перейдите по ссылке:
{link}



Если это были не вы — просто игнорируйте письмо.
"""
    mail.send(msg)


def check_login(login):
    russian_letters = re.compile(r'[а-яА-ЯёЁ]')
    symbols = re.compile(r'^[a-zA-Z0-9_]+$')
    if russian_letters.search(login):
        return False, 'Логин не может содержать русские буквы'
    if not symbols.match(login):
        return False, 'Логин может содержать только латиницу, цифры и _'
    if len(login) < 4:
        return False, 'Логин должен быть не менее 4 символов'
    if len(login) > 30:
        return False, 'Логин не может быть больше 30 символов'
    if login.isdigit():
        return False, 'Логин не может состоять только из цифр'
    return True, ''


def check_password(password):
    russian_letters = re.compile(r'[а-яА-ЯёЁ]')
    if russian_letters.search(password):
        return False, 'Пароль не может содержать русские буквы'
    if len(password) < 6:
        return False, 'Пароль должен быть не менее 6 символов'
    if len(password) > 30:
        return False, 'Пароль не может быть больше 30 символов'
    if password.isdigit():
        return False, 'Пароль не может состоять только из цифр'
    if password.isalpha() and password.isascii():
        return False, 'Пароль должен содержать и буквы, и цифры'
    return True, ''


def generate_code():
    return str(random.randint(100000, 999999))


def send_code(to_email, code):
    code = html.escape(code)
    msg = EmailMessage()
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = "Код подтверждения"


    text = f"""Привет!



Ваш код подтверждения:



{code}



Если это были не вы, просто проигнорируйте это письмо.
"""


    html_body = f"""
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
                    Чтобы восстановить доступ, введите код подтверждения ниже:
                </p>



                <div style="margin: 28px 0; text-align: center;">
                    <div style="display: inline-block; background: #f1f4ff; border: 2px dashed #6c63ff; color: #2c2c2c; font-size: 32px; letter-spacing: 6px; font-weight: bold; padding: 16px 28px; border-radius: 14px;">
                        {code}
                    </div>
                </div>



                <p style="font-size: 14px; line-height: 1.6; color: #555;">
                    Если вы не запрашивали восстановление, просто проигнорируйте это письмо.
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
    """


    msg.set_content(text)
    msg.add_alternative(html_body, subtype='html')


    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)

def normalize_phone(phone):
    phone = (phone or "").strip()
    digits = re.sub(r"\D", "", phone)

    if len(digits) == 11 and digits[0] == "8":
        return "+7" + digits[1:]
    if len(digits) == 11 and digits[0] == "7":
        return "+" + digits
    if len(digits) == 10:
        return "+7" + digits

    return None

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/cabinet', methods=['GET', 'POST'])
def login():
    error = ''
    last_login = session.get("last_login", "")

    if request.method == 'POST':
        form_login = request.form.get('login') or request.form.get('email') or request.form.get('username')
        form_password = request.form.get('password')

        if not form_login or not form_password:
            error = 'Заполните логин и пароль'
            return render_template('cabinet.html', error=error, last_login=form_login or last_login)

        user = User.query.filter((User.login == form_login) | (User.email == form_login)).first()

        if user and check_password_hash(user.password, form_password):
            remember = bool(request.form.get('remember'))
            login_user(user, remember=remember)
            session.pop("last_login", None)
            return redirect(url_for('account'))
        else:
            error = 'Неправильно указан логин или пароль'
            return render_template('cabinet.html', error=error, last_login=form_login or last_login)

    response = render_template('cabinet.html', error=error, last_login=last_login)
    session.pop("last_login", None)
    return response


@app.route('/reg', methods=['GET', 'POST'])
def reg():
    error = ''
    if request.method == 'POST':
        form_login = request.form.get('login') or request.form.get('username')
        form_email = request.form.get('email')
        form_phone = request.form.get('phone')
        form_password = request.form.get('password')
        repeat_password = request.form.get('repeat_password')


        if not form_login or not form_email or not form_password:
            error = 'Заполните все поля'
            return render_template('cabinet.html', error=error)


        login_valid, login_msg = check_login(form_login)
        if not login_valid:
            error = login_msg
            return render_template('cabinet.html', error=error)


        password_valid, password_msg = check_password(form_password)
        if not password_valid:
            error = password_msg
            return render_template('cabinet.html', error=error)


        if form_password != repeat_password:
            error = 'Пароли не совпадают'
            return render_template('cabinet.html', error=error)


        email_exists = User.query.filter_by(email=form_email).first()
        if email_exists:
            error = 'Такая почта уже существует'
            return render_template('cabinet.html', error=error)


        login_exists = User.query.filter_by(login=form_login).first()
        if login_exists:
            error = 'Такой логин уже существует'
            return render_template('cabinet.html', error=error)


        user = User(
            login=form_login,
            phone=form_phone,
            email=form_email,
            password=generate_password_hash(form_password)
        )
        db.session.add(user)
        db.session.commit()


        session["reg_login"] = form_login
        session["reg_email"] = form_email
        session["reg_phone"] = form_phone or ""


        code = generate_code()
        session["reset_code"] = code
        session["reset_email"] = form_email

        try:
            send_code(form_email, code)
        except Exception:
            error = 'Не удалось отправить письмо'
            return render_template('cabinet.html', error=error)


        flash('Код подтверждения отправлен на почту', 'success')
        login_user(user)
        return redirect(url_for('registration_confirm'))


    return render_template('cabinet.html', error=error)


@app.route("/account")
@login_required
def account():
    reg_login = session.pop("reg_login", None)
    reg_email = session.pop("reg_email", None)
    reg_phone = session.pop("reg_phone", None)


    return render_template(
        'account.html',
        user=current_user,
        edit_field=None,
        reg_login=reg_login,
        reg_email=reg_email,
        reg_phone=reg_phone
    )


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/forgot-password', methods=['GET', 'POST'])
@login_required
def forgot_password():
    error = ''
    success = ''


    if request.method == 'POST':
        code = generate_code()
        session["reset_code"] = code
        session["reset_email"] = current_user.email

        try:
            send_code(current_user.email, code)
        except Exception:
            error = 'Не удалось отправить письмо'
            return render_template('forgot_password.html', error=error, success=success)


        success = 'Код отправлен на вашу почту'
        return redirect(url_for('registration_confirm'))


    return render_template('forgot_password.html', error=error, success=success)


@app.route('/forgot-password_2', methods=['GET', 'POST'])
def forgot_password_2():
    error = ''
    success = ''

    if request.method == 'POST':
        email = request.form.get('email', '').strip()

        if not email:
            error = 'Введите почту'
            return render_template('forgot_password_2.html', error=error, success=success)

        user = User.query.filter_by(email=email).first()
        if not user:
            error = 'Почта не найдена'
            return render_template('forgot_password_2.html', error=error, success=success)

        code = generate_code()
        session["reset_code"] = code
        session["reset_email"] = email
        session["last_login"] = user.login

        try:
            send_code(email, code)
        except Exception:
            error = 'Не удалось отправить письмо'
            return render_template('forgot_password_2.html', error=error, success=success)

        success = 'Код отправлен на вашу почту'
        return redirect(url_for('registration_confirm'))

    return render_template('forgot_password_2.html', error=error, success=success)


@app.route('/reset-password', methods=['GET', 'POST'])
@login_required
def reset_password():
    error = ''


    if request.method == 'POST':
        code = request.form.get('code', '').strip()
        new_password = request.form.get('password')
        repeat_password = request.form.get('repeat_password')


        saved_code = session.get("reset_code")
        saved_email = session.get("reset_email")


        if not saved_code or not saved_email:
            error = 'Код устарел или отсутствует'
            return render_template('registration_confirm.html', error=error)


        if saved_email != current_user.email:
            error = 'Почта не совпадает с аккаунтом'
            return render_template('registration_confirm.html', error=error)


        if code != saved_code:
            error = 'Неверный код'
            return render_template('registration_confirm.html', error=error)


        if not new_password or not repeat_password:
            error = 'Заполните все поля'
            return render_template('registration_confirm.html', error=error)


        if new_password != repeat_password:
            error = 'Пароли не совпадают'
            return render_template('registration_confirm.html', error=error)


        current_user.password = generate_password_hash(new_password)
        db.session.commit()


        session.pop("last_login", None)
        session["last_login"] = current_user.login
        session.pop("reset_code", None)
        session.pop("reset_email", None)
        session.modified = True


        flash('Пароль успешно изменён', 'success')
        return redirect(url_for('login'))


    return render_template('reset_password.html', error=error)


@app.route('/reset-password_2', methods=['GET', 'POST'])
def reset_password_2():
    error = ''


    if request.method == 'POST':
        code = request.form.get('code', '').strip()
        new_password = request.form.get('password')
        repeat_password = request.form.get('repeat_password')


        saved_code = session.get("reset_code")
        saved_email = session.get("reset_email")


        if not saved_code or not saved_email:
            error = 'Код устарел или отсутствует'
            return render_template('reset_password_2.html', error=error)


        user = User.query.filter_by(email=saved_email).first()
        if not user:
            error = 'Пользователь не найден'
            return render_template('reset_password_2.html', error=error)


        if code != saved_code:
            error = 'Неверный код'
            return render_template('reset_password_2.html', error=error)


        if not new_password or not repeat_password:
            error = 'Заполните все поля'
            return render_template('reset_password_2.html', error=error)


        if new_password != repeat_password:
            error = 'Пароли не совпадают'
            return render_template('reset_password_2.html', error=error)


        user.password = generate_password_hash(new_password)
        db.session.commit()


        session.pop("reset_code", None)
        session.pop("reset_email", None)
        session.pop("last_login", None)
        session["last_login"] = user.login
        flash('Пароль успешно изменён', 'success')
        return redirect(url_for('login'))


    return render_template('reset_password_2.html', error=error)


@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    error = ''
    success = ''


    if request.method == 'POST':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        repeat_password = request.form.get('repeat_password')


        if not old_password or not new_password or not repeat_password:
            error = 'Заполните все поля'
            return render_template('change_password.html', error=error)


        if not check_password_hash(current_user.password, old_password):
            error = 'Старый пароль неверный'
            return render_template('change_password.html', error=error)


        if new_password != repeat_password:
            error = 'Новые пароли не совпадают'
            return render_template('change_password.html', error=error)


        current_user.password = generate_password_hash(new_password)
        db.session.commit()


        session["last_login"] = current_user.login
        logout_user()
        flash('Пароль изменён.', 'success')
        return redirect(url_for('login'))


    return render_template('change_password.html', error=error)


@app.route('/account', methods=['GET', 'POST'])
@login_required
def account_2():
    user = current_user
    edit_field = None


    if request.method == 'POST':
        action = request.form.get('action')


        if action == 'edit_login':
            edit_field = 'login'
            return render_template('account.html', user=user, edit_field=edit_field)


        if action == 'edit_phone':
            edit_field = 'phone'
            return render_template('account.html', user=user, edit_field=edit_field)


        if action == 'cancel':
            return redirect(url_for('account'))


        if action == 'save_login':
            new_login = (request.form.get('login') or '').strip()


            login_valid, login_msg = check_login(new_login)
            if not login_valid:
                flash(login_msg, 'error')
                edit_field = 'login'
                return render_template('account.html', user=user, edit_field=edit_field)


            if new_login == user.login:
                return redirect(url_for('account'))


            exists = User.query.filter(User.login == new_login, User.id != user.id).first()
            if exists:
                flash('Такой логин уже существует', 'error')
                edit_field = 'login'
                return render_template('account.html', user=user, edit_field=edit_field)


            old_value = user.login
            user.login = new_login


            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash('Ошибка при сохранении логина', 'error')
                edit_field = 'login'
                return render_template('account.html', user=user, edit_field=edit_field)


            flash(f'Логин изменён: "{old_value}" → "{new_login}"', 'success')
            return redirect(url_for('account'))


        if action == 'save_phone':
            new_phone = (request.form.get('phone') or '').strip()
            old_phone = user.phone or ''


            if new_phone == old_phone:
                return redirect(url_for('account'))


            if new_phone:
                exists = User.query.filter(User.phone == new_phone, User.id != user.id).first()
                if exists:
                    flash('Такой номер телефона уже существует', 'error')
                    edit_field = 'phone'
                    return render_template('account.html', user=user, edit_field=edit_field)


            old_value = old_phone or 'не привязан'
            user.phone = new_phone or None


            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash('Ошибка при сохранении телефона', 'error')
                edit_field = 'phone'
                return render_template('account.html', user=user, edit_field=edit_field)


            flash(f'Телефон изменён: "{old_value}" → "{new_phone or "не привязан"}"', 'success')
            return redirect(url_for('account'))


    return render_template('account.html', user=user, edit_field=edit_field)


@app.route('/registration-confirm', methods=['GET', 'POST'])
def registration_confirm():
    error = ''

    if request.method == 'POST':
        code = request.form.get('code', '').strip()
        new_password = request.form.get('password')
        repeat_password = request.form.get('repeat_password')

        saved_code = session.get("reset_code")
        saved_email = session.get("reset_email")

        if not saved_code or not saved_email:
            error = 'Код устарел или отсутствует'
            return render_template('registration_confirm.html', error=error)

        if code != saved_code:
            error = 'Неверный код'
            return render_template('registration_confirm.html', error=error)

        user = User.query.filter_by(email=saved_email).first()
        if not user:
            error = 'Пользователь не найден'
            return render_template('registration_confirm.html', error=error)

        if not new_password or not repeat_password:
            error = 'Заполните все поля'
            return render_template('registration_confirm.html', error=error)

        if new_password != repeat_password:
            error = 'Пароли не совпадают'
            return render_template('registration_confirm.html', error=error)

        password_valid, password_msg = check_password(new_password)
        if not password_valid:
            error = password_msg
            return render_template('registration_confirm.html', error=error)

        user.password = generate_password_hash(new_password)
        db.session.commit()

        session.pop("reset_code", None)
        session.pop("reset_email", None)
        session["last_login"] = user.login 

        flash('Почта подтверждена, пароль установлен', 'success')
        return redirect(url_for('login'))

    return render_template('registration_confirm.html', error=error)

@app.route('/admin_panel', methods=['GET', 'POST'])
@login_required
def admin_panel():
    if current_user.login != 'KingAMR35':
        return redirect(url_for('index'))

    edit_id = None

    if request.method == 'POST':
        action = request.form.get('action')
        user_id = request.form.get('user_id', type=int)

        if action == 'edit_user':
            edit_id = user_id

        elif action == 'cancel':
            return redirect(url_for('admin_panel'))

        elif action == 'save_user':
            user = User.query.get_or_404(user_id)

            new_login = (request.form.get('login') or '').strip()
            new_phone = normalize_phone(request.form.get('phone'))
            new_email = (request.form.get('email') or '').strip()

            if not new_login or not new_email:
                edit_id = user.id
                users = User.query.all()
                return render_template('admin_panel.html', users=users, edit_id=edit_id)

            login_exists = User.query.filter(User.login == new_login, User.id != user.id).first()
            if login_exists:
                edit_id = user.id
                users = User.query.all()
                return render_template('admin_panel.html', users=users, edit_id=edit_id)

            email_exists = User.query.filter(User.email == new_email, User.id != user.id).first()
            if email_exists:
                edit_id = user.id
                users = User.query.all()
                return render_template('admin_panel.html', users=users, edit_id=edit_id)

            if new_phone:
                phone_exists = User.query.filter(User.phone == new_phone, User.id != user.id).first()
                if phone_exists:
                    edit_id = user.id
                    users = User.query.all()
                    return render_template('admin_panel.html', users=users, edit_id=edit_id)

            user.login = new_login
            user.phone = new_phone or None
            user.email = new_email

            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                edit_id = user.id
                users = User.query.all()
                return render_template('admin_panel.html', users=users, edit_id=edit_id)

            return redirect(url_for('admin_panel'))

    users = User.query.all()
    return render_template('admin_panel.html', users=users, edit_id=edit_id)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)