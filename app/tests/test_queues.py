from app.tests.conftest import auth_header, login


async def print_ticket(client, branch_code: str = "HO001") -> dict:
    response = await client.post(
        "/api/v1/queues/print", json={"branch_code": branch_code}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_print_ticket_generates_sequence_and_qr(client):
    first = await print_ticket(client)
    assert first["queue_number"] == "A-001"
    assert first["status"] == "WAITING"
    assert first["ticket_code"]
    assert first["qr_code_base64"]
    assert first["show_title"] == "Selamat Datang"

    second = await print_ticket(client)
    assert second["queue_number"] == "A-002"


async def test_print_ticket_unknown_branch(client):
    response = await client.post(
        "/api/v1/queues/print", json={"branch_code": "XX999"}
    )
    assert response.status_code == 404


async def test_call_and_confirm_flow(client):
    ticket = await print_ticket(client)
    tokens = await login(client)

    response = await client.put(
        f"/api/v1/queues/{ticket['id']}/call",
        json={"counter_number": 3},
        headers=auth_header(tokens),
    )
    assert response.status_code == 200, response.text
    called = response.json()
    assert called["status"] == "CALLED"
    assert called["counter_number"] == 3
    assert called["called_by"] == "admin"

    response = await client.put(
        f"/api/v1/queues/{ticket['id']}/confirm", headers=auth_header(tokens)
    )
    assert response.status_code == 200
    assert response.json()["status"] == "CONFIRMED"


async def test_confirm_requires_called_status(client):
    ticket = await print_ticket(client)
    tokens = await login(client)

    response = await client.put(
        f"/api/v1/queues/{ticket['id']}/confirm", headers=auth_header(tokens)
    )
    assert response.status_code == 400


async def test_display_shows_current_and_waiting(client):
    first = await print_ticket(client)
    await print_ticket(client)
    tokens = await login(client)

    await client.put(
        f"/api/v1/queues/{first['id']}/call",
        json={"counter_number": 1},
        headers=auth_header(tokens),
    )

    response = await client.get("/api/v1/queues/display?branch_code=HO001")
    assert response.status_code == 200
    display = response.json()
    assert display["show_title"] == "Selamat Datang"
    assert display["current"]["queue_number"] == "A-001"
    waiting_numbers = [q["queue_number"] for q in display["waiting"]]
    assert waiting_numbers == ["A-002"]


async def test_list_queues_requires_privilege(client):
    await print_ticket(client)
    tokens = await login(client)

    response = await client.get(
        "/api/v1/queues?branch_code=HO001", headers=auth_header(tokens)
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
