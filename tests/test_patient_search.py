def test_clinician_can_search_patients_by_name(client, sign_in):
    sign_in("clinician:1")
    response = client.get("/clinician/patients/search", query_string={"q": "Ruiz"})
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Ana Ruiz" in body
    assert "NB-100231" in body
    assert "Ben Okafor" not in body
