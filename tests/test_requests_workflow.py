from datetime import date, timedelta

from httpx import AsyncClient


async def test_rental_booking_pricing_stock_and_cancel_restore(
    client: AsyncClient,
    customer_headers: dict[str, str],
) -> None:
    slug = "foldable-steel-wheelchair"
    before = await client.get(f"/api/v1/equipment/{slug}")
    assert before.status_code == 200
    initial_stock = before.json()["stock"]

    create_resp = await client.post(
        "/api/v1/requests/rentals",
        headers=customer_headers,
        json={
            "patient_name": "Test Patient",
            "contact_phone": "01711000003",
            "dhaka_zone": "Khilgaon",
            "address": "House 10, Road 3, Khilgaon, Dhaka",
            "preferred_date": (date.today() + timedelta(days=3)).isoformat(),
            "items": [
                {
                    "slug": slug,
                    "plan": "daily",
                    "quantity": 1,
                    "duration": 3,
                }
            ],
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    # 150 * 3 daily + 3000 deposit + 400 delivery = 3850 BDT
    assert created["estimated_total_bdt"] == 3850
    assert created["status"] == "pending"

    during = await client.get(f"/api/v1/equipment/{slug}")
    assert during.json()["stock"] == initial_stock - 1

    cancel_resp = await client.post(
        f"/api/v1/requests/{created['id']}/cancel",
        headers=customer_headers,
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    after = await client.get(f"/api/v1/equipment/{slug}")
    assert after.json()["stock"] == initial_stock


async def test_diagnostic_booking_and_status_state_machine(
    client: AsyncClient,
    customer_headers: dict[str, str],
    coordinator_headers: dict[str, str],
) -> None:
    create_resp = await client.post(
        "/api/v1/requests/diagnostics",
        headers=customer_headers,
        json={
            "patient_name": "Test Diagnostic Patient",
            "contact_phone": "01711000003",
            "dhaka_zone": "Dhanmondi",
            "address": "House 5, Road 8, Dhanmondi, Dhaka",
            "preferred_date": (date.today() + timedelta(days=2)).isoformat(),
            "test_slugs": [
                "cbc-complete-blood-count",
                "serum-creatinine-egfr",
            ],
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    req_id = create_resp.json()["id"]
    # 500 + 450 + 150 home collection fee = 1100 BDT
    assert create_resp.json()["estimated_total_bdt"] == 1100

    # Invalid skip: pending -> completed must fail with 400
    bad_transition = await client.patch(
        f"/api/v1/requests/{req_id}/status",
        headers=coordinator_headers,
        json={"status": "completed"},
    )
    assert bad_transition.status_code == 400

    # Valid transitions: pending -> confirmed -> cancelled
    confirm_resp = await client.patch(
        f"/api/v1/requests/{req_id}/status",
        headers=coordinator_headers,
        json={"status": "confirmed"},
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "confirmed"

    cancel_resp = await client.patch(
        f"/api/v1/requests/{req_id}/status",
        headers=coordinator_headers,
        json={"status": "cancelled", "notes": "Cleanup after automated test"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"
