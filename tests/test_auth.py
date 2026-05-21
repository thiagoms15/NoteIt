def test_register_creates_user_and_logs_in(client):
    resp = client.post(
        "/auth/register",
        data={
            "email": "newuser@example.com",
            "password": "a-very-strong-passphrase",
            "confirm": "a-very-strong-passphrase",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302
    # Subsequent request to the SPA should not redirect to login.
    follow = client.get("/app")
    assert follow.status_code == 200


def test_login_wrong_password_returns_401(client, make_user):
    user, _ = make_user(email="bob@example.com", password="correctpassword12345")
    resp = client.post(
        "/auth/login",
        data={"email": "bob@example.com", "password": "wrongpassword12345"},
    )
    assert resp.status_code == 401
    assert b"Invalid email or password" in resp.data


def test_login_unknown_user_returns_401_same_message(client):
    resp = client.post(
        "/auth/login",
        data={"email": "ghost@example.com", "password": "doesntmatter1234"},
    )
    assert resp.status_code == 401
    assert b"Invalid email or password" in resp.data


def test_logout_clears_session(client, make_user, login):
    user, pw = make_user(email="carol@example.com")
    login("carol@example.com", pw)
    resp = client.post("/auth/logout", follow_redirects=False)
    assert resp.status_code == 302
    after = client.get("/app", follow_redirects=False)
    assert after.status_code == 302
    assert "/auth/login" in after.headers["Location"]
