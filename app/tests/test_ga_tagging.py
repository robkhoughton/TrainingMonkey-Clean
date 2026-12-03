"""Google Analytics: every public page carries the GA4 tag, and a new account
fires sign_up exactly once.

The tag lives in templates/_ga_tag.html and is included, never pasted, so a
page added later can't silently go untracked. sign_up is driven by a one-shot
session flag set when the OAuth callback creates the account and popped by the
welcome page, so a reload or a returning user is never counted again."""

from unittest import mock

import pytest

import strava_app
from tests.test_signup_email_on_welcome import _logged_in_client

app = strava_app.app
GA_ID = 'G-DP521017ER'


@pytest.mark.parametrize('path', [
    '/', '/login', '/guide', '/faq', '/tutorials', '/getting-started',
    '/legal/terms', '/legal/privacy', '/legal/disclaimer',
])
def test_public_page_has_one_ga_tag(path):
    app.config['TESTING'] = True
    html = app.test_client().get(path).get_data(as_text=True)
    assert html.count(f'gtag/js?id={GA_ID}') == 1


def _welcome_html(client):
    with mock.patch('db_utils.execute_query', return_value=[{
            'onboarding_completed': False, 'onboarding_step': None,
            'email': 'strava_1@training-monkey.com', 'strava_athlete_id': '1'}]), \
         mock.patch.object(strava_app, 'needs_onboarding', return_value=True), \
         mock.patch('legal_document_versioning.get_current_legal_versions', return_value={}):
        resp = client.get('/welcome-post-strava')
    assert resp.status_code == 200
    return resp.get_data(as_text=True)


def test_sign_up_fires_once_per_new_account():
    client, patcher = _logged_in_client('strava_1@training-monkey.com')
    try:
        with client.session_transaction() as sess:
            sess['ga_sign_up'] = True  # set by the OAuth callback on account creation
        first = _welcome_html(client)
        reload = _welcome_html(client)
    finally:
        patcher.stop()
    assert first.count("gtag('event', 'sign_up'") == 1
    assert "'sign_up'" not in reload
    assert f'gtag/js?id={GA_ID}' in reload


def test_returning_user_never_fires_sign_up():
    client, patcher = _logged_in_client('strava_1@training-monkey.com')
    try:
        html = _welcome_html(client)
    finally:
        patcher.stop()
    assert "'sign_up'" not in html


def test_robots_txt_served_at_root():
    """Crawlers only request /robots.txt; the file in static/ must be served there."""
    app.config['TESTING'] = True
    resp = app.test_client().get('/robots.txt')
    assert resp.status_code == 200
    assert resp.mimetype == 'text/plain'
    body = resp.get_data(as_text=True)
    assert 'Disallow: /dashboard' in body
    assert 'Sitemap: https://yourtrainingmonkey.com/sitemap.xml' in body
