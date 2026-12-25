from typing import Any

from google.genai import types
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.errors import NotFoundError
from app.modules.diagnostics.models import TestCategory
from app.modules.diagnostics.service import DiagnosticService
from app.modules.equipment.models import EquipmentCategory
from app.modules.equipment.service import EquipmentService
from app.modules.knowledge.models import KnowledgeSource
from app.modules.knowledge.schemas import KnowledgeSearchHit
from app.modules.knowledge.service import KnowledgeService
from app.modules.requests.models import RequestStatus
from app.modules.requests.schemas import RentalPlan
from app.modules.requests.service import HOME_COLLECTION_FEE_BDT, RequestService
from app.modules.users.models import User


class CareRentAgentToolkit:
    """Executes live PostgreSQL and pgvector RAG tools chosen by Gemini."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        current_user: User | None = None,
        default_top_k: int = 5,
        source_filter: KnowledgeSource | None = None,
    ) -> None:
        self.session = session
        self.current_user = current_user
        self.default_top_k = default_top_k
        self.source_filter = source_filter
        self.collected_hits: dict[int, KnowledgeSearchHit] = {}

    def get_tool_declarations(self) -> types.Tool:
        declarations: list[types.FunctionDeclaration] = [
            types.FunctionDeclaration(
                name="search_knowledge_base",
                description=(
                    "Semantic RAG search over CareRent Dhaka policies (delivery zones, "
                    "security deposit refunds via bKash/Nagad/bank, prescription rules, "
                    "oxygen refill swaps, fasting guidelines, cancellation rules) and "
                    "indexed catalog descriptions."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "query": types.Schema(
                            type=types.Type.STRING,
                            description="Natural-language search query.",
                        ),
                        "top_k": types.Schema(
                            type=types.Type.INTEGER,
                            description="Number of relevant chunks to retrieve (1-10).",
                        ),
                    },
                    required=["query"],
                ),
            ),
            types.FunctionDeclaration(
                name="check_equipment_catalog",
                description=(
                    "Query live PostgreSQL medical equipment inventory for current stock, "
                    "daily/monthly BDT rates, deposit, delivery fee, and prescription requirements."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "category": types.Schema(
                            type=types.Type.STRING,
                            enum=[c.value for c in EquipmentCategory],
                            description="Optional equipment category filter.",
                        ),
                        "search": types.Schema(
                            type=types.Type.STRING,
                            description="Optional keyword to match equipment name or description.",
                        ),
                        "in_stock_only": types.Schema(
                            type=types.Type.BOOLEAN,
                            description="If true, return only items with stock > 0.",
                        ),
                    },
                ),
            ),
            types.FunctionDeclaration(
                name="check_diagnostic_catalog",
                description=(
                    "Query live PostgreSQL home diagnostic tests for BDT price, test code, "
                    "fasting hours, report turnaround hours, and home collection availability."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "category": types.Schema(
                            type=types.Type.STRING,
                            enum=[c.value for c in TestCategory],
                            description="Optional diagnostic test category filter.",
                        ),
                        "search": types.Schema(
                            type=types.Type.STRING,
                            description="Optional keyword or code (e.g., lipid, creatinine, CBC).",
                        ),
                        "home_collection_only": types.Schema(
                            type=types.Type.BOOLEAN,
                            description="If true, return only tests supporting home sample collection.",
                        ),
                    },
                ),
            ),
            types.FunctionDeclaration(
                name="estimate_rental_quote",
                description=(
                    "Calculate an exact server-side BDT rental quote (rental fee, refundable "
                    "deposit, Dhaka delivery fee, and total) for a specific equipment slug."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "slug": types.Schema(
                            type=types.Type.STRING,
                            description="Exact equipment slug, e.g. 'oxygen-concentrator-5l'.",
                        ),
                        "plan": types.Schema(
                            type=types.Type.STRING,
                            enum=[p.value for p in RentalPlan],
                            description="Billing plan: 'daily' or 'monthly'.",
                        ),
                        "quantity": types.Schema(
                            type=types.Type.INTEGER,
                            description="Number of units (1 to 5).",
                        ),
                        "duration": types.Schema(
                            type=types.Type.INTEGER,
                            description="Number of days (for daily) or months (for monthly).",
                        ),
                    },
                    required=["slug"],
                ),
            ),
        ]

        if self.current_user is not None:
            declarations.append(
                types.FunctionDeclaration(
                    name="get_my_service_requests",
                    description=(
                        "Retrieve the logged-in user's recent CareRent rental and diagnostic "
                        "bookings with their current statuses and BDT totals."
                    ),
                    parameters=types.Schema(
                        type=types.Type.OBJECT,
                        properties={
                            "status": types.Schema(
                                type=types.Type.STRING,
                                enum=[s.value for s in RequestStatus],
                                description="Optional booking status filter.",
                            ),
                        },
                    ),
                )
            )

        return types.Tool(function_declarations=declarations)

    async def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "search_knowledge_base":
            return await self._search_knowledge_base(args)
        if name == "check_equipment_catalog":
            return await self._check_equipment_catalog(args)
        if name == "check_diagnostic_catalog":
            return await self._check_diagnostic_catalog(args)
        if name == "estimate_rental_quote":
            return await self._estimate_rental_quote(args)
        if name == "get_my_service_requests":
            return await self._get_my_service_requests(args)
        return {"error": f"Unknown tool '{name}'"}

    async def _search_knowledge_base(self, args: dict[str, Any]) -> dict[str, Any]:
        query = str(args.get("query", "")).strip()
        if not query:
            return {"error": "query is required"}

        top_k = max(1, min(10, int(args.get("top_k", self.default_top_k))))
        hits = await KnowledgeService(self.session).search(
            query,
            top_k=top_k,
            source=self.source_filter,
        )
        for hit in hits:
            existing = self.collected_hits.get(hit.id)
            if existing is None or hit.score > existing.score:
                self.collected_hits[hit.id] = hit

        return {
            "count": len(hits),
            "chunks": [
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

    async def _check_equipment_catalog(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_category = args.get("category")
        category = None
        if raw_category:
            try:
                category = EquipmentCategory(str(raw_category).lower())
            except ValueError:
                return {"error": f"Invalid equipment category '{raw_category}'"}

        items = await EquipmentService(self.session).list_items(
            category=category,
            search=str(args["search"]).strip() if args.get("search") else None,
            in_stock_only=bool(args.get("in_stock_only", False)),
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
                    "requires_refill": item.requires_refill,
                }
                for item in items
            ],
        }

    async def _check_diagnostic_catalog(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_category = args.get("category")
        category = None
        if raw_category:
            try:
                category = TestCategory(str(raw_category).lower())
            except ValueError:
                return {"error": f"Invalid diagnostic category '{raw_category}'"}

        tests = await DiagnosticService(self.session).list_tests(
            category=category,
            search=str(args["search"]).strip() if args.get("search") else None,
            home_collection_only=bool(args.get("home_collection_only", False)),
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
                    "sample_type": test.sample_type,
                    "report_hours": test.report_hours,
                    "home_collection": test.home_collection,
                }
                for test in tests
            ],
        }

    async def _estimate_rental_quote(self, args: dict[str, Any]) -> dict[str, Any]:
        slug = str(args.get("slug", "")).strip().lower()
        if not slug:
            return {"error": "slug is required"}

        try:
            plan = RentalPlan(str(args.get("plan", "monthly")).lower())
        except ValueError:
            return {"error": "plan must be 'daily' or 'monthly'"}

        quantity = max(1, min(5, int(args.get("quantity", 1))))
        duration = max(1, min(90, int(args.get("duration", 1))))

        try:
            item = await EquipmentService(self.session).get_by_slug(slug)
        except NotFoundError:
            return {"error": f"Equipment '{slug}' not found"}

        unit_rate = (
            item.daily_rate_bdt if plan == RentalPlan.DAILY else item.monthly_rate_bdt
        )
        rental_cost = unit_rate * duration * quantity
        deposit_total = item.deposit_bdt * quantity
        total_bdt = rental_cost + deposit_total + item.delivery_fee_bdt

        return {
            "name": item.name,
            "slug": item.slug,
            "plan": plan.value,
            "quantity": quantity,
            "duration": duration,
            "unit_rate_bdt": unit_rate,
            "rental_cost_bdt": rental_cost,
            "deposit_bdt": deposit_total,
            "delivery_fee_bdt": item.delivery_fee_bdt,
            "estimated_total_bdt": total_bdt,
            "in_stock": item.stock >= quantity,
            "available_stock": item.stock,
            "requires_prescription": item.requires_prescription,
        }

    async def _get_my_service_requests(self, args: dict[str, Any]) -> dict[str, Any]:
        if self.current_user is None:
            return {"error": "Authentication is required to view personal bookings"}

        status_filter = None
        if args.get("status"):
            try:
                status_filter = RequestStatus(str(args["status"]).lower())
            except ValueError:
                return {"error": f"Invalid status '{args['status']}'"}

        requests = await RequestService(self.session).list_requests(
            self.current_user,
            status=status_filter,
            limit=10,
        )
        return {
            "count": len(requests),
            "requests": [
                {
                    "id": req.id,
                    "request_type": req.request_type.value,
                    "status": req.status.value,
                    "patient_name": req.patient_name,
                    "dhaka_zone": req.dhaka_zone,
                    "preferred_date": req.preferred_date.isoformat(),
                    "estimated_total_bdt": req.estimated_total_bdt,
                    "items_snapshot": req.items_snapshot,
                }
                for req in requests
            ],
        }
