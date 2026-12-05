"""UP Family ID (Ek Parivar, Ek Pehchan) Registry & Proactive Entitlement Engine.

Implements:
1. Real mock database of Uttar Pradesh Family ID households (Rural Lucknow OBC & Urban Varanasi SC).
2. Deterministic proactive scheme eligibility audit based on rules/up_schemes.json without hallucination.
"""

from datetime import date, datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


DEMO_UP_FAMILY_REGISTRY: Dict[str, Dict[str, Any]] = {
    "UP-FID-DEMO-01": {
        "family_id": "UP-FID-DEMO-01",
        "ration_card_no": "218492019482",
        "household_head": "Ram Prasad",
        "state": "Uttar Pradesh",
        "district": "Lucknow",
        "tehsil": "Sadar",
        "village_or_ward": "Alambagh",
        "residence_area": "Rural",
        "caste_category": "OBC",
        "sub_caste": "Kushwaha",
        "annual_income_inr": 185000,
        "members": [
            {
                "member_id": "UP-MEM-01",
                "name": "Ram Prasad",
                "relationship": "Self (Head)",
                "date_of_birth_iso": "1974-04-10",
                "gender": "Male",
                "occupation": "Small Artisan / Farmer",
                "education_level": "Secondary",
            },
            {
                "member_id": "UP-MEM-02",
                "name": "Ramesh Kumar",
                "relationship": "Son",
                "date_of_birth_iso": "2004-06-15",
                "gender": "Male",
                "occupation": "Student",
                "education_level": "Undergraduate (B.A. 2nd Year)",
            },
            {
                "member_id": "UP-MEM-03",
                "name": "Priya Kumar",
                "relationship": "Daughter",
                "date_of_birth_iso": "2009-03-20",
                "gender": "Female",
                "occupation": "Student",
                "education_level": "Secondary (Class 10th)",
            },
            {
                "member_id": "UP-MEM-04",
                "name": "Shanti Devi",
                "relationship": "Mother",
                "date_of_birth_iso": "1962-08-05",
                "gender": "Female",
                "occupation": "Homemaker / Senior Citizen",
                "education_level": "Non-literate",
            },
        ],
    },
    "UP-FID-DEMO-02": {
        "family_id": "UP-FID-DEMO-02",
        "ration_card_no": "219502910481",
        "household_head": "Sunita Gautam",
        "state": "Uttar Pradesh",
        "district": "Varanasi",
        "tehsil": "Sadar",
        "village_or_ward": "Shivpur Ward No. 14",
        "residence_area": "Urban",
        "caste_category": "SC",
        "sub_caste": "Chamar",
        "annual_income_inr": 52000,
        "members": [
            {
                "member_id": "UP-MEM-05",
                "name": "Sunita Gautam",
                "relationship": "Self (Head)",
                "date_of_birth_iso": "1981-11-12",
                "gender": "Female",
                "occupation": "Domestic Worker",
                "education_level": "Primary",
            },
            {
                "member_id": "UP-MEM-06",
                "name": "Ajay Gautam",
                "relationship": "Son",
                "date_of_birth_iso": "2006-02-18",
                "gender": "Male",
                "occupation": "Student",
                "education_level": "Diploma (Polytechnic)",
            },
            {
                "member_id": "UP-MEM-07",
                "name": "Shivnath Gautam",
                "relationship": "Father-in-law",
                "date_of_birth_iso": "1958-01-20",
                "gender": "Male",
                "occupation": "Retired / Senior Citizen",
                "education_level": "Primary",
            },
        ],
    },
}

# Alias standard demo Family ID used in government prompts and hackathon tests
DEMO_UP_FAMILY_REGISTRY["UP-FID-2026-881942"] = {
    **DEMO_UP_FAMILY_REGISTRY["UP-FID-DEMO-01"],
    "family_id": "UP-FID-2026-881942",
}

REQUIRED_DOCUMENTS_BY_SCHEME: Dict[str, List[str]] = {
    "up_post_matric_obc": [
        "Aadhaar Card / Citizen Identity Credential",
        "Valid Income Certificate (<= ₹2,00,000/year, valid within 3 years)",
        "OBC Caste Certificate issued by UP Revenue Department",
        "College Enrollment Verification Slip & Fee Receipt",
    ],
    "up_post_matric_sc_st": [
        "Aadhaar Card / Citizen Identity Credential",
        "Valid Income Certificate (<= ₹2,50,000/year, valid within 3 years)",
        "SC/ST Caste Certificate issued by UP Revenue Department",
        "College / Polytechnic Enrollment Slip & Fee Receipt",
    ],
    "up_old_age_pension": [
        "Aadhaar Card / Age Proof (Age 60+)",
        "BPL / Low Income Certificate (<= ₹46,080 Rural / ₹56,460 Urban)",
        "Bank Passbook seeded with DBT / Aadhaar NPCI",
        "UP Domicile Verification",
    ],
    "up_kanya_sumangala": [
        "Aadhaar Card of Parent/Guardian & Girl Child",
        "Annual Income Certificate (<= ₹3,00,000/year)",
        "UP Domicile Certificate / Family ID Record",
        "Bank Account details (Parent or Girl Child) with DBT active",
        "Birth Certificate or School/College Admission Proof",
    ],
}


def _calculate_age(dob_iso: str, as_of_date: date) -> int:
    """Calculate exact integer age from ISO date string."""
    try:
        born = datetime.strptime(dob_iso, "%Y-%m-%d").date()
        return as_of_date.year - born.year - ((as_of_date.month, as_of_date.day) < (born.month, born.day))
    except Exception:
        return 0


def get_family_record(family_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full household profile from mock UP Family ID database."""
    return DEMO_UP_FAMILY_REGISTRY.get(family_id.strip())


def list_demo_families() -> List[Dict[str, Any]]:
    """List summary of all mock families for quick inspection."""
    return [
        {
            "family_id": fid,
            "household_head": f["household_head"],
            "district": f["district"],
            "residence_area": f["residence_area"],
            "caste_category": f["caste_category"],
            "annual_income_inr": f["annual_income_inr"],
            "member_count": len(f["members"]),
        }
        for fid, f in DEMO_UP_FAMILY_REGISTRY.items()
    ]


def proactive_family_audit(
    family_id: str,
    schemes_config_path: Optional[str] = None,
    as_of_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Deterministically audit all members of a UP Family ID household against rules/up_schemes.json.
    Surfaces eligible schemes and required documents per member without any LLM hallucination.
    """
    family = get_family_record(family_id)
    if not family:
        raise KeyError(f"Family ID '{family_id}' not found in UP Ek Parivar, Ek Pehchan registry.")

    as_of = as_of_date or date.today()

    # Load deterministic schemes definition
    if schemes_config_path:
        cfg_path = Path(schemes_config_path)
    else:
        cfg_path = Path(__file__).resolve().parent.parent / "rules" / "up_schemes.json"

    with open(cfg_path, "r", encoding="utf-8") as f:
        schemes_data = json.load(f)

    schemes_list = schemes_data.get("schemes", [])

    state = family.get("state", "Uttar Pradesh")
    category = family.get("caste_category", "General")
    residence_area = family.get("residence_area", "Rural")
    annual_income = family.get("annual_income_inr", 0)

    audited_members = []
    total_schemes_found = 0

    for m in family.get("members", []):
        dob = m.get("date_of_birth_iso", "")
        age = _calculate_age(dob, as_of)
        gender = m.get("gender", "")
        occupation = (m.get("occupation") or "").lower()
        eligible_schemes = []

        for s in schemes_list:
            scheme_id = s.get("scheme_id")
            elig = s.get("eligibility_rules", {})

            # 1. State Domicile Check
            if s.get("required_state") != state:
                continue

            # 2. Caste Category Check
            allowed_cats = s.get("allowed_categories") or elig.get("allowed_categories") or []
            if allowed_cats and category not in allowed_cats:
                continue

            # 3. Age Range Check (safely handle None bounds)
            min_age = s.get("min_age") if s.get("min_age") is not None else (elig.get("min_age") or 0)
            max_age = s.get("max_age") or elig.get("max_age") or 120
            if not (min_age <= age <= max_age):
                continue

            # 4. Target Gender Check
            target_gender = s.get("target_gender") or elig.get("required_gender")
            if target_gender and gender.lower() != target_gender.lower():
                continue

            # 5. Event / Condition Gate so event-specific relief isn't mis-targeted
            if scheme_id == "up_widow_pension" and not m.get("is_widow"):
                continue
            if scheme_id == "up_divyang_pension" and not m.get("disability_percent"):
                continue
            if scheme_id == "up_krishak_durghatna" and not m.get("accident_claim"):
                continue
            if scheme_id == "up_pm_kisan_agristack" and "farmer" not in occupation and "kisan" not in occupation and "agri" not in occupation and not m.get("has_land"):
                continue

            # 6. Income Cap Check (Rural/Urban, Flat cap, or No-cap schemes)
            income_passed = True
            rural_cap = s.get("max_annual_income_rural_inr") or elig.get("max_annual_income_rural_inr")
            urban_cap = s.get("max_annual_income_urban_inr") or elig.get("max_annual_income_urban_inr")
            flat_cap = s.get("max_annual_income_inr") if s.get("max_annual_income_inr") is not None else elig.get("max_annual_income_inr")

            if elig.get("no_income_cap"):
                income_passed = True
            elif rural_cap is not None and urban_cap is not None:
                cap = rural_cap if residence_area == "Rural" else urban_cap
                if annual_income > cap:
                    income_passed = False
            elif flat_cap is not None:
                if annual_income > flat_cap:
                    income_passed = False

            if not income_passed:
                continue

            # If all deterministic conditions are met, member is eligible!
            slot_labels = [
                f"{sl.get('label_en') or sl.get('label') or sl['slot_id']} ({sl.get('portal_format', 'pdf').upper()} <= {sl.get('max_kb', 100)}KB)"
                for sl in s.get("document_slots", [])
                if sl.get("required")
            ]
            req_docs = REQUIRED_DOCUMENTS_BY_SCHEME.get(scheme_id) or slot_labels or [
                "Aadhaar / Citizen Identity Credential",
                "Income Certificate",
                "UP Domicile Verification",
            ]

            reason = (
                f"Citizen age {age} fits {min_age}-{max_age} bracket; "
                f"caste category '{category}' and annual income Rs. {annual_income:,} satisfy criteria."
            )

            eligible_schemes.append({
                "scheme_id": scheme_id,
                "scheme_name": s.get("scheme_name"),
                "department": s.get("department"),
                "benefit_type": s.get("benefit_type"),
                "description": s.get("description"),
                "official_portal_url": s.get("official_portal_url"),
                "required_documents": req_docs,
                "proactive_reason": reason,
            })
            total_schemes_found += 1

        # Build clean vernacular advisory string for this member
        if eligible_schemes:
            scheme_names = ", ".join(es["scheme_name"] for es in eligible_schemes)
            proactive_alert = f"Proactive Entitlement Alert: {m['name']} is eligible for {len(eligible_schemes)} scheme(s): {scheme_names}."
        else:
            proactive_alert = f"No proactive schemes surfaced for {m['name']} under current income/age brackets."

        audited_members.append({
            "member_id": m.get("member_id"),
            "name": m.get("name"),
            "relationship": m.get("relationship"),
            "date_of_birth_iso": dob,
            "age": age,
            "gender": gender,
            "occupation": m.get("occupation"),
            "education_level": m.get("education_level"),
            "eligible_schemes": eligible_schemes,
            "proactive_alert": proactive_alert,
        })

    return {
        "family_id": family_id,
        "household_head": family.get("household_head"),
        "state": state,
        "district": family.get("district"),
        "tehsil": family.get("tehsil"),
        "village_or_ward": family.get("village_or_ward"),
        "residence_area": residence_area,
        "caste_category": category,
        "annual_income_inr": annual_income,
        "ration_card_no": family.get("ration_card_no"),
        "members": audited_members,
        "total_proactive_schemes_found": total_schemes_found,
        "audit_timestamp_iso": datetime.now().isoformat(),
    }
