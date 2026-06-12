import pytest
import json
import os
import tempfile
from app import create_app


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    tmpdir = tempfile.mkdtemp()
    app.config['DATABASE'] = os.path.join(tmpdir, 'test.db')
    app.config['MODEL_DIR'] = os.path.join(tmpdir, 'models')
    with app.app_context():
        from app.database import init_db
        init_db()
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, login_user='admin', password='admin123'):
    return client.post('/auth/login', data={
        'login': login_user,
        'password': password
    }, follow_redirects=True)


def test_index_redirect(client):
    resp = client.get('/')
    assert resp.status_code == 302


def test_login_page(client):
    resp = client.get('/auth/login')
    assert resp.status_code == 200


def test_login_success(client):
    resp = login(client)
    assert resp.status_code == 200


def test_news_page_authenticated(client):
    login(client)
    resp = client.get('/news')
    assert resp.status_code == 200


def test_predict_page(client):
    login(client)
    resp = client.get('/predict')
    assert resp.status_code == 200


def test_api_predict_no_model(client):
    login(client)
    resp = client.post('/api/predict',
                       content_type='application/json',
                       data=json.dumps({'text': 'Test news'}))
    assert resp.status_code == 400


def test_api_news(client):
    resp = client.get('/api/news')
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert isinstance(data, list)


def test_api_audit(client):
    login(client)
    resp = client.get('/api/audit')
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert isinstance(data, list)
