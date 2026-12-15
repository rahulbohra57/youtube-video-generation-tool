"""Every route that can start paid AI work must reject requests without the admin password."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

PASSWORD = "correct horse battery staple"
TASK = {"headline": "Black holes", "code": "TECH01"}

# (path, json body)
PAID_ROUTES = [
    ("/generate?topic=black+holes", None),
    ("/generate-caption?topic=black+holes", None),
    ("/generate/task", TASK),
    ("/generate/stories-task", TASK),
]


@pytest.fixture
def paid_work():
    """Replace everything a paid route could start, so tests can assert nothing ran."""
    with patch("app.routes.generate._run_pipeline_background") as pipeline, \
         patch("app.routes.generate.generate_shorts_caption", return_value="caption") as caption, \
         patch("app.agents.generator_agent.run") as agent, \
         patch("app.routes.generate.firestore_service.acquire_video_lock", return_value=True) as lock, \
         patch("app.routes.generate.firestore_service.create_or_update_job"):
        yield [pipeline, caption, agent, lock]


def _post(path, body, headers=None):
    from app.main import app
    return TestClient(app).post(path, json=body, headers=headers or {})


@pytest.mark.parametrize("path,body", PAID_ROUTES)
@pytest.mark.parametrize("headers", [{}, {"X-Admin-Secret": ""}, {"X-Admin-Secret": "wrong"}, {"X-Admin-Secret": "pässword".encode("latin-1")}])
def test_missing_or_wrong_password_is_rejected(paid_work, path, body, headers):
    with patch("app.security.ADMIN_DASHBOARD_SECRET", PASSWORD):
        resp = _post(path, body, headers)
    assert resp.status_code == 401
    for mock in paid_work:
        mock.assert_not_called()


@pytest.mark.parametrize("path,body", PAID_ROUTES)
@pytest.mark.parametrize("headers", [{}, {"X-Admin-Secret": ""}, {"X-Admin-Secret": "anything"}])
def test_stays_locked_when_no_password_is_configured(paid_work, path, body, headers):
    with patch("app.security.ADMIN_DASHBOARD_SECRET", ""):
        resp = _post(path, body, headers)
    assert resp.status_code == 503
    for mock in paid_work:
        mock.assert_not_called()


@pytest.mark.parametrize("path,body", PAID_ROUTES)
def test_password_in_url_is_not_accepted(paid_work, path, body):
    """URLs end up in logs and browser history, so only the header counts."""
    sep = "&" if "?" in path else "?"
    with patch("app.security.ADMIN_DASHBOARD_SECRET", "letmein"):
        resp = _post(f"{path}{sep}secret=letmein", body)
    assert resp.status_code == 401


@pytest.mark.parametrize("path,body", PAID_ROUTES)
def test_correct_password_is_accepted(paid_work, path, body):
    with patch("app.security.ADMIN_DASHBOARD_SECRET", PASSWORD):
        resp = _post(path, body, {"X-Admin-Secret": PASSWORD})
    assert resp.status_code == 200


def test_every_generate_route_is_covered():
    """Fails if someone adds a new POST /generate... route without adding it here."""
    from app.main import app
    found = {p for p, ops in app.openapi()["paths"].items() if p.startswith("/generate") and "post" in ops}
    assert found == {path.split("?")[0] for path, _ in PAID_ROUTES}
