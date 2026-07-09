from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from base64 import b64encode
import re

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///USER.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key'
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    login = db.Column(db.String(30), nullable=False, unique=True)
    email = db.Column(db.String(30), nullable=False, unique=True)
    password = db.Column(db.String(30), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


with app.app_context():
    db.create_all()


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


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ''
    if request.method == 'POST':
        form_login = request.form.get('login')
        form_password = request.form.get('password')

        if not form_login or not form_password:
            error = 'Заполните логин и пароль'
            return render_template('login.html', error=error)

        user = User.query.filter_by(login=form_login, password=form_password).first()

        if user:
            login_user(user)
            return redirect(url_for('index'))
        else:
            error = 'Неправильно указан логин или пароль'
            return render_template('login.html', error=error)

    return render_template('login.html', error=error)


@app.route('/reg', methods=['GET', 'POST'])
def reg():
    error = ''
    if request.method == 'POST':
        form_login = request.form.get('email')
        form_email = request.form.get('login')
        form_password = request.form.get('password')
        repeat_password = request.form.get('repeat_password')

        if not form_login or not form_email or not form_password:
            error = 'Заполните все поля'
            return render_template('registration.html', error=error)

        login_valid, login_msg = check_login(form_login)
        if not login_valid:
            error = login_msg
            return render_template('registration.html', error=error)

        password_valid, password_msg = check_password(form_password)
        if not password_valid:
            error = password_msg
            return render_template('registration.html', error=error)

        if form_password != repeat_password:
            error = 'Пароли не совпадают'
            return render_template('registration.html', error=error)

        email_exists = User.query.filter_by(email=form_email).first()
        if email_exists:
            error = 'Такая почта уже существует'
            return render_template('registration.html', error=error)

        login_exists = User.query.filter_by(login=form_login).first()
        if login_exists:
            error = 'Такой логин уже существует'
            return render_template('registration.html', error=error)

        user = User(login=form_login, email=form_email, password=form_password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        return redirect(url_for('account'))

    return render_template('registration.html', error=error)

@app.route("/account")
@login_required
def account():
    return render_template('account.html', user=current_user)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route("/account", methods=['GET', 'POST'])
def create_avatar():
    avatar_data = None

    if request.method == 'POST':
        file = request.files.get('avatar')
        if file and file.filename:
            encoded = b64encode(file.read()).decode('utf-8')
            avatar_data = f"data:image/jpeg;base64,{encoded}"

    return render_template('account.html', avatar_data=avatar_data)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)