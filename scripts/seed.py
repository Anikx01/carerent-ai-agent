import asyncio
from datetime import date, timedelta

from pwdlib import PasswordHash
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.modules.diagnostics.models import DiagnosticTest, TestCategory
from app.modules.equipment.models import EquipmentCategory, EquipmentItem
from app.modules.requests.models import RequestStatus, RequestType, ServiceRequest
from app.modules.users.models import User, UserRole

password_hash = PasswordHash.recommended()


USERS = [
    {
        "full_name": "Rafiqul Islam",
        "email": "admin@carerent.com.bd",
        "phone": "01711000001",
        "password": "Admin@1234",
        "role": UserRole.ADMIN,
    },
    {
        "full_name": "Nusrat Jahan",
        "email": "coordinator@carerent.com.bd",
        "phone": "01711000002",
        "password": "Coord@1234",
        "role": UserRole.COORDINATOR,
    },
    {
        "full_name": "Mahmudul Hasan",
        "email": "customer@carerent.com.bd",
        "phone": "01711000003",
        "password": "Customer@1234",
        "role": UserRole.CUSTOMER,
    },
]

EQUIPMENT_ITEMS = [
    {
        "name": "5L Medical Oxygen Concentrator",
        "slug": "oxygen-concentrator-5l",
        "category": EquipmentCategory.OXYGEN,
        "daily_rate_bdt": 450,
        "monthly_rate_bdt": 8500,
        "deposit_bdt": 10000,
        "delivery_fee_bdt": 600,
        "stock": 8,
        "requires_refill": False,
        "requires_prescription": True,
        "specs": {
            "flow_rate": "0.5-5 L/min",
            "purity": "93% +/- 3%",
            "power": "220V AC (IPS compatible)",
            "noise_db": "<= 45 dB",
        },
        "description": (
            "Continuous-flow 5L home oxygen concentrator with humidifier bottle and "
            "nasal cannula. Suitable for post-discharge respiratory recovery."
        ),
    },
    {
        "name": "10L Oxygen Cylinder Kit with Flowmeter & Trolley",
        "slug": "oxygen-cylinder-10l-kit",
        "category": EquipmentCategory.OXYGEN,
        "daily_rate_bdt": 250,
        "monthly_rate_bdt": 3500,
        "deposit_bdt": 8000,
        "delivery_fee_bdt": 500,
        "stock": 15,
        "requires_refill": True,
        "requires_prescription": True,
        "specs": {
            "capacity": "10 Liters (1.5 m3)",
            "includes": ["Regulator", "Humidifier", "Mask", "Trolley"],
            "refill_fee_bdt": 600,
        },
        "description": (
            "Backup or primary medical-grade oxygen cylinder kit. Includes on-demand "
            "cylinder swap refills across Dhaka metro."
        ),
    },
    {
        "name": "Manual Semi-Fowler Hospital Bed with Mattress",
        "slug": "semi-fowler-hospital-bed",
        "category": EquipmentCategory.BED,
        "daily_rate_bdt": 300,
        "monthly_rate_bdt": 4500,
        "deposit_bdt": 6000,
        "delivery_fee_bdt": 1000,
        "stock": 6,
        "requires_refill": False,
        "requires_prescription": False,
        "specs": {
            "functions": "Backrest elevation (manual crank)",
            "side_rails": "Collapsible aluminum",
            "mattress": "4-inch waterproof medical foam",
        },
        "description": (
            "Sturdy home-care hospital bed with backrest crank and protective side rails. "
            "Includes free technician setup inside Dhaka."
        ),
    },
    {
        "name": "3-Function Electric Hospital Bed",
        "slug": "electric-icu-home-bed",
        "category": EquipmentCategory.BED,
        "daily_rate_bdt": 650,
        "monthly_rate_bdt": 12000,
        "deposit_bdt": 15000,
        "delivery_fee_bdt": 1200,
        "stock": 4,
        "requires_refill": False,
        "requires_prescription": False,
        "specs": {
            "functions": "Backrest, knee-rest, and bed-height remote control",
            "weight_capacity_kg": 180,
            "battery_backup": True,
        },
        "description": (
            "Remote-controlled electric bed designed for stroke, orthopedic, and "
            "long-term bedridden recovery at home."
        ),
    },
    {
        "name": "Foldable Steel Wheelchair",
        "slug": "foldable-steel-wheelchair",
        "category": EquipmentCategory.MOBILITY,
        "daily_rate_bdt": 150,
        "monthly_rate_bdt": 2000,
        "deposit_bdt": 3000,
        "delivery_fee_bdt": 400,
        "stock": 12,
        "requires_refill": False,
        "requires_prescription": False,
        "specs": {
            "seat_width_inch": 18,
            "weight_capacity_kg": 100,
            "foldable": True,
        },
        "description": (
            "Lightweight foldable wheelchair with attendant hand brakes and detachable footrests."
        ),
    },
    {
        "name": "Aluminum Commode Wheelchair",
        "slug": "commode-wheelchair-aluminum",
        "category": EquipmentCategory.MOBILITY,
        "daily_rate_bdt": 200,
        "monthly_rate_bdt": 2800,
        "deposit_bdt": 4000,
        "delivery_fee_bdt": 400,
        "stock": 7,
        "requires_refill": False,
        "requires_prescription": False,
        "specs": {
            "frame": "Rust-proof aluminum",
            "removable_bucket": True,
            "wheel_locks": True,
        },
        "description": (
            "Water-resistant commode wheelchair ideal for elderly care and post-operative mobility."
        ),
    },
    {
        "name": "5-Parameter Portable Patient Monitor",
        "slug": "multipara-patient-monitor",
        "category": EquipmentCategory.MONITORING,
        "daily_rate_bdt": 700,
        "monthly_rate_bdt": 13000,
        "deposit_bdt": 15000,
        "delivery_fee_bdt": 500,
        "stock": 5,
        "requires_refill": False,
        "requires_prescription": True,
        "specs": {
            "parameters": ["ECG", "SpO2", "NIBP", "RESP", "TEMP"],
            "screen": "12.1-inch color TFT",
            "battery_hours": 3,
        },
        "description": (
            "Hospital-grade bedside monitor with customizable audio alarms for continuous "
            "home vital-sign tracking."
        ),
    },
    {
        "name": "Electric Phlegm & Sputum Suction Machine",
        "slug": "suction-machine-electric",
        "category": EquipmentCategory.MONITORING,
        "daily_rate_bdt": 250,
        "monthly_rate_bdt": 4000,
        "deposit_bdt": 5000,
        "delivery_fee_bdt": 500,
        "stock": 6,
        "requires_refill": False,
        "requires_prescription": True,
        "specs": {
            "bottle_capacity_ml": 1000,
            "max_vacuum_mpa": 0.075,
            "oil_free_pump": True,
        },
        "description": (
            "Oil-free electric suction unit for tracheostomy and post-ICU airway clearance at home."
        ),
    },
]

DIAGNOSTIC_TESTS = [
    {
        "name": "Complete Blood Count (CBC)",
        "slug": "cbc-complete-blood-count",
        "code": "CBC-01",
        "category": TestCategory.BLOOD,
        "price_bdt": 500,
        "fasting_hours": 0,
        "sample_type": "Whole Blood (EDTA)",
        "report_hours": 12,
        "home_collection": True,
        "details": {"parameters": 24, "collection_fee_bdt": 150},
        "description": "Routine blood panel checking hemoglobin, WBC, platelets, and red cell indices.",
    },
    {
        "name": "Fasting Lipid Profile",
        "slug": "lipid-profile-fasting",
        "code": "LIP-01",
        "category": TestCategory.BLOOD,
        "price_bdt": 1200,
        "fasting_hours": 12,
        "sample_type": "Serum",
        "report_hours": 24,
        "home_collection": True,
        "details": {"includes": ["Total Cholesterol", "HDL", "LDL", "Triglycerides"]},
        "description": "Measures cholesterol and triglycerides; requires 10-12 hours overnight fasting.",
    },
    {
        "name": "HbA1c (Glycated Hemoglobin)",
        "slug": "hba1c-glycated-hemoglobin",
        "code": "HBA-01",
        "category": TestCategory.BLOOD,
        "price_bdt": 1100,
        "fasting_hours": 0,
        "sample_type": "Whole Blood (EDTA)",
        "report_hours": 24,
        "home_collection": True,
        "details": {"method": "HPLC"},
        "description": "Tracks 3-month average blood glucose control; no fasting required.",
    },
    {
        "name": "Serum Creatinine with eGFR",
        "slug": "serum-creatinine-egfr",
        "code": "REN-01",
        "category": TestCategory.BLOOD,
        "price_bdt": 450,
        "fasting_hours": 0,
        "sample_type": "Serum",
        "report_hours": 12,
        "home_collection": True,
        "details": {"use_case": "Kidney function screening and pre-contrast clearance"},
        "description": "Evaluates renal filtration rate; commonly ordered before contrast scans or during medication follow-up.",
    },
    {
        "name": "Thyroid Panel (TSH, FT3, FT4)",
        "slug": "thyroid-panel-tsh-ft3-ft4",
        "code": "THY-01",
        "category": TestCategory.HORMONE,
        "price_bdt": 2200,
        "fasting_hours": 0,
        "sample_type": "Serum",
        "report_hours": 24,
        "home_collection": True,
        "details": {"includes": ["TSH", "Free T3", "Free T4"]},
        "description": "Comprehensive thyroid hormone assessment via chemiluminescence assay.",
    },
    {
        "name": "Portable 12-Lead Home ECG",
        "slug": "portable-home-ecg-12-lead",
        "code": "ECG-01",
        "category": TestCategory.CARDIAC,
        "price_bdt": 900,
        "fasting_hours": 0,
        "sample_type": "Bedside Tracing",
        "report_hours": 6,
        "home_collection": True,
        "details": {"cardiologist_reviewed": True},
        "description": "Technician performs a 12-lead bedside ECG at home with digital cardiologist sign-off.",
    },
    {
        "name": "Urine Routine & Microscopy (R/M/E)",
        "slug": "urine-routine-microscopy",
        "code": "URN-01",
        "category": TestCategory.URINE,
        "price_bdt": 350,
        "fasting_hours": 0,
        "sample_type": "Midstream Urine",
        "report_hours": 12,
        "home_collection": True,
        "details": {"sterile_container_provided": True},
        "description": "Screens for urinary tract infection, proteinuria, and glycosuria.",
    },
    {
        "name": "Portable Bedside Chest X-Ray",
        "slug": "portable-chest-xray-bedside",
        "code": "XRY-01",
        "category": TestCategory.IMAGING,
        "price_bdt": 2500,
        "fasting_hours": 0,
        "sample_type": "Digital Imaging",
        "report_hours": 12,
        "home_collection": True,
        "details": {"view": "AP Bedside", "radiologist_report": True},
        "description": "Mobile digital X-ray for bedridden or post-surgical patients inside Dhaka city.",
    },
]


async def seed() -> None:
    async with SessionLocal() as session:
        # 1. Seed Users
        existing_emails = set((await session.execute(select(User.email))).scalars().all())
        users_added = 0
        for data in USERS:
            if data["email"] in existing_emails:
                continue
            session.add(
                User(
                    full_name=data["full_name"],
                    email=data["email"],
                    phone=data["phone"],
                    hashed_password=password_hash.hash(data["password"]),
                    role=data["role"],
                )
            )
            users_added += 1

        # 2. Seed Equipment
        existing_eq = set((await session.execute(select(EquipmentItem.slug))).scalars().all())
        eq_added = 0
        for data in EQUIPMENT_ITEMS:
            if data["slug"] in existing_eq:
                continue
            session.add(EquipmentItem(**data))
            eq_added += 1

        # 3. Seed Diagnostic Tests
        existing_tests = set((await session.execute(select(DiagnosticTest.slug))).scalars().all())
        tests_added = 0
        for data in DIAGNOSTIC_TESTS:
            if data["slug"] in existing_tests:
                continue
            session.add(DiagnosticTest(**data))
            tests_added += 1

        await session.flush()

        # 4. Seed Sample Service Requests (only if table is empty)
        req_count = (
            await session.execute(select(func.count()).select_from(ServiceRequest))
        ).scalar_one()
        requests_added = 0
        if req_count == 0:
            customer = (
                await session.execute(
                    select(User).where(User.email == "customer@carerent.com.bd")
                )
            ).scalar_one()

            session.add_all(
                [
                    ServiceRequest(
                        user_id=customer.id,
                        request_type=RequestType.RENTAL,
                        status=RequestStatus.ACTIVE,
                        patient_name="Abdul Karim",
                        contact_phone="01711000003",
                        dhaka_zone="Dhanmondi",
                        address="House 14, Road 7/A, Dhanmondi, Dhaka",
                        preferred_date=date.today() + timedelta(days=1),
                        estimated_total_bdt=19100,
                        items_snapshot=[
                            {
                                "slug": "oxygen-concentrator-5l",
                                "name": "5L Medical Oxygen Concentrator",
                                "plan": "monthly",
                                "quantity": 1,
                                "rate_bdt": 8500,
                                "deposit_bdt": 10000,
                                "delivery_fee_bdt": 600,
                            }
                        ],
                        notes="Discharged from Square Hospital; needs afternoon delivery and demo.",
                    ),
                    ServiceRequest(
                        user_id=customer.id,
                        request_type=RequestType.DIAGNOSTIC,
                        status=RequestStatus.CONFIRMED,
                        patient_name="Salma Begum",
                        contact_phone="01711000003",
                        dhaka_zone="Uttara",
                        address="House 22, Road 11, Sector 4, Uttara, Dhaka",
                        preferred_date=date.today() + timedelta(days=2),
                        estimated_total_bdt=1100,
                        items_snapshot=[
                            {
                                "slug": "cbc-complete-blood-count",
                                "code": "CBC-01",
                                "price_bdt": 500,
                            },
                            {
                                "slug": "serum-creatinine-egfr",
                                "code": "REN-01",
                                "price_bdt": 450,
                            },
                            {"label": "Home Collection Fee", "price_bdt": 150},
                        ],
                        notes="Prefer female phlebotomist between 8:00 AM and 10:00 AM.",
                    ),
                ]
            )
            requests_added = 2

        await session.commit()
        print(
            f"Seed complete -> users: +{users_added}, equipment: +{eq_added}, "
            f"diagnostics: +{tests_added}, requests: +{requests_added}"
        )


if __name__ == "__main__":
    asyncio.run(seed())
