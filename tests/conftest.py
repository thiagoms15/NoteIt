import pytest

from app import create_app
from app.extensions import db as _db
from app.models.user import User
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app):
    def _make(email="alice@example.com", password="correcthorsebatterystaple"):
        user = User(email=email)
        user.set_password(password)
        _db.session.add(user)
        _db.session.commit()
        return user, password
    return _make


@pytest.fixture
def login(client):
    def _login(email, password):
        return client.post("/auth/login", data={"email": email, "password": password},
                           follow_redirects=False)
    return _login
