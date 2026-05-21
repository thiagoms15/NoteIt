def test_create_list_get_update_delete_note(client, make_user, login):
    _, pw = make_user(email="dave@example.com")
    login("dave@example.com", pw)

    resp = client.post("/api/notes", json={"title": "First", "content_md": "# Hi"})
    assert resp.status_code == 201
    note = resp.get_json()["note"]
    assert "<h1>Hi</h1>" in note["content_html"]
    nid = note["id"]

    resp = client.get("/api/notes")
    assert resp.status_code == 200
    assert len(resp.get_json()["notes"]) == 1

    resp = client.patch(f"/api/notes/{nid}", json={"title": "Renamed", "content_md": "**bold**"})
    assert resp.status_code == 200
    assert resp.get_json()["note"]["title"] == "Renamed"
    assert "<strong>bold</strong>" in resp.get_json()["note"]["content_html"]

    resp = client.delete(f"/api/notes/{nid}")
    assert resp.status_code == 204

    resp = client.get("/api/notes")
    assert resp.get_json()["notes"] == []


def test_markdown_xss_is_sanitized(client, make_user, login):
    _, pw = make_user(email="erin@example.com")
    login("erin@example.com", pw)
    resp = client.post(
        "/api/notes",
        json={"title": "xss", "content_md": "<script>alert(1)</script>\n[click](javascript:alert(1))"},
    )
    html = resp.get_json()["note"]["content_html"]
    assert "<script>" not in html
    assert "javascript:" not in html


def test_search_returns_only_own_notes(client, make_user, login):
    _, pw_a = make_user(email="user-a@example.com")
    login("user-a@example.com", pw_a)
    client.post("/api/notes", json={"title": "secret-a", "content_md": "hello"})
    client.post("/auth/logout")

    _, pw_b = make_user(email="user-b@example.com")
    login("user-b@example.com", pw_b)
    client.post("/api/notes", json={"title": "secret-b", "content_md": "world"})

    resp = client.get("/api/search?q=secret")
    titles = [n["title"] for n in resp.get_json()["results"]]
    assert "secret-b" in titles
    assert "secret-a" not in titles
