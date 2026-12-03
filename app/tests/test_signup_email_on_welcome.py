"""Signup asks for the email on the welcome page, with age and sport.

Strava never shares an email, so new accounts start with a synthetic
strava_<id>@training-monkey.com address. The welcome form collects the real one;
a bad or taken address must leave the user on the form with nothing saved."""

from datetime import datetime, timezone
from unittest import mock

import strava_app

app = strava_app.app


def _logged_in_client(email):
    app.config['TESTING'] = True
    user = mock.Mock(id=77, email=email, is_active=True, is_authenticated=True,
                     is_anonymous=False, is_admin=False,
                     registration_date=datetime.now(timezone.utc), email_modal_dismissals=0)
    patcher = mock.patch.object(strava_app.login_manager, '_user_callback', return_value=user)
    patcher.start()
    client = app.test_client()
    with client.session_transaction() as sess:
        sess['_user_id'] = '77'
        sess['_fresh'] = True
    return client, patcher


FORM = {'age_input': '45', 'primary_sport': 'trail_running'}


def _app_queries(q):
    """SQL the route ran, minus the request logger's api_logs insert."""
    return [c.args[0] for c in q.call_args_list if 'api_logs' not in c.args[0]]


def test_invalid_email_saves_nothing():
    client, patcher = _logged_in_client('strava_1@training-monkey.com')
    try:
        with mock.patch('db_utils.get_db_connection') as conn, \
             mock.patch('db_utils.execute_query') as q:
            resp = client.post('/welcome-stage1', data={**FORM, 'email': 'not-an-email'})
        assert resp.status_code == 302 and resp.headers['Location'].endswith('/welcome-post-strava')
        conn.assert_not_called()
        assert _app_queries(q) == []
    finally:
        patcher.stop()


def test_taken_email_saves_nothing():
    client, patcher = _logged_in_client('strava_1@training-monkey.com')
    try:
        with mock.patch('db_utils.get_db_connection') as conn, \
             mock.patch('db_utils.execute_query', return_value=[{'id': 5}]) as q:
            resp = client.post('/welcome-stage1', data={**FORM, 'email': 'taken@example.com'})
        assert resp.status_code == 302 and resp.headers['Location'].endswith('/welcome-post-strava')
        conn.assert_not_called()
        queries = _app_queries(q)
        assert len(queries) == 1 and queries[0].lstrip().startswith('SELECT')  # only the duplicate check
    finally:
        patcher.stop()


@mock.patch('email_verification.routes.EmailVerificationService')
def test_status_hides_synthetic_email(service_cls):
    service_cls.return_value.is_verified.return_value = False
    service_cls.return_value.get_user_email.return_value = 'strava_1@training-monkey.com'
    client, patcher = _logged_in_client('strava_1@training-monkey.com')
    try:
        data = client.get('/api/check-verification-status').get_json()
    finally:
        patcher.stop()
    assert data['verified'] is False and data['email'] is None


@mock.patch('email_verification.routes.EmailVerificationService')
def test_status_returns_real_unverified_email(service_cls):
    service_cls.return_value.is_verified.return_value = False
    service_cls.return_value.get_user_email.return_value = 'runner@example.com'
    client, patcher = _logged_in_client('runner@example.com')
    try:
        data = client.get('/api/check-verification-status').get_json()
    finally:
        patcher.stop()
    assert data['email'] == 'runner@example.com'
