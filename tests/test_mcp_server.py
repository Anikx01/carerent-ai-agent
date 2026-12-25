from mcp_server import (
    estimate_rental_cost,
    get_all_policies,
    search_diagnostics,
    search_equipment,
)


async def test_mcp_search_equipment_and_quote() -> None:
    catalog = await search_equipment(category="oxygen", in_stock_only=True)
    assert catalog["count"] >= 1
    slugs = [item["slug"] for item in catalog["items"]]
    assert "oxygen-concentrator-5l" in slugs

    quote = await estimate_rental_cost(
        slug="foldable-steel-wheelchair",
        plan="daily",
        quantity=1,
        duration=3,
    )
    assert quote["estimated_total_bdt"] == 3850


async def test_mcp_search_diagnostics_and_policy_resource() -> None:
    result = await search_diagnostics(search="creatinine")
    assert result["count"] >= 1
    assert any(t["code"] == "REN-01" for t in result["tests"])

    policies_text = get_all_policies()
    assert "Security Deposit & Refund Policy" in policies_text
