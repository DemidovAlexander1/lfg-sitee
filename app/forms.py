from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, FileField, TextAreaField, IntegerField, BooleanField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError
from app.models import User

class LoginForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Войти')

class RegistrationForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=2, max=20)])
    password = PasswordField('Пароль', validators=[DataRequired()])
    confirm_password = PasswordField('Подтвердите пароль', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Зарегистрироваться')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Это имя уже занято. Выберите другое.')

class UploadForm(FlaskForm):
    photo = FileField('Выберите фотографию (PNG, JPG, JPEG, GIF)', validators=[DataRequired()])
    submit = SubmitField('Загрузить')

class HonorForm(FlaskForm):
    title = StringField('Название (например, "Человек месяца")', validators=[DataRequired()])
    description = StringField('Описание (за что награждён)', validators=[DataRequired()])
    image = FileField('Фотография (оставьте пустым, чтобы не менять)', validators=[])
    submit = SubmitField('Сохранить')

class TaskForm(FlaskForm):
    title = StringField('Название квеста', validators=[DataRequired()])
    description = TextAreaField('Описание')
    order = IntegerField('Порядок', default=0)
    is_active = BooleanField('Активно', default=True)
    submit = SubmitField('Сохранить')