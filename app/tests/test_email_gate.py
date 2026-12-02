"""The email gate must block app API routes for synthetic-email users past the
grace period, but never the route that resolves the block (/collect-email saves
the address through /api/user/update-email). Regression: the gate covered its own
escape route, so 58 users were permanently locked out."""

from datetime import datetime, timedelta, timezone
from unittest import mock

import strava_app


class _User:
    is_authenticated = True
    is_admin = False
    email_modal_dismissals = 0

    def __init__(self, email, days_registered):
        self.id = 58
        self.email = email
        self.registration_date = datetime.now(timezone.utc) - timedelta(days=days_registered)


def _gate(path, user):
    with strava_app.app.test_request_context(path, method='POST'):
        with mock.patch('strava_app.current_user', user):
            return strava_app.enforce_email_gate_on_api()


BLOCKED = _User('strava_123@training-monkey.com', days_registered=432)


def test_blocked_user_can_reach_update_email():
    assert _gate('/api/user/update-email', BLOCKED) is None


def test_blocked_user_is_still_blocked_from_app_api():
    for path in ('/api/training-data', '/api/journal', '/api/user/send-verification'):
        resp, status = _gate(path, BLOCKED)
        assert status == 403, path
        assert resp.get_json()['error'] == 'email_required'


def test_grace_period_user_not_blocked():
    assert _gate('/api/training-data', _User('strava_123@training-monkey.com', 3)) is None


def test_real_email_user_not_blocked():
    assert _gate('/api/training-data', _User('runner@example.com', 432)) is None
