from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User, Role, LegendSection, Photo, Message, Honor, Task
from app.forms import LoginForm, RegistrationForm, UploadForm, HonorForm, TaskForm
from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from config import Config

bp = Blueprint('main', __name__)


def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@bp.route('/')
def index():
    return render_template('index.html')


@bp.route('/participants')
def participants():
    users = User.query.all()
    roles = Role.query.order_by(Role.order).all()
    return render_template('participants.html', users=users, roles=roles)


@bp.route('/legend')
def legend():
    sections = LegendSection.query.order_by(LegendSection.order).all()
    return render_template('legend.html', sections=sections)


@bp.route('/gallery')
def gallery():
    photos = Photo.query.order_by(Photo.order).all()
    return render_template('gallery.html', photos=photos)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)
        user = User(username=form.username.data, password_hash=hashed_password, is_admin=False)
        db.session.add(user)
        db.session.commit()
        flash('Вы успешно зарегистрировались! Теперь можете войти.', 'success')
        return redirect(url_for('main.login'))
    return render_template('register.html', form=form)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            # Обновляем статус онлайн
            user.is_online = True
            db.session.commit()
            print(f"[LOGIN] {user.username} now online")
            flash('Вы успешно вошли!', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')
    return render_template('login.html', form=form)


@bp.route('/logout')
def logout():
    if current_user.is_authenticated:
        user = User.query.get(current_user.id)
        if user:
            user.is_online = False
            db.session.commit()
            print(f"[LOGOUT] {user.username} now offline")
    logout_user()
    return redirect(url_for('main.index'))


@bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    # ИСПРАВЛЕНО: теперь Дон тоже может загружать фото
    if not (current_user.is_admin or current_user.can_manage_roles):
        flash('У вас нет прав для доступа к этой странице', 'danger')
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        if 'photos[]' not in request.files:
            return jsonify({'success': False, 'error': 'Нет файлов'})

        files = request.files.getlist('photos[]')
        uploaded = []
        errors = []

        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                base, ext = os.path.splitext(filename)
                counter = 1
                new_filename = filename
                file_path = os.path.join(Config.UPLOAD_FOLDER, new_filename)
                while os.path.exists(file_path):
                    new_filename = f"{base}_{counter}{ext}"
                    file_path = os.path.join(Config.UPLOAD_FOLDER, new_filename)
                    counter += 1

                try:
                    file.save(file_path)
                    title = base.replace('_', ' ').title()
                    photo = Photo(title=title, filename=new_filename, description='')
                    db.session.add(photo)
                    uploaded.append(new_filename)
                except Exception as e:
                    errors.append(f"{filename}: {str(e)}")
            else:
                errors.append(f"{file.filename}: недопустимый тип файла")

        db.session.commit()
        if uploaded:
            return jsonify({'success': True, 'uploaded': uploaded, 'errors': errors})
        else:
            return jsonify({'success': False, 'error': 'Ни один файл не загружен', 'errors': errors})

    form = UploadForm()
    return render_template('upload.html', form=form)


@bp.route('/delete_photo/<int:photo_id>', methods=['GET', 'POST'])
@login_required
def delete_photo(photo_id):
    # ИСПРАВЛЕНО: теперь Дон тоже может удалять фото
    if not (current_user.is_admin or current_user.can_manage_roles):
        flash('У вас нет прав для этого действия', 'danger')
        return redirect(url_for('main.gallery'))

    photo = Photo.query.get_or_404(photo_id)
    file_path = os.path.join(Config.UPLOAD_FOLDER, photo.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    db.session.delete(photo)
    db.session.commit()
    flash('Фото удалено', 'success')
    return redirect(url_for('main.gallery'))


@bp.route('/chat')
def chat():
    messages = Message.query.order_by(Message.timestamp.desc()).limit(50).all()[::-1]
    online_users = User.query.filter_by(is_online=True).all()
    return render_template('chat.html', messages=messages, users=online_users)


@bp.route('/online-users')
def online_users():
    users = User.query.filter_by(is_online=True).all()
    return ''.join([f'<li>{u.username}</li>' for u in users])


# ----- Доска почёта -----
@bp.route('/honor')
def honor():
    honor_entry = Honor.query.first()
    return render_template('honor.html', honor=honor_entry)


@bp.route('/honor/edit', methods=['GET', 'POST'])
@login_required
def honor_edit():
    # ИСПРАВЛЕНО: теперь Дон тоже может редактировать доску почёта
    if not (current_user.is_admin or current_user.can_manage_roles):
        flash('У вас нет прав для редактирования', 'danger')
        return redirect(url_for('main.honor'))

    honor_entry = Honor.query.first()
    if not honor_entry:
        honor_entry = Honor(title='Человек месяца', description='', image_filename=None)
        db.session.add(honor_entry)
        db.session.commit()

    form = HonorForm(obj=honor_entry)
    if form.validate_on_submit():
        honor_entry.title = form.title.data
        honor_entry.description = form.description.data
        file = form.image.data
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            if honor_entry.image_filename:
                old_path = os.path.join(Config.UPLOAD_FOLDER, honor_entry.image_filename)
                if os.path.exists(old_path):
                    os.remove(old_path)

            base, ext = os.path.splitext(filename)
            counter = 1
            new_filename = filename
            file_path = os.path.join(Config.UPLOAD_FOLDER, new_filename)
            while os.path.exists(file_path):
                new_filename = f"{base}_{counter}{ext}"
                file_path = os.path.join(Config.UPLOAD_FOLDER, new_filename)
                counter += 1
            file.save(file_path)
            honor_entry.image_filename = new_filename

        db.session.commit()
        flash('Доска почёта обновлена', 'success')
        return redirect(url_for('main.honor'))

    return render_template('honor_edit.html', form=form, honor=honor_entry)


# ----- Календарь задач -----
@bp.route('/calendar')
def calendar():
    # Активные задачи (статус 'active')
    active_tasks = Task.query.filter_by(status='active').order_by(Task.order).all()
    # Выполненные задачи
    completed_tasks = Task.query.filter_by(status='completed').order_by(Task.order).all()
    # Проваленные задачи
    failed_tasks = Task.query.filter_by(status='failed').order_by(Task.order).all()

    return render_template('calendar.html',
                           active_tasks=active_tasks,
                           completed_tasks=completed_tasks,
                           failed_tasks=failed_tasks)


@bp.route('/calendar/add', methods=['GET', 'POST'])
@login_required
def calendar_add():
    # УЖЕ ИСПРАВЛЕНО (правильная проверка)
    if not (current_user.is_admin or current_user.can_manage_roles):
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('main.calendar'))

    form = TaskForm()
    if form.validate_on_submit():
        task = Task(
            title=form.title.data,
            description=form.description.data,
            order=form.order.data,
            is_active=True,
            status='active'
        )
        db.session.add(task)
        db.session.commit()
        flash('Квест добавлен', 'success')
        return redirect(url_for('main.calendar'))
    return render_template('task_form.html', form=form, title='Добавить квест')


@bp.route('/calendar/edit/<int:task_id>', methods=['GET', 'POST'])
@login_required
def calendar_edit(task_id):
    # УЖЕ ИСПРАВЛЕНО
    if not (current_user.is_admin or current_user.can_manage_roles):
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('main.calendar'))

    task = Task.query.get_or_404(task_id)
    form = TaskForm(obj=task)
    if form.validate_on_submit():
        task.title = form.title.data
        task.description = form.description.data
        task.order = form.order.data
        task.is_active = form.is_active.data
        db.session.commit()
        flash('Квест обновлён', 'success')
        return redirect(url_for('main.calendar'))
    return render_template('task_form.html', form=form, title='Редактировать квест')


@bp.route('/calendar/delete/<int:task_id>')
@login_required
def calendar_delete(task_id):
    # УЖЕ ИСПРАВЛЕНО
    if not (current_user.is_admin or current_user.can_manage_roles):
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('main.calendar'))

    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    flash('Квест удалён', 'success')
    return redirect(url_for('main.calendar'))


@bp.route('/toggle_task_status', methods=['POST'])
@login_required
def toggle_task_status():
    # УЖЕ ИСПРАВЛЕНО
    if not (current_user.can_manage_roles or current_user.is_admin):
        return jsonify({'success': False, 'error': 'Недостаточно прав'})

    data = request.get_json()
    task_id = data.get('task_id')
    action = data.get('action')

    task = Task.query.get_or_404(task_id)

    if action == 'complete':
        task.status = 'completed'
    elif action == 'fail':
        task.status = 'failed'
    elif action == 'restore':
        task.status = 'active'

    db.session.commit()
    return jsonify({'success': True})


# ----- Управление ролями -----
@bp.route('/manage_roles')
@login_required
def manage_roles():
    # УЖЕ ИСПРАВЛЕНО
    if not (current_user.can_manage_roles or current_user.is_admin):
        flash('У вас нет прав для управления ролями', 'danger')
        return redirect(url_for('main.participants'))

    users = User.query.all()
    roles = Role.query.order_by(Role.order).all()
    return render_template('manage_roles.html', users=users, roles=roles)


@bp.route('/update_role/<int:user_id>', methods=['POST'])
@login_required
def update_role(user_id):
    # УЖЕ ИСПРАВЛЕНО
    if not (current_user.can_manage_roles or current_user.is_admin):
        flash('У вас нет прав для управления ролями', 'danger')
        return redirect(url_for('main.participants'))

    user = User.query.get_or_404(user_id)
    role_id = request.form.get('role_id')

    if role_id:
        user.role_id = int(role_id)
    else:
        user.role_id = None

    db.session.commit()
    flash(f'Роль пользователя {user.username} обновлена', 'success')
    return redirect(url_for('main.manage_roles'))