import sys
from typing import Any

try:
    from mcp.server import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]

from app.core.exceptions.errors import NotFoundError
from app.db.session import SessionLocal
from app.modules.diagnostics.models import TestCategory
from app.modules.diagnostics.service import DiagnosticService
from app.modules.equipment.models import EquipmentCategory
from app.modules.equipment.service import EquipmentService
from app.modules.knowledge.policies import CARERENT_POLICIES
from app.modules.knowledge.service import KnowledgeService
from app.modules.requests.schemas import RentalPlan
from app.modules.requests.service import HOME_COLLECTION_FEE_BDT

mcp = MCPServer("CareRent")


@mcp.tool()
async def search_equipment(
    category: str | None = None,
    search: str | None = None,
    in_stock_only: bool = False,
) -> dict[str, Any]:
    """Search CareRent Dhaka medical equipment rentals with live stock and BDT rates."""
    parsed_category = None
    if category:
        try:
            parsed_category = EquipmentCategory(category.strip().lower())
        except ValueError:
            return {"error": f"Invalid equipment category '{category}'"}

    async with SessionLocal() as session:
        items = await EquipmentService(session).list_items(
            category=parsed_category,
            search=search,
            in_stock_only=in_stock_only,
            limit=20,
        )
        return {
            "count": len(items),
            "items": [
                {
                    "name": item.name,
                    "slug": item.slug,
                    "category": item.category.value,
                    "daily_rate_bdt": item.daily_rate_bdt,
                    "monthly_rate_bdt": item.monthly_rate_bdt,
                    "deposit_bdt": item.deposit_bdt,
                    "delivery_fee_bdt": item.delivery_fee_bdt,
                    "stock": item.stock,
                    "requires_prescription": item.requires_prescription,
                }
                for item in items
            ],
        }


@mcp.tool()
async def search_diagnostics(
    category: str | None = None,
    search: str | None = None,
    home_collection_only: bool = False,
) -> dict[str, Any]:
    """Search CareRent home diagnostic tests with BDT pricing and fasting requirements."""
    parsed_category = None
    if category:
        try:
            parsed_category = TestCategory(category.strip().lower())
        except ValueError:
            return {"error": f"Invalid diagnostic category '{category}'"}

    async with SessionLocal() as session:
        tests = await DiagnosticService(session).list_tests(
            category=parsed_category,
            search=search,
            home_collection_only=home_collection_only,
            limit=20,
        )
        return {
            "count": len(tests),
            "home_collection_fee_bdt": HOME_COLLECTION_FEE_BDT,
            "tests": [
                {
                    "name": test.name,
                    "slug": test.slug,
                    "code": test.code,
                    "category": test.category.value,
                    "price_bdt": test.price_bdt,
                    "fasting_hours": test.fasting_hours,
                    "report_hours": test.report_hours,
                    "home_collection": test.home_collection,
                }
                for test in tests
            ],
        }


@mcp.tool()
async def estimate_rental_cost(
    slug: str,
    plan: str = "monthly",
    quantity: int = 1,
    duration: int = 1,
) -> dict[str, Any]:
    """Calculate exact CareRent rental total in BDT including deposit and Dhaka delivery."""
    try:
        parsed_plan = RentalPlan(plan.strip().lower())
    except ValueError:
        return {"error": "plan must be 'daily' or 'monthly'"}

    qty = max(1, min(5, quantity))
    dur = max(1, min(90, duration))

    async with SessionLocal() as session:
        try:
            item = await EquipmentService(session).get_by_slug(slug)
        except NotFoundError:
            return {"error": f"Equipment '{slug}' not found"}

        unit_rate = (
            item.daily_rate_bdt
            if parsed_plan == RentalPlan.DAILY
            else item.monthly_rate_bdt
        )
        rental_cost = unit_rate * dur * qty
        deposit_total = item.deposit_bdt * qty
        total_bdt = rental_cost + deposit_total + item.delivery_fee_bdt

        return {
            "name": item.name,
            "slug": item.slug,
            "plan": parsed_plan.value,
            "quantity": qty,
            "duration": dur,
            "rental_cost_bdt": rental_cost,
            "deposit_bdt": deposit_total,
            "delivery_fee_bdt": item.delivery_fee_bdt,
            "estimated_total_bdt": total_bdt,
            "available_stock": item.stock,
        }


@mcp.tool()
async def search_care_policies(query: str, top_k: int = 4) -> dict[str, Any]:
    """Run pgvector semantic RAG search across CareRent policies and catalog knowledge."""
    async with SessionLocal() as session:
        hits = await KnowledgeService(session).search(
            query, top_k=max(1, min(10, top_k))
        )
        return {
            "count": len(hits),
            "matches": [
                {
                    "id": hit.id,
                    "source": hit.source.value,
                    "title": hit.title,
                    "score": hit.score,
                    "content": hit.content,
                }
                for hit in hits
            ],
        }


@mcp.resource("carerent://policies")
def get_all_policies() -> str:
    """Return all CareRent Dhaka service, deposit, prescription, and collection policies."""
    return "\n\n".join(f"## {title}\n{body}" for title, body in CARERENT_POLICIES)


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http", host="127.0.0.1", port=8001)
    else:
        mcp.run()
