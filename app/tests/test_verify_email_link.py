"""The emailed verification link must not verify or log in on GET.

Regression: Microsoft 365's link scanner opened the link (two parallel GETs from a
Microsoft IP, 18 s after sending), verified the address and was given a logged-in
session as the user. GET now only renders a confirm page; the POST verifies and
never creates a session."""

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


@mock.patch('email_verification.routes.EmailVerificationService')
def test_post_verifies_without_logging_in(service_cls):
    service_cls.return_value.verify_email_token.return_value = (True, 58, None)
    with mock.patch('flask_login.utils.login_user') as login_user:
        client = _client()
        resp = client.post('/verify-email', data={'token': 'abc123'})
    service_cls.return_value.verify_email_token.assert_called_once_with('abc123')
    login_user.assert_not_called()
    assert resp.status_code == 302 and resp.headers['Location'].endswith('/login')
    with client.session_transaction() as sess:
        assert '_user_id' not in sess


@mock.patch('email_verification.routes.EmailVerificationService')
def test_post_with_bad_token_goes_to_login(service_cls):
    service_cls.return_value.verify_email_token.return_value = (False, None, 'Invalid verification token')
    resp = _client().post('/verify-email', data={'token': 'nope'})
    assert resp.status_code == 302 and resp.headers['Location'].endswith('/login')
