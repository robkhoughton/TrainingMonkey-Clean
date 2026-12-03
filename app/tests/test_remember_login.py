"""Sign-in survives a browser restart.

Without Flask-Login's remember cookie the session ended when the browser closed,
and every return meant a Strava round trip. A login sets the remember cookie;
logout clears it."""

from unittest import mock

import strava_app

app = strava_app.app


def _cookie(client, name):
    return client.get_cookie(name)


def test_password_login_sets_remember_cookie_and_logout_clears_it():
    app.config['TESTING'] = True
    user = mock.Mock(id=1, is_active=True, is_authenticated=True, is_anonymous=False)
    user.get_id.return_value = '1'
    user.check_password.return_value = True
    client = app.test_client()
    with mock.patch.object(strava_app.User, 'get_by_email', return_value=user):
        resp = client.post('/login', data={'email': 'a@b.c', 'password': 'x'})
    assert resp.status_code == 302
    assert _cookie(client, 'remember_token') is not None

    with mock.patch.object(strava_app.login_manager, '_user_callback', return_value=user):
        client.get('/logout')
    assert _cookie(client, 'remember_token') is None


def test_signin_entry_points_skip_strava_consent_for_returning_athletes():
    app.config['TESTING'] = True
    client = app.test_client()
    with mock.patch.dict('os.environ', {'STRAVA_CLIENT_ID': '123'}):
        for path in ('/auth/strava', '/auth/strava-signup'):
            resp = client.get(path)
            assert resp.status_code == 302, path
            assert 'approval_prompt=auto' in resp.headers['Location'], path
