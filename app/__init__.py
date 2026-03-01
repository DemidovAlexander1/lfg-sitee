from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_socketio import SocketIO
from config import Config
import os

db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Создаём папку для загрузок, если её нет
    if not os.path.exists(Config.UPLOAD_FOLDER):
        os.makedirs(Config.UPLOAD_FOLDER)

    db.init_app(app)
    login_manager.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    login_manager.login_view = 'main.login'

    from app import routes, models, events
    app.register_blueprint(routes.bp)

    with app.app_context():
        db.create_all()

        # ----- СБРОС СТАТУСОВ ОНЛАЙН -----
        from app.models import User
        User.query.update({User.is_online: False})
        db.session.commit()

        # ----- СОЗДАНИЕ РОЛЕЙ -----
        from app.models import Role
        from werkzeug.security import generate_password_hash
        roles_data = [
            {'name': 'Админ',
             'description': 'Администратор сайта. Управляет всем контентом, имеет доступ ко всем функциям.',
             'order': 0},
            {'name': 'Дон', 'description': 'Глава семьи. Руководит всем. Принимает окончательные решения. Контролирует казну и стратегию. Имеет право вето на любое решение. Назначает и снимает руководство.', 'order': 1},
            {'name': 'Заместитель Дона', 'description': 'Правая рука. Командует, когда Дона нет. Курирует все операции. Следит за дисциплиной. Докладывает Дону обо всём. Исполняет особые поручения.', 'order': 2},
            {'name': 'Консильери', 'description': 'Советник. Отвечает за стратегию и дипломатию. Решает конфликты внутри семьи. Ведет переговоры с союзниками. Анализирует риски. Даёт рекомендации Дону.', 'order': 3},
            {'name': 'Капореджиме', 'description': 'Командир подразделения. Командует группой солдат. Планирует и проводит операции. Отвечает за свою территорию. Обучает новичков. Докладывает Заместителю.', 'order': 4},
            {'name': 'Солдат', 'description': 'Боец. Участвует в операциях. Выполняет приказы командиров. Защищает семью. Собирает информацию на улицах. Помогает новичкам.', 'order': 5},
            {'name': 'Испытуемый', 'description': 'Новичок на испытании. Выполняет мелкие поручения. Доказывает свою полезность. Учится правилам семьи. Находится под наблюдением. Ещё не имеет голоса.', 'order': 6},
            {'name': 'Друг', 'description': 'Внешний союзник. Помогает семье (информация, ресурсы). Пользуется нашей защитой. Не участвует в делах семьи. Не знает наших секретов. Может стать Испытуемым.', 'order': 7},
            {'name': 'Кандидат', 'description': 'Желающий вступить. Проявил интерес. Ждёт решения. Собирает информацию о нас. Проходит первичный отбор. Либо станет Испытуемым, либо уйдёт.', 'order': 8},
        ]
        for rd in roles_data:
            role = Role.query.filter_by(name=rd['name']).first()
            if not role:
                role = Role(**rd)
                db.session.add(role)
        db.session.commit()

        # ----- СОЗДАНИЕ ПОЛЬЗОВАТЕЛЕЙ -----
        admin_role = Role.query.filter_by(name='Дон').first()
        admin_site_role = Role.query.filter_by(name='Админ').first()

        # 1. Администратор сайта (отдельный пользователь с ролью Админ)
        if admin_site_role and not User.query.filter_by(username='site_admin').first():
            site_admin = User(
                username='site_admin',
                email='site_admin@example.com',
                password_hash=generate_password_hash('admin123'),
                role_id=admin_site_role.id,
                is_admin=True,
                can_manage_roles=True
            )
            db.session.add(site_admin)
            print("Администратор сайта создан")

        # 2. Дон (Marco Gonzalez)
        if admin_role and not User.query.filter_by(username='Marco Gonzalez').first():
            marco = User(
                username='Marco Gonzalez',
                email='marco.gonzalez@family.com',
                password_hash=generate_password_hash('don123'),
                role_id=admin_role.id,
                is_admin=False,  # Не админ сайта
                can_manage_roles=True  # Но может управлять контентом и ролями
            )
            db.session.add(marco)
            print("Marco Gonzalez (Дон) создан")

        # 3. Данте Гонзалез
        if not User.query.filter_by(username='Dante Gonzalez').first():
            dante = User(
                username='Dante Gonzalez',
                email='dante.gonzalez@family.com',
                password_hash=generate_password_hash('dante123'),
                role_id=admin_role.id if admin_role else None,
                is_admin=False,
                can_manage_roles=True  # Данте тоже может управлять
            )
            db.session.add(dante)
            print("Dante Gonzalez создан")

        db.session.commit()

        # ----- ЛЕГЕНДА -----
        from app.models import LegendSection
        legend_sections = [
            {
                'title': 'Детство',
                'content': 'Марко Гонзалез родился в тихом провинциальном городке Италии. Его детство во многом было похоже на детство других детей того времени: игры на улицах с друзьями, шумные дворы, простые радости и первые мечты. Он ходил в детский сад, позже — в школу, где быстро проявил себя как сообразительный и любознательный ребёнок. С ранних лет Марко отличался быстрой обучаемостью. Его всегда тянуло к технике, особенно к автомобилям. Он мог часами рассматривать машины на улицах, читать журналы, изучать книги, посвящённые устройству двигателей и ремонту. Уже в детстве он мечтал стать автомехаником и открыть собственную мастерскую. Даже название для неё он придумал заранее — «La Familia Gonzalez». Для Марко это было не просто красивое имя, а символ будущего дела, которое будет основано на доверии и семейных узах. Судьба оказалась к нему благосклонной. Отец одного из его друзей, Джованни, заметил интерес Марко к автомобилям. Джованни был опытным механиком и владел небольшим гаражом. Он начал брать Марко с собой, показывать основы работы, учить обращаться с инструментами, объяснять, как устроены машины и где искать неисправности. Для Марко это стало настоящей школой жизни. Когда Марко исполнилось 15 лет, Джованни решил взять его под своё крыло. Он стал для него наставником и в каком-то смысле заменил отца, которого Марко никогда не знал. Именно благодаря Джованни мечта о собственной мастерской стала для Марко ещё более реальной. По его рекомендации Марко устроился работать в мастерскую, где проработал до 17 лет. В мастерской Марко познакомился с новыми людьми, среди которых были Мерино и Бенито. Эти знакомства сыграли важную роль в его дальнейшей судьбе. Через них Марко постепенно начал узнавать другой, более жёсткий мир, где ценились сила, верность и умение держать слово.',
                'period': 'childhood',
                'order': 1
            },
            {
                'title': 'Юность',
                'content': 'Именно через новых знакомых жизнь Марко и его брата Данте изменилась навсегда. Их приняли в так называемую семью Касамоника. Став друзьями этой семьи, братья всё глубже погружались в криминальный мир. Для Марко это было непростым выбором, но он видел в этом возможность обеспечить семью и добиться уважения, которого всегда не хватало. Марко начал подначивать Данте создать собственную семью, но уже за пределами Италии. Его взгляд всё чаще обращался к штату Сан-Андреас — месту, где, по его мнению, можно было начать всё с чистого листа. С 18 до 19 лет Марко действовал в интересах семьи, строго выполняя указания старших и не позволяя себе ослушаться. В 20 лет произошло событие, которое стало поворотным. Их друг Мерино предупредил братьев о надвигающейся опасности. У них не было времени на раздумья — нужно было срочно уезжать. Так Марко и Данте оказались в штате Сан-Андреас, оставив позади прошлую жизнь. Со временем напряжение вокруг братьев Гонзалез начало нарастать. Их активность, амбиции и всё более частые разговоры о самостоятельности не остались незамеченными. Внутри семьи Касамоника всегда ценили верность, но любые намёки на отделение воспринимались как потенциальную угрозу. Мерино попытался предупредить их, но был убит. Смерть друга стала тяжёлым уроком, который показал, что в мире, где верность проверяется кровью, нельзя полагаться на пустые обещания. После этого сомнений больше не осталось. Под покровом ночи они начали готовиться к отъезду. Марко продал всё, что могло их выдать, уничтожил старые связи и документы. Данте использовал свои контакты, чтобы организовать безопасный маршрут. Решение было принято — они покинут Италию.',
                'period': 'youth',
                'order': 2
            },
            {
                'title': 'Взрослая жизнь',
                'content': 'Новая жизнь в Сан-Андреас встретила братьев равнодушно. Первые месяцы были самыми тяжёлыми: денег не хватало, доверять было некому, а каждый день требовал постоянной борьбы за выживание. Они брались за любую работу, чтобы удержаться на плаву, и одновременно строили планы на будущее — мечта о создании собственной семьи La Familia Gonzalez оставалась главной целью. Марко начал официально регистрировать La Familia Gonzalez, формируя её структуру, проверяя людей и устанавливая внутренние правила. Пока семья существовала лишь на бумаге и в намерениях, Марко и Данте осторожно подбирали тех, кому можно доверять. Каждый шаг планировался тщательно, чтобы новая организация стала крепкой и устоявшейся, когда придёт время действовать.',
                'period': 'adulthood',
                'order': 3
            },
            {
                'title': 'Настоящее время',
                'content': 'На данный момент La Familia Gonzalez находится на стадии становления. Семья официально зарегистрирована, но ещё не полностью функционирует — Марко и Данте продолжают формировать круг доверенных людей, устанавливать правила и проверять кандидатов. Каждое новое решение, каждая проверка — шаг к тому, чтобы La Familia Gonzalez стала не просто формальной группировкой, а настоящей семьёй, основанной на верности, ответственности и доверии.',
                'period': 'present',
                'order': 4
            }
        ]
        for sd in legend_sections:
            section = LegendSection.query.filter_by(title=sd['title']).first()
            if not section:
                section = LegendSection(**sd)
                db.session.add(section)
        db.session.commit()

        # ----- ФОТО ДЛЯ ЛЕГЕНДЫ -----
        childhood = LegendSection.query.filter_by(period='childhood').first()
        if childhood and not childhood.image_filename:
            childhood.image_filename = 'detstvo.png'
        youth = LegendSection.query.filter_by(period='youth').first()
        if youth and not youth.image_filename:
            youth.image_filename = 'yunost.png'
        adulthood = LegendSection.query.filter_by(period='adulthood').first()
        if adulthood and not adulthood.image_filename:
            adulthood.image_filename = 'vzroslaya.png'
        present = LegendSection.query.filter_by(period='present').first()
        if present and not present.image_filename:
            present.image_filename = 'nastoyaschee.png'
        db.session.commit()

    return app, socketio

@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))