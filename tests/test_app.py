from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
URL = '/api/v1/articles'


def headers(role):
    return {'X-Role': role, 'X-Actor': role}


def create():
    response = client.post(URL, headers=headers('author'), json={
        'title': 'Заголовок', 'text': 'Текст статьи', 'author_name': 'Автор теста',
    })
    assert response.status_code == 201
    return response.json()


def act(id, action, role, **data):
    return client.post(f'{URL}/{id}/actions/{action}', headers=headers(role), json=data)


def test_create():
    article = create()
    assert article['status'] == 'published'
    assert article['number'].startswith('ART-')
    assert client.get(f"{URL}/{article['id']}").json() == article
    history = client.get(f"{URL}/{article['id']}/history").json()
    assert len(history) == 1
    assert history[0]['action'] == 'create'
    assert history[0]['from_status'] is None
    assert history[0]['to_status'] == 'draft'
    listed = client.get(URL, params=[('status', 'draft'), ('status', 'ready'), ('author_name', 'Автор теста'), ('limit', 1)]).json()
    assert listed['total'] >= 1 and len(listed['items']) == 1


def test_transitions():
    first = create()['id']
    assert act(first, 'submit', 'author').json()['status'] == 'on_review'
    assert act(first, 'request_revision', 'editor').json()['status'] == 'revision'
    assert act(first, 'submit', 'author', text='Исправленный текст').json()['text'] == 'Исправленный текст'
    assert act(first, 'send_check', 'editor').json()['status'] == 'checking'
    assert act(first, 'proofread', 'proofreader', proofreading_result='approved').json()['status'] == 'checking'
    assert act(first, 'proofread', 'proofreader', proofreading_result='approved').status_code == 422
    assert act(first, 'legal_check', 'lawyer', legal_result='approved').json()['status'] == 'ready'
    assert act(first, 'publish', 'editor').json()['status'] == 'published'
    assert len(client.get(f'{URL}/{first}/history').json()) == 8
    second = create()['id']
    act(second, 'submit', 'author')
    act(second, 'send_check', 'editor')
    assert act(second, 'legal_check', 'lawyer', legal_result='rejected').json()['status'] == 'checking'
    assert act(second, 'proofread', 'proofreader', proofreading_result='approved').json()['status'] == 'rejected'
    third = create()['id']
    act(third, 'submit', 'author')
    act(third, 'request_revision', 'editor')
    assert act(third, 'expire', 'system').json()['status'] == 'expired'


def test_invalid_action():
    id = create()['id']
    response = act(id, 'publish', 'editor')
    assert response.status_code == 409
    assert response.json()['error'] == 'invalid_action'
    assert len(client.get(f'{URL}/{id}/history').json()) == 1


def test_wrong_role():
    id = create()['id']
    assert client.get(f'{URL}/{id}/actions', headers=headers('editor')).json() == []
    assert client.get(f'{URL}/{id}/actions', headers=headers('author')).json() == ['submit']
    response = act(id, 'submit', 'editor')
    assert response.status_code == 403
    assert response.json()['error'] == 'forbidden'


def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok', 'db': 'ok'}
