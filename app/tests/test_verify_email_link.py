"""The emailed verification link verifies on open but never logs anyone in.

History: Microsoft 365's link scanner opens every emailed link (two parallel GETs
from a Microsoft IP, ~20 s after sending). When the link logged the opener in, the
scanner got a session as the user. A confirm button stopped that but added a
screen to every signup. Now opening the link verifies the address (all a scanner
can prove is that the mail arrived, which is what verification is for) and grants
no session: the signup browser continues into the app, any other browser gets a
"verified" page while the signup window's pending page moves on by itself."""

from unittest import mock

import strava_app

app = strava_app.app


def _client():
    app.config['TESTING'] = True
    return app.test_client()


@mock.patch('email_verification.routes.EmailVerificationService')
def test_link_from_another_browser_verifies_without_logging_in(service_cls):
    service_cls.return_value.verify_email_token.return_value = (True, 58, None)
    client = _client()
    resp = client.get('/verify-email?token=abc123')
    service_cls.return_value.verify_email_token.assert_called_once_with('abc123')
    assert resp.status_code == 200
    assert 'Email verified' in resp.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert '_user_id' not in sess


@mock.patch('email_verification.routes.EmailVerificationService')
def test_link_in_signup_browser_continues_into_app(service_cls):
    service_cls.return_value.verify_email_token.return_value = (True, 58, None)
    user = mock.Mock(id=58, is_active=True, is_authenticated=True, is_anonymous=False)
    with mock.patch.object(strava_app.login_manager, '_user_callback', return_value=user):
        client = _client()
        with client.session_transaction() as sess:
            sess['_user_id'] = '58'
            sess['_fresh'] = True
        resp = client.get('/verify-email?token=abc123')
    assert resp.status_code == 302 and resp.headers['Location'].endswith('/welcome-post-strava')


@mock.patch('email_verification.routes.EmailVerificationService')
def test_bad_token_goes_to_login(service_cls):
    service_cls.return_value.verify_email_token.return_value = (False, None, 'Invalid verification token')
    resp = _client().get('/verify-email?token=nope')
    assert resp.status_code == 302 and resp.headers['Location'].endswith('/login')


def test_second_open_of_link_still_succeeds():
    """The scanner verifies first; the person's later click must not say 'invalid'."""
    from email_verification import core
    with mock.patch('db_utils.execute_query') as q:
        q.return_value = [{'id': 58, 'email': 'a@b.c', 'email_verified': True,
                           'email_verification_expires_at': None}]
        assert core.verify_token('abc123') == (True, 58, None)
        assert q.call_count == 1  # no UPDATE when already verified
