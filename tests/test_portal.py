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


def test_patient_cannot_open_clinician_results(client, sign_in):
    sign_in("patient:1")
    assert client.get("/clinician/results").status_code == 403


def test_anonymous_user_is_sent_to_sign_in(client):
    response = client.get("/clinician/results")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
