"""Cross-user authorization tests. User A must NOT see/modify User B's data."""


def test_user_a_cannot_read_user_b_note(client, make_user, login):
    _, pw_a = make_user(email="alpha@example.com")
    login("alpha@example.com", pw_a)
    resp = client.post("/api/notes", json={"title": "private-a", "content_md": "x"})
    note_id = resp.get_json()["note"]["id"]
    client.post("/auth/logout")

    _, pw_b = make_user(email="bravo@example.com")
    login("bravo@example.com", pw_b)

    resp = client.get(f"/api/notes/{note_id}")
    assert resp.status_code == 404

    resp = client.patch(f"/api/notes/{note_id}", json={"title": "pwned"})
    assert resp.status_code == 404

    resp = client.delete(f"/api/notes/{note_id}")
    assert resp.status_code == 404


def test_user_a_cannot_touch_user_b_folder(client, make_user, login):
    _, pw_a = make_user(email="charlie@example.com")
    login("charlie@example.com", pw_a)
    resp = client.post("/api/folders", json={"name": "private"})
    folder_id = resp.get_json()["folder"]["id"]
    client.post("/auth/logout")

    _, pw_b = make_user(email="delta@example.com")
    login("delta@example.com", pw_b)

    resp = client.patch(f"/api/folders/{folder_id}", json={"name": "stolen"})
    assert resp.status_code == 404
    resp = client.delete(f"/api/folders/{folder_id}")
    assert resp.status_code == 404


def test_anonymous_cannot_hit_api(client):
    for path in ("/api/notes", "/api/folders", "/api/search?q=x"):
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code in (302, 401), f"{path} unprotected"
