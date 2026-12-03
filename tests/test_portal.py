from app.db import get_db


def test_home_page_shows_demo_identity_switcher(client):
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Demo sign-in — synthetic users" in body
    assert "Ana Ruiz" in body
    assert "Dr. Priya Lee" in body


def test_sign_in_as_patient_sets_identity(client, sign_in):
    response = sign_in("patient:1")
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session["role"] == "patient"
        assert session["user_id"] == 1
    assert "Signed in as <strong>Ana Ruiz</strong>" in client.get("/").get_data(as_text=True)


def test_unknown_identity_is_rejected(client, sign_in):
    assert sign_in("patient:999").status_code == 400
    assert sign_in("admin:1").status_code == 400


def test_clinician_results_lists_all_results(client, sign_in):
    sign_in("clinician:1")
    response = client.get("/clinician/results")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert body.count('data-label="Test"') == 6
    assert "Pending review" in body
    assert "Released" in body
    assert body.count('class="btn btn-small btn-release"') == 2
    assert 'action="/clinician/results/3/release"' in body


def test_patient_cannot_open_clinician_results(client, sign_in):
    sign_in("patient:1")
    assert client.get("/clinician/results").status_code == 403


def test_anonymous_user_is_sent_to_sign_in(client):
    response = client.get("/clinician/results")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def _audit_rows(app):
    with app.app_context():
        return get_db().execute(
            """
            SELECT timestamp, actor_id, actor_role, action, patient_id, result_id
            FROM audit_events
            ORDER BY id
            """
        ).fetchall()


def test_patient_sees_only_own_released_results_and_pending_count(client, sign_in, app):
    sign_in("patient:1")
    response = client.get("/my/results")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Hemoglobin A1c" in body
    assert "LDL Cholesterol" in body
    assert "Creatinine" not in body
    assert "7.2" not in body
    assert "TSH" not in body
    assert "2.1" not in body
    assert "1 result is awaiting clinician review" in body

    events = _audit_rows(app)
    assert [(event["action"], event["patient_id"], event["result_id"]) for event in events] == [
        ("view", 1, 1),
        ("view", 1, 2),
        ("view", 1, 3),
    ]
    assert all(event["actor_id"] == 1 and event["actor_role"] == "patient" for event in events)


def test_patient_result_detail_is_own_released_result_only(client, sign_in, app):
    sign_in("patient:1")

    detail = client.get("/my/results/1")
    assert detail.status_code == 200
    assert "5.6" in detail.get_data(as_text=True)
    assert client.get("/my/results/4").status_code == 404
    assert client.get("/my/results/3").status_code == 404

    events = _audit_rows(app)
    assert [(event["action"], event["result_id"]) for event in events] == [("view", 1)]


def test_clinician_can_release_pending_result_and_release_is_audited(client, sign_in, app):
    sign_in("clinician:1")
    response = client.post("/clinician/results/3/release")

    assert response.status_code == 302
    with app.app_context():
        result = get_db().execute(
            "SELECT status, released_by, released_at FROM lab_results WHERE id = ?", (3,)
        ).fetchone()
    assert result["status"] == "released"
    assert result["released_by"] == 1
    assert result["released_at"]

    events = _audit_rows(app)
    assert len(events) == 1
    assert events[0]["actor_id"] == 1
    assert events[0]["actor_role"] == "clinician"
    assert events[0]["action"] == "release"
    assert events[0]["patient_id"] == 1
    assert events[0]["result_id"] == 3


def test_patients_cannot_release_or_view_clinician_audit(client, sign_in, app):
    sign_in("patient:1")

    assert client.post("/clinician/results/3/release").status_code == 403
    assert client.get("/clinician/audit").status_code == 403

    with app.app_context():
        result = get_db().execute(
            "SELECT status, released_by, released_at FROM lab_results WHERE id = ?", (3,)
        ).fetchone()
    assert tuple(result) == ("pending_review", None, None)
    assert _audit_rows(app) == []


def test_clinician_can_view_audit_but_patients_cannot(client, sign_in):
    sign_in("clinician:1")
    assert client.get("/clinician/audit").status_code == 200

    sign_in("patient:1")
    assert client.get("/clinician/audit").status_code == 403


def test_clinician_results_view_is_audited_and_shown_in_audit_trail(
    client, sign_in, app
):
    sign_in("clinician:1")

    assert client.get("/clinician/results").status_code == 200
    response = client.get("/clinician/audit")
    assert response.status_code == 200
    assert "clinician" in response.get_data(as_text=True)

    events = _audit_rows(app)
    assert len(events) == 6
    assert all(
        event["actor_id"] == 1
        and event["actor_role"] == "clinician"
        and event["action"] == "view"
        for event in events
    )


def test_access_logs_do_not_contain_patient_identifiers_or_result_values(
    client, sign_in, caplog
):
    sign_in("patient:1")
    client.get("/my/results")
    sign_in("clinician:1")
    client.get("/clinician/results")

    logs = caplog.text
    for sensitive_value in (
        "Ana Ruiz",
        "Ben Okafor",
        "Chloe Martin",
        "NB-100231",
        "NB-100487",
        "NB-100562",
        "1984-03-12",
        "1979-11-02",
        "1992-07-21",
        "5.6",
        "128",
        "2.1",
        "7.2",
    ):
        assert sensitive_value not in logs
