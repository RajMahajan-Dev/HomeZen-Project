import os
import shutil
from datetime import datetime, timedelta

from flask import Flask
from flask_login import LoginManager
from werkzeug.security import generate_password_hash

from models import Client, Order, Proffessional, Review, Service, User, db

LoginManager = LoginManager()


def _database_uri(app):
    # Vercel's filesystem is read-only except /tmp, so run from a copy of
    # the committed demo database there. Local runs keep the original file.
    if os.environ.get('VERCEL'):
        target = '/tmp/homezen.db'
        if not os.path.exists(target):
            source = os.path.join(app.root_path, 'instance', 'db.sqlite3')
            if os.path.exists(source):
                shutil.copyfile(source, target)
        return 'sqlite:///' + target
    return 'sqlite:///db.sqlite3'


def _ensure_user(handle, name, email, role):
    user = User.query.filter_by(user_handle=handle).first()
    if user is None:
        password = 'admin1122' if role == 3 else 'homezen123'
        user = User(
            user_name=name,
            user_handle=handle,
            user_password=generate_password_hash(
                password, method='pbkdf2:sha256:10000', salt_length=8),
            user_email=email,
            user_role=role,
        )
        db.session.add(user)
        db.session.commit()
    elif ':1000000$' in (user.user_password or ''):
        password = 'admin1122' if role == 3 else 'homezen123'
        user.user_password = generate_password_hash(
            password, method='pbkdf2:sha256:10000', salt_length=8)
        db.session.commit()
    return user


def _seed_demo():
    """Demo accounts shown on the login page, seeded only if missing."""
    _ensure_user('admin', 'Admin', 'admin@contact.us', 3)
    client_user = _ensure_user(
        'demo_client', 'Demo Client', 'demo_client@homezen.app', 1)
    pro_user = _ensure_user(
        'demo_pro', 'Demo Professional', 'demo_pro@homezen.app', 2)

    if not Client.query.filter_by(client_user_id=client_user.user_id).first():
        db.session.add(Client(
            client_user_id=client_user.user_id,
            client_bio='Demo client account for recruiters',
            client_email=client_user.user_email,
            client_location='Pune',
            client_total_spend=1200,
            client_pincode='411033',
        ))
    if not Proffessional.query.filter_by(
            proffessional_user_id=pro_user.user_id).first():
        db.session.add(Proffessional(
            proffessional_user_id=pro_user.user_id,
            proffessional_company_name='HomeZen Demo Services',
            proffessional_email=pro_user.user_email,
            proffessional_description='Demo professional for recruiters',
            proffessional_Service_type='Home Cleaning',
            proffessional_years_of_experience=5,
            proffessional_location='Pune',
            proffessional_pincode='411033',
            proffessional_rating=4.8,
        ))
    db.session.commit()

    services = Service.query.filter_by(
        service_proffessional_id=pro_user.user_id).all()
    if not services:
        services = [
            Service(
                service_proffessional_id=pro_user.user_id,
                service_name='Demo Deep Home Cleaning',
                service_description='Full home deep cleaning by trained professionals',
                service_price=1499,
                service_photo='static/Clean.jpg',
            ),
            Service(
                service_proffessional_id=pro_user.user_id,
                service_name='Demo Kitchen Cleaning',
                service_description='Kitchen degreasing, countertops and sanitizing',
                service_price=799,
                service_photo='static/Clean.jpg',
            ),
        ]
        db.session.add_all(services)
        db.session.commit()

    if not Order.query.filter_by(order_client_id=client_user.user_id).first():
        now = datetime.now()
        orders = [
            Order(
                order_service_id=services[0].service_id,
                order_client_id=client_user.user_id,
                order_proffessional_id=pro_user.user_id,
                order_name=services[0].service_name,
                order_status='Completed',
                order_date_created=now - timedelta(days=6),
                order_date_accepted=now - timedelta(days=5),
                order_date_completed=now - timedelta(days=5),
                order_payment_amount=services[0].service_price,
            ),
            Order(
                order_service_id=services[1].service_id,
                order_client_id=client_user.user_id,
                order_proffessional_id=pro_user.user_id,
                order_name=services[1].service_name,
                order_status='Accepted',
                order_date_created=now - timedelta(days=1),
                order_date_accepted=now - timedelta(hours=12),
                order_payment_amount=services[1].service_price,
            ),
            Order(
                order_service_id=services[0].service_id,
                order_client_id=client_user.user_id,
                order_proffessional_id=pro_user.user_id,
                order_name=services[0].service_name,
                order_status='Not Accepted',
                order_date_created=now - timedelta(hours=3),
                order_payment_amount=services[0].service_price,
            ),
        ]
        db.session.add_all(orders)
        db.session.commit()
        db.session.add(Review(
            review_order_id=orders[0].order_id,
            review_rating=5,
            review_comment='Excellent cleaning, very professional demo service',
        ))
        db.session.commit()


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'secretkey')
    app.config['SQLALCHEMY_DATABASE_URI'] = _database_uri(app)
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=300)
    app.config['SESSION_COOKIE_SECURE'] = bool(os.environ.get('VERCEL'))

    db.init_app(app)
    LoginManager.init_app(app)

    with app.app_context():
        db.create_all()
        _seed_demo()

    @LoginManager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from routes import auth as auth_blueprint
    app.register_blueprint(auth_blueprint)

    from routes import routes as main_blueprint
    app.register_blueprint(main_blueprint)

    return app


app = create_app()
