"""Admin and scheduler routes must need their password, and stay locked when none is configured."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from api._shared import require_admin as serverless_require_admin

ADMIN = "admin-password"
SCHEDULER = "scheduler-password"

ADMIN_ROUTES = [
    ("get", "/admin"),
    ("get", "/admin/metrics/summary"),
    ("get", "/admin/metrics/jobs"),
    ("get", "/admin/metrics/failures"),
    ("post", "/admin/metrics/refresh-social"),
]
SCHEDULER_ROUTES = [
    ("post", "/research/run"),
    ("post", "/research/update-analytics"),
    ("post", "/research/refresh-youtube-auth"),
    ("post", "/research/daily-digest"),
    ("post", "/stories/run"),
    ("post", "/stories/daily-digest"),
]
ALL_ROUTES = [(m, p, "X-Admin-Secret") for m, p in ADMIN_ROUTES] + \
             [(m, p, "X-Scheduler-Secret") for m, p in SCHEDULER_ROUTES]


@pytest.fixture(autouse=True)
def private_work():
    """Replace what these routes would do, so tests never start real work."""
    with patch("app.routes.admin.firestore_service") as admin_db, \
         patch("app.routes.admin.youtube_service") as admin_yt, \
         patch("app.routes.research.lead_researcher") as researcher, \
         patch("app.routes.research.firestore_service") as research_db, \
         patch("app.services.youtube_service.refresh_all_tokens", return_value={}) as tokens, \
         patch("app.agents.story_researcher.run", return_value="id") as story, \
         patch("app.routes.stories._send_stories_daily_digest") as digest:
        admin_db.list_recent_jobs.return_value = []
        researcher.run.return_value = "batch"
        research_db.list_recent_jobs.return_value = []
        yield [admin_db, admin_yt, researcher, research_db, tokens, story, digest]


def _call(method, path, headers=None):
    from app.main import app
    return TestClient(app).request(method, path, headers=headers or {})


def _passwords(admin, scheduler):
    return patch.multiple("app.security", ADMIN_DASHBOARD_SECRET=admin, SCHEDULER_SECRET=scheduler)


@pytest.mark.parametrize("method,path,header", ALL_ROUTES)
@pytest.mark.parametrize("value", [None, "", "anything"])
def test_locked_when_no_password_is_configured(private_work, method, path, header, value):
    with _passwords("", ""):
        resp = _call(method, path, {} if value is None else {header: value})
    assert resp.status_code == 503
    for mock in private_work:
        assert mock.mock_calls == []


@pytest.mark.parametrize("method,path,header", ALL_ROUTES)
@pytest.mark.parametrize("value", [None, "", "wrong"])
def test_missing_or_wrong_password_is_rejected(private_work, method, path, header, value):
    with _passwords(ADMIN, SCHEDULER):
        resp = _call(method, path, {} if value is None else {header: value})
    assert resp.status_code == 403
    for mock in private_work:
        assert mock.mock_calls == []


@pytest.mark.parametrize("method,path", SCHEDULER_ROUTES + [r for r in ADMIN_ROUTES if "summary" not in r[1] and "refresh" not in r[1]])
def test_correct_password_is_accepted(method, path):
    with _passwords(ADMIN, SCHEDULER):
        resp = _call(method, path, {"X-Admin-Secret": ADMIN, "X-Scheduler-Secret": SCHEDULER})
    assert resp.status_code == 200


def test_dashboard_link_with_password_still_works():
    with _passwords(ADMIN, SCHEDULER):
        assert _call("get", f"/admin?secret={ADMIN}").status_code == 200


def test_every_admin_and_scheduler_route_is_covered():
    """Fails if someone adds a new route without adding it here."""
    from app.main import app
    found = {(m, p) for p, ops in app.openapi()["paths"].items() for m in ops
             if p.startswith(("/admin", "/research", "/stories"))}
    assert found == set(ADMIN_ROUTES + SCHEDULER_ROUTES)


def test_serverless_admin_check_is_locked_without_a_password():
    assert serverless_require_admin({}, {}, "") is False
    assert serverless_require_admin({"x-admin-secret": ""}, {"secret": [""]}, "") is False


def test_serverless_admin_check_accepts_only_the_right_password():
    assert serverless_require_admin({"x-admin-secret": ADMIN}, {}, ADMIN) is True
    assert serverless_require_admin({}, {"secret": [ADMIN]}, ADMIN) is True
    assert serverless_require_admin({"x-admin-secret": "wrong"}, {}, ADMIN) is False
