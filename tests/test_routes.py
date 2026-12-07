from app import create_app


def test_dashboard_loads_with_sample_data():
    app = create_app()
    app.config.update(TESTING=True)
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b"Transfer Fit Finder" in response.data
    assert b"Shortlist" in response.data


def test_recommendations_api_success_envelope():
    app = create_app()
    app.config.update(TESTING=True)
    client = app.test_client()

    response = client.get("/api/recommendations?club=Chelsea&need=creative_midfielder")
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["ok"] is True
    assert payload["meta"]["data_mode"] == "sample"
    assert payload["data"]["recommendations"]


def test_recommendations_api_validates_club():
    app = create_app()
    app.config.update(TESTING=True)
    client = app.test_client()

    response = client.get("/api/recommendations?club=NotAClub")
    payload = response.get_json()

    assert response.status_code == 404
    assert payload["ok"] is False
    assert payload["error"]["code"] == "club_not_found"


def test_lineup_api_returns_coordinates():
    app = create_app()
    app.config.update(TESTING=True)
    client = app.test_client()

    response = client.get("/api/lineup?club=Chelsea")
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["data"]["players"][0]["x"]
    assert payload["data"]["players"][0]["y"]
