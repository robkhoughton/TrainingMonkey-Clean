"""The emailed verification link must not verify or log in on GET.

Regression: Microsoft 365's link scanner opened the link (two parallel GETs from a
Microsoft IP, 18 s after sending), verified the address and was given a logged-in
session as the user. GET now only renders a confirm page. The person's click (a
POST, which scanners don't send) verifies and logs them in: Strava-created
accounts have no password they know, so sending them to /login was a dead end."""

from unittest import mock

import strava_app

app = strava_app.app


def _client():
    app.config['TESTING'] = True
    return app.test_client()


@mock.patch('email_verification.routes.EmailVerificationService')
def test_get_renders_confirm_page_and_changes_nothing(service_cls):
    resp = _client().get('/verify-email?token=abc123')
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert 'method="POST"' in body and 'value="abc123"' in body
    service_cls.return_value.verify_email_token.assert_not_called()


@mock.patch('email_verification.routes.User')
@mock.patch('email_verification.routes.EmailVerificationService')
def test_post_verifies_logs_in_and_continues_into_app(service_cls, user_cls):
    service_cls.return_value.verify_email_token.return_value = (True, 58, None)
    user = mock.Mock(id=58, is_active=True, is_authenticated=True, is_anonymous=False)
    user.get_id.return_value = '58'
    user_cls.get.return_value = user
    client = _client()
    resp = client.post('/verify-email', data={'token': 'abc123'})
    service_cls.return_value.verify_email_token.assert_called_once_with('abc123')
    user_cls.get.assert_called_once_with(58)
    assert resp.status_code == 302 and resp.headers['Location'].endswith('/welcome-post-strava')
    with client.session_transaction() as sess:
        assert sess.get('_user_id') == '58'


@mock.patch('email_verification.routes.EmailVerificationService')
def test_post_with_bad_token_goes_to_login(service_cls):
    service_cls.return_value.verify_email_token.return_value = (False, None, 'Invalid verification token')
    resp = _client().post('/verify-email', data={'token': 'nope'})
    assert resp.status_code == 302 and resp.headers['Location'].endswith('/login')
