"""Core smoke tests covering auth, documents, sharing, and file import."""


def _login(client, user_id: int) -> None:
    res = client.post("/api/login", json={"user_id": user_id})
    assert res.status_code == 200


def test_auth_and_document_lifecycle(client):
    """Login, create, sanitize, persist, detect stale saves, and log out."""
    assert client.get("/api/me").status_code == 401

    _login(client, 1)  # Ada
    assert client.get("/api/me").json()["name"] == "Ada"

    doc = client.post("/api/documents").json()
    url = f"/api/documents/{doc['id']}"

    saved = client.patch(
        url,
        json={
            "version": 1,
            "title": "  Notes  ",
            "content_html": "<p><strong>Hi</strong></p><script>alert(1)</script>",
        },
    )
    assert saved.status_code == 200
    assert saved.json()["title"] == "Notes"
    assert saved.json()["version"] == 2
    assert "<script" not in saved.json()["content_html"]
    assert "<strong>Hi</strong>" in saved.json()["content_html"]

    # Persistence after reopen
    reopened = client.get(url).json()
    assert reopened["title"] == "Notes"
    assert reopened["content_html"] == "<p><strong>Hi</strong></p>"

    # Stale version conflict
    assert client.patch(url, json={"version": 1, "title": "Old"}).status_code == 409

    # Logout clears session
    assert client.post("/api/logout").status_code == 204
    assert client.get("/api/me").status_code == 401


def test_sharing_permissions_and_import(client):
    """Editor/viewer sharing, revocation, stranger 404, and file import."""
    _login(client, 1)  # Ada
    doc = client.post("/api/documents").json()
    doc_url = f"/api/documents/{doc['id']}"
    share_url = f"{doc_url}/shares"

    # Share with Tunde (editor) and Chi (viewer)
    assert client.post(share_url, json={"user_id": 2, "role": "editor"}).status_code == 200
    assert client.post(share_url, json={"user_id": 3, "role": "viewer"}).status_code == 200

    # Editor can edit but cannot share
    _login(client, 2)
    assert client.patch(doc_url, json={"version": 1, "content_html": "<p>Tunde</p>"}).status_code == 200
    assert client.post(share_url, json={"user_id": 3, "role": "editor"}).status_code == 403

    # Viewer can read but cannot edit
    _login(client, 3)
    assert client.get(doc_url).status_code == 200
    assert client.patch(doc_url, json={"version": 2, "content_html": "<p>No</p>"}).status_code == 403

    # Owner removes Chi -> Chi gets 404
    _login(client, 1)
    assert client.delete(f"{share_url}/3").status_code == 200
    _login(client, 3)
    assert client.get(doc_url).status_code == 404

    # Import valid .txt and reject unsupported .pdf
    good = client.post(
        "/api/documents/import",
        files={"file": ("hello.txt", b"Line 1\nLine 2", "text/plain")},
    )
    assert good.status_code == 201
    assert good.json()["content_html"] == "<p>Line 1<br>Line 2</p>"

    bad = client.post(
        "/api/documents/import",
        files={"file": ("file.pdf", b"%PDF-1.4", "application/pdf")},
    )
    assert bad.status_code == 415
