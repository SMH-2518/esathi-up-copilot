"""UP Family ID (Ek Parivar, Ek Pehchan) Sandbox Registry & Deterministic Entitlement Engine.

Implements:
1. Dynamic loader over `data/family_registry.json` (20 UP Sandbox Households across Groups 1-4)
   storing raw household/member attributes ONLY (zero hardcoded eligible_schemes verdicts).
2. 100% deterministic proactive scheme matching + near-miss rejection explanations evaluated
   at runtime against `rules/up_schemes.json`.
"""

from __future__ import annotations

from datetime import date, datetime
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
SANDBOX_REGISTRY_PATH = BASE_DIR / "data" / "family_registry.json"
REGISTRY_LABEL = "Sandbox Registry (20 UP Households — API Setu / familyid.up.gov.in Adapter Ready)"

# Legacy demo households kept strictly for backwards compatibility with earlier unit tests
LEGACY_DEMO_FAMILIES: Dict[str, Dict[str, Any]] = {
    "UP-FID-DEMO-01": {
        "family_id": "UP-FID-DEMO-01",
        "group": "Legacy Demo Reference",
        "group_number": 0,
        "note": "Rural Lucknow OBC household",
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
        "children_count": 2,
        "members": [
            {
                "member_id": "UP-MEM-01",
                "name": "Ram Prasad",
                "relationship": "Self (Head)",
                "date_of_birth_iso": "1974-04-10",
                "gender": "Male",
                "occupation": "Small Artisan / Farmer",
                "education_level": "Secondary",
                "trade": "carpenter",
            },
            {
                "member_id": "UP-MEM-02",
                "name": "Ramesh Kumar",
                "relationship": "Son",
                "date_of_birth_iso": "2004-06-15",
                "gender": "Male",
                "occupation": "Student",
                "is_student": True,
                "education_level": "ug",
            },
            {
                "member_id": "UP-MEM-03",
                "name": "Priya Kumar",
                "relationship": "Daughter",
                "date_of_birth_iso": "2009-03-20",
                "gender": "Female",
                "occupation": "Student",
                "is_student": True,
                "education_level": "class_12",
                "is_girl_child_milestone": True,
            },
            {
                "member_id": "UP-MEM-04",
                "name": "Shanti Devi",
                "relationship": "Mother",
                "date_of_birth_iso": "1962-08-05",
                "gender": "Female",
                "occupation": "Homemaker / Senior Citizen",
                "education_level": "Non-literate",
                "has_other_pension": False,
            },
        ],
    },
    "UP-FID-DEMO-02": {
        "family_id": "UP-FID-DEMO-02",
        "group": "Legacy Demo Reference",
        "group_number": 0,
        "note": "Urban Varanasi SC household",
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
        "children_count": 1,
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
                "is_student": True,
                "education_level": "diploma",
            },
            {
                "member_id": "UP-MEM-07",
                "name": "Shivnath Gautam",
                "relationship": "Father-in-law",
                "date_of_birth_iso": "1958-01-20",
                "gender": "Male",
                "occupation": "Retired / Senior Citizen",
                "education_level": "Primary",
                "has_other_pension": False,
            },
        ],
    },
}

REQUIRED_DOCUMENTS_BY_SCHEME: Dict[str, List[str]] = {
    "up_post_matric_obc": [
        "Aadhaar Card / Citizen Identity Credential",
        "Valid Income Certificate (<= Rs. 2,00,000/year, valid within 3 years)",
        "OBC Caste Certificate issued by UP Revenue Department",
        "College Enrollment Verification Slip & Fee Receipt",
    ],
    "up_post_matric_sc_st": [
        "Aadhaar Card / Citizen Identity Credential",
        "Valid Income Certificate (<= Rs. 2,50,000/year, valid within 3 years)",
        "SC/ST Caste Certificate issued by UP Revenue Department",
        "College / Polytechnic Enrollment Slip & Fee Receipt",
    ],
    "up_old_age_pension": [
        "Aadhaar Card / Age Proof (Age 60+)",
        "BPL / Low Income Certificate (<= Rs. 46,080 Rural / Rs. 56,460 Urban)",
        "Bank Passbook seeded with DBT / Aadhaar NPCI",
        "UP Domicile Verification",
    ],
    "up_kanya_sumangala": [
        "Aadhaar Card of Parent/Guardian & Girl Child",
        "Annual Income Certificate (<= Rs. 3,00,000/year)",
        "UP Form-5 Birth / Immunization Proof OR School Admission / Marksheet",
        "Bank Account details (Parent or Girl Child) with DBT active",
    ],
}


def _load_sandbox_households() -> Dict[str, Dict[str, Any]]:
    """Load the 20 raw UP households from data/family_registry.json."""
    records: Dict[str, Dict[str, Any]] = {}
    if SANDBOX_REGISTRY_PATH.exists():
        raw = json.loads(SANDBOX_REGISTRY_PATH.read_text(encoding="utf-8"))
        for hh in raw.get("households", []):
            fid = str(hh.get("family_id", "")).strip()
            if fid:
                records[fid] = hh
    return records


def _merged_registry() -> Dict[str, Dict[str, Any]]:
    combined = dict(LEGACY_DEMO_FAMILIES)
    combined.update(_load_sandbox_households())
    return combined


# Maintain module-level name for backwards compatibility
DEMO_UP_FAMILY_REGISTRY: Dict[str, Dict[str, Any]] = _merged_registry()


def _calculate_age(dob_iso: str, as_of_date: date) -> int:
    """Calculate exact integer age from ISO date string."""
    try:
        born = datetime.strptime(dob_iso, "%Y-%m-%d").date()
        return as_of_date.year - born.year - ((as_of_date.month, as_of_date.day) < (born.month, born.day))
    except Exception:
        return 0


def _is_post_class10(edu_level: Optional[str]) -> bool:
    raw = (edu_level or "").strip().lower()
    if not raw:
        return False
    if raw in {"class_11", "class_12", "diploma", "ug", "pg"}:
        return True
    return any(
        tok in raw
        for tok in ("class 11", "class 12", "11th", "12th", "diploma", "polytechnic", "undergraduate", "b.a", "b.sc", "b.tech", "b.com", "b.ed", "mba", "master", "post graduate")
    )


def _meets_class8(edu_level: Optional[str]) -> bool:
    raw = (edu_level or "").strip().lower()
    if not raw:
        return False
    if raw in {"class_8", "class_9", "class_10", "class_11", "class_12", "diploma", "ug", "pg"}:
        return True
    if any(tok in raw for tok in ("diploma", "polytechnic", "graduate", "degree", "iti", "b.a", "b.sc", "b.tech", "b.com", "secondary")):
        return True
    m = re.search(r"(\d{1,2})", raw)
    return bool(m and int(m.group(1)) >= 8)


def _matches_vishwakarma_trade(trade_raw: Optional[str], scheme_cfg: Dict[str, Any]) -> Optional[str]:
    if not trade_raw:
        return None
    low = trade_raw.strip().lower().replace("_", " ")
    if not low:
        return None
    for canonical in scheme_cfg.get("notified_trades", []):
        if canonical.lower() == low or canonical.lower() in low:
            return canonical
    for canonical, aliases in (scheme_cfg.get("trade_aliases") or {}).items():
        for alias in aliases:
            a_low = alias.lower().replace("_", " ")
            if a_low == low or re.search(rf"\b{re.escape(a_low)}\b", low):
                return canonical
    return None


def get_family_record(family_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full household profile from the Sandbox Registry or legacy fallback."""
    return _merged_registry().get(family_id.strip())


def operator_family_id(identifier: str) -> str:
    """Resolve a sandbox ration card for the operator's household lookup."""
    identifier = identifier.strip()
    if identifier.isdecimal():
        # One legacy demo reused a current household's card number.
        for registry in (_load_sandbox_households(), LEGACY_DEMO_FAMILIES):
            for fid, record in registry.items():
                if str(record.get("ration_card_no", "")) == identifier:
                    return fid
    return identifier


def list_demo_families() -> List[Dict[str, Any]]:
    """List summary of the 20 Sandbox UP households grouped cleanly."""
    sandbox = _load_sandbox_households()
    source = sandbox if sandbox else LEGACY_DEMO_FAMILIES
    return [
        {
            "family_id": fid,
            "household_head": f["household_head"],
            "district": f["district"],
            "residence_area": f["residence_area"],
            "caste_category": f["caste_category"],
            "annual_income_inr": f["annual_income_inr"],
            "member_count": len(f.get("members", [])),
            "group": f.get("group", "Sandbox Group"),
            "group_number": f.get("group_number", 1),
            "note": f.get("note", ""),
        }
        for fid, f in source.items()
    ]


def list_sandbox_samples() -> Dict[str, Any]:
    """Return compact directory of all 20 sandbox households grouped into Groups 1-4."""
    items = list_demo_families()
    groups: Dict[int, Dict[str, Any]] = {}
    for item in items:
        gnum = int(item.get("group_number", 1))
        if gnum not in groups:
            groups[gnum] = {
                "group_number": gnum,
                "group_label": item.get("group", f"Group {gnum}"),
                "households": [],
            }
        groups[gnum]["households"].append(item)

    return {
        "registry_label": REGISTRY_LABEL,
        "total": len(items),
        "groups": [groups[k] for k in sorted(groups.keys())],
        "households": items,
    }


def _format_inr_indian(amount: int) -> str:
    """Format an integer INR amount using Indian comma grouping (e.g. ₹72,000+)."""
    val = max(0, int(amount))
    if val == 0:
        return "₹0"
    s = str(val)
    if len(s) <= 3:
        return f"₹{s}+"
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.insert(0, rest)
    return f"₹{','.join(parts)},{last3}+"


def proactive_family_audit(
    family_id: str,
    schemes_config_path: Optional[str] = None,
    as_of_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Deterministically audit every member of a UP Family ID household against `rules/up_schemes.json`.
    Computes all eligible_schemes AND boundary rejected_explanations live at runtime.
    """
    family = get_family_record(family_id)
    if not family:
        raise KeyError(f"Family ID '{family_id}' not found in UP Ek Parivar, Ek Pehchan registry.")

    as_of = as_of_date or date.today()
    cfg_path = Path(schemes_config_path) if schemes_config_path else (BASE_DIR / "rules" / "up_schemes.json")
    schemes_list = json.loads(cfg_path.read_text(encoding="utf-8")).get("schemes", [])

    state = family.get("state", "Uttar Pradesh")
    category = family.get("caste_category", "General")
    residence_area = family.get("residence_area", "Rural")
    annual_income = int(family.get("annual_income_inr") or 0)
    children_count = int(family.get("children_count") if family.get("children_count") is not None else 2)

    audited_members: List[Dict[str, Any]] = []
    total_schemes_found = 0
    eligible_members_count = 0
    blocked_schemes_count = 0
    total_benefit_unlocked_inr = 0

    for m in family.get("members", []):
        dob = m.get("date_of_birth_iso", "")
        if m.get("age") is not None:
            age = int(m["age"])
            if not dob:
                dob = f"{as_of.year - age:04d}-01-01"
        else:
            age = _calculate_age(dob, as_of)

        gender = (m.get("gender") or "").strip()
        is_student = bool(m.get("is_student"))
        edu_level = m.get("education_level")
        is_girl_milestone = bool(m.get("is_girl_child_milestone"))
        is_widow = bool(m.get("is_widow"))
        is_unmarried = bool(m.get("is_unmarried"))
        marriage_planned = bool(m.get("marriage_planned"))
        has_other_pension = bool(m.get("has_other_pension"))
        disability_pct = m.get("disability_percent")
        has_khatauni = bool(m.get("has_khatauni"))
        is_bataidar = bool(m.get("is_bataidar"))
        accident_days_ago = m.get("accident_days_ago")
        is_taxpayer = bool(m.get("is_taxpayer"))
        govt_pension_monthly = int(m.get("govt_pension_monthly") or 0)
        has_active_loan_subsidy = bool(m.get("has_active_loan_subsidy"))
        has_skill_cert = bool(m.get("has_skill_cert"))
        seeking_enterprise_loan = bool(m.get("seeking_enterprise_loan"))
        trade_raw = m.get("trade")
        toolkit_months_ago = m.get("toolkit_months_ago")
        birth_order = m.get("birth_order")

        eligible_schemes: List[Dict[str, Any]] = []
        rejected_explanations: List[str] = []
        blocked_statutory = []

        for s in schemes_list:
            scheme_id = s.get("scheme_id")
            elig = s.get("eligibility_rules", {})

            if s.get("required_state") != state:
                continue

            allowed_cats = s.get("allowed_categories") or elig.get("allowed_categories") or []
            min_age = s.get("min_age") if s.get("min_age") is not None else (elig.get("min_age") or 0)
            max_age = s.get("max_age") or elig.get("max_age") or 120

            matched = False
            reason = ""
            previous_rejections = len(rejected_explanations)

            if scheme_id == "up_post_matric_obc":
                if category in allowed_cats and is_student and _is_post_class10(edu_level):
                    cap = int(elig.get("max_annual_income_inr") or 200000)
                    if annual_income <= cap:
                        matched = True
                        reason = f"OBC post-Class 10 student ({edu_level}), income Rs. {annual_income:,} <= Rs. {cap:,}."
                    else:
                        rejected_explanations.append(
                            f"OBC Post-Matric Scholarship blocked: Rs. {annual_income:,} > Rs. {cap:,} cap"
                        )

            elif scheme_id == "up_post_matric_sc_st":
                if category in allowed_cats and is_student and _is_post_class10(edu_level):
                    cap = int(elig.get("max_annual_income_inr") or 250000)
                    if annual_income <= cap:
                        matched = True
                        reason = f"{category} post-Class 10 student ({edu_level}), income Rs. {annual_income:,} <= Rs. {cap:,}."
                    else:
                        rejected_explanations.append(
                            f"SC/ST Post-Matric Scholarship blocked: Rs. {annual_income:,} > Rs. {cap:,} cap"
                        )

            elif scheme_id == "up_kanya_sumangala":
                if gender.lower() == "female" and is_girl_milestone:
                    cap = int(elig.get("max_annual_income_inr") or 300000)
                    max_children = int(elig.get("max_children_per_family") or 2)
                    if children_count > max_children or (birth_order is not None and int(birth_order) > max_children):
                        rejected_explanations.append(
                            f"MKSY blocked: {max(children_count, int(birth_order or 0))} children exceeds 2-child norm"
                        )
                    elif annual_income > cap:
                        rejected_explanations.append(
                            f"MKSY blocked: Rs. {annual_income:,} > Rs. {cap:,} cap"
                        )
                    elif min_age <= age <= max_age:
                        matched = True
                        reason = f"Female milestone beneficiary (age {age}), <= {max_children} children, income Rs. {annual_income:,} <= Rs. {cap:,}."

            elif scheme_id == "up_old_age_pension":
                if age >= int(elig.get("min_age") or 60):
                    cap = int(
                        elig.get("max_annual_income_rural_inr", 46080)
                        if residence_area == "Rural"
                        else elig.get("max_annual_income_urban_inr", 56460)
                    )
                    if has_other_pension or govt_pension_monthly > 0:
                        rejected_explanations.append("Old Age Pension blocked: already receiving another govt pension")
                    elif annual_income > cap:
                        rejected_explanations.append(
                            f"Old Age Pension blocked: Rs. {annual_income:,} > Rs. {cap:,} {residence_area} cap"
                        )
                    else:
                        matched = True
                        reason = f"Senior citizen (age {age} >= 60), {residence_area} income Rs. {annual_income:,} <= Rs. {cap:,}."

            elif scheme_id == "up_widow_pension":
                if gender.lower() == "female" and is_widow and age >= int(elig.get("min_age") or 18):
                    cap = int(elig.get("max_annual_income_inr") or 200000)
                    if has_other_pension or govt_pension_monthly > 0:
                        rejected_explanations.append("Widow Pension blocked: receiving another govt pension")
                    elif annual_income > cap:
                        rejected_explanations.append(
                            f"Widow Pension blocked: Rs. {annual_income:,} > Rs. {cap:,} cap"
                        )
                    else:
                        matched = True
                        reason = f"Widow beneficiary (age {age}), income Rs. {annual_income:,} <= Rs. {cap:,}."

            elif scheme_id == "up_divyang_pension":
                if disability_pct is not None and age >= int(elig.get("min_age") or 18):
                    min_pct = int(elig.get("min_disability_percent") or 40)
                    cap = int(
                        elig.get("max_annual_income_rural_inr", 46080)
                        if residence_area == "Rural"
                        else elig.get("max_annual_income_urban_inr", 56460)
                    )
                    if m.get("is_leprosy_cured") and elig.get("leprosy_max_annual_income_inr"):
                        cap = int(elig["leprosy_max_annual_income_inr"])
                    if int(disability_pct) < min_pct:
                        rejected_explanations.append(f"Divyangjan blocked: {disability_pct}% < {min_pct}% cutoff")
                    elif has_other_pension or govt_pension_monthly > 0:
                        rejected_explanations.append("Divyangjan blocked: receiving another govt pension")
                    elif annual_income > cap:
                        rejected_explanations.append(
                            f"Divyangjan blocked: Rs. {annual_income:,} > Rs. {cap:,} {residence_area} cap"
                        )
                    else:
                        matched = True
                        reason = f"Divyang beneficiary ({disability_pct}% >= {min_pct}%), {residence_area} income Rs. {annual_income:,} <= Rs. {cap:,}."

            elif scheme_id == "up_samuhik_vivah":
                if gender.lower() == "female" and (is_unmarried or is_widow) and marriage_planned:
                    bride_min = int(elig.get("bride_min_age") or 18)
                    cap = int(elig.get("max_annual_income_inr") or 300000)
                    if age < bride_min:
                        rejected_explanations.append(f"Samuhik Vivah blocked: bride age {age} < {bride_min} minimum")
                    elif annual_income > cap:
                        rejected_explanations.append(
                            f"Samuhik Vivah blocked: Rs. {annual_income:,} > Rs. {cap:,} cap"
                        )
                    else:
                        matched = True
                        reason = f"Eligible bride (age {age} >= {bride_min}), income Rs. {annual_income:,} <= Rs. {cap:,}."

            elif scheme_id == "up_pm_kisan_agristack":
                if has_khatauni and age >= 18:
                    if is_taxpayer or govt_pension_monthly >= 10000:
                        rejected_explanations.append(
                            "PM-KISAN blocked: income taxpayer or govt pensioner (>= Rs. 10,000/mo) exclusion"
                        )
                    else:
                        matched = True
                        reason = "Khatauni landholding UP farmer with zero income-tax / high-pension exclusions."

            elif scheme_id == "up_krishak_durghatna":
                if (has_khatauni or is_bataidar) and accident_days_ago is not None:
                    hard_cap = int(elig.get("claim_hard_cap_days") or 75)
                    if not (18 <= age <= 70):
                        rejected_explanations.append(f"Krishak Durghatna blocked: age {age} outside 18-70 range")
                    elif int(accident_days_ago) > hard_cap or int(accident_days_ago) < 0:
                        rejected_explanations.append(
                            f"Krishak Durghatna blocked: {accident_days_ago} days > {hard_cap}-day hard cap"
                        )
                    else:
                        matched = True
                        reason = f"Farmer / Bataidar claim within {accident_days_ago} days (<= {hard_cap}-day window)."

            elif scheme_id == "up_cm_yuva":
                if seeking_enterprise_loan:
                    if not (21 <= age <= 40):
                        rejected_explanations.append(f"CM-YUVA blocked: age {age} outside 21-40 bracket")
                    elif not _meets_class8(edu_level):
                        rejected_explanations.append("CM-YUVA blocked: minimum Class 8 qualification required")
                    elif not has_skill_cert:
                        rejected_explanations.append("CM-YUVA blocked: recognized skill training certificate required")
                    elif has_active_loan_subsidy:
                        rejected_explanations.append("CM-YUVA blocked: active central/state loan subsidy present")
                    else:
                        matched = True
                        reason = f"Youth entrepreneur (age {age}, {edu_level}, skill cert verified, no prior loan subsidy)."

            elif scheme_id == "up_vishwakarma_2":
                canonical_trade = _matches_vishwakarma_trade(trade_raw, s)
                if trade_raw:
                    if age < 18:
                        rejected_explanations.append(f"VSSY 2.0 blocked: age {age} < 18 minimum")
                    elif toolkit_months_ago is not None and int(toolkit_months_ago) < 24:
                        rejected_explanations.append(
                            f"VSSY 2.0 blocked: toolkit taken {toolkit_months_ago} months ago (<24 mo cooldown)"
                        )
                    elif not canonical_trade:
                        rejected_explanations.append(f"VSSY 2.0 blocked: '{trade_raw}' not in 25 notified trades")
                    else:
                        matched = True
                        reason = f"Artisan trade '{canonical_trade}' in 25 notified crafts, no toolkit cooldown conflict."

            if not matched:
                blocked_statutory.extend(
                    {"scheme_id": scheme_id, "scheme_name": s["scheme_name"], "reason": rejection}
                    for rejection in rejected_explanations[previous_rejections:]
                )
                continue

            slot_labels = [
                f"{sl.get('label_en') or sl.get('label') or sl['slot_id']} ({sl.get('portal_format', 'pdf').upper()} <= {sl.get('max_kb', 100)}KB)"
                for sl in s.get("document_slots", [])
                if sl.get("required")
            ]
            req_docs = REQUIRED_DOCUMENTS_BY_SCHEME.get(scheme_id) or slot_labels or [
                "Aadhaar / Citizen Identity Credential",
                "UP Domicile Verification",
            ]

            scheme_benefit_inr = int(s.get("annual_benefit_inr") or 0)
            total_benefit_unlocked_inr += scheme_benefit_inr

            eligible_schemes.append({
                "scheme_id": scheme_id,
                "scheme_name": s.get("scheme_name"),
                "department": s.get("department"),
                "benefit_type": s.get("benefit_type"),
                "annual_benefit_inr": scheme_benefit_inr,
                "description": s.get("description"),
                "official_portal_url": s.get("official_portal_url"),
                "required_documents": req_docs,
                "proactive_reason": reason,
            })
            total_schemes_found += 1

        if eligible_schemes:
            eligible_members_count += 1
        blocked_schemes_count += len(rejected_explanations)

        if eligible_schemes:
            scheme_names = ", ".join(es["scheme_name"] for es in eligible_schemes)
            proactive_alert = f"Proactive Entitlement Alert: {m['name']} is eligible for {len(eligible_schemes)} scheme(s): {scheme_names}."
        else:
            proactive_alert = f"No proactive schemes surfaced for {m['name']} under current rules."

        audited_members.append({
            "member_id": m.get("member_id"),
            "name": m.get("name"),
            "relationship": m.get("relationship"),
            "date_of_birth_iso": dob,
            "age": age,
            "gender": gender,
            "occupation": m.get("occupation"),
            "education_level": edu_level,
            "eligible_schemes": eligible_schemes,
            "rejected_explanations": rejected_explanations,
            "blocked_statutory": blocked_statutory,
            "proactive_alert": proactive_alert,
        })

    return {
        "family_id": family_id,
        "registry_label": REGISTRY_LABEL,
        "group": family.get("group", "Sandbox Group"),
        "note": family.get("note", ""),
        "household_head": family.get("household_head"),
        "state": state,
        "district": family.get("district"),
        "tehsil": family.get("tehsil"),
        "village_or_ward": family.get("village_or_ward"),
        "residence_area": residence_area,
        "caste_category": category,
        "annual_income_inr": annual_income,
        "children_count": children_count,
        "ration_card_no": family.get("ration_card_no"),
        "members": audited_members,
        "total_proactive_schemes_found": total_schemes_found,
        "eligible_members_count": eligible_members_count,
        "matched_schemes_count": total_schemes_found,
        "blocked_schemes_count": blocked_schemes_count,
        "total_benefit_unlocked_inr": total_benefit_unlocked_inr,
        "total_benefit_unlocked_formatted": _format_inr_indian(total_benefit_unlocked_inr),
        "audit_timestamp_iso": datetime.now().isoformat(),
    }


def simulate_citizen_eligibility(
    params: Dict[str, Any],
    schemes_config_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Pure-Python zero-LLM What-If Simulator evaluating all 11 UP welfare schemes
    against hypothetical citizen parameters in < 5 ms.
    """
    t0 = datetime.now()
    cfg_path = Path(schemes_config_path) if schemes_config_path else (BASE_DIR / "rules" / "up_schemes.json")
    schemes_list = json.loads(cfg_path.read_text(encoding="utf-8")).get("schemes", [])

    age = int(params.get("age") if params.get("age") is not None else 20)
    annual_income = int(params.get("annual_income_inr") if params.get("annual_income_inr") is not None else 42000)
    category = str(params.get("caste_category") or "OBC").strip()
    residence_area = str(params.get("residence_area") or "Rural").strip()
    gender = str(params.get("gender") or "Male").strip()
    disability_pct = int(params.get("disability_pct") or 0)
    is_student = bool(params.get("is_student", False))
    edu_level = str(params.get("education_level") or ("B.A. 2nd Year" if is_student else "Class 10"))
    has_khatauni = bool(params.get("has_land_record", False))
    marital_status = str(params.get("marital_status") or "Single").strip()
    is_widow = marital_status.lower() == "widow"
    is_unmarried = marital_status.lower() == "single"
    income_cert_age_years = float(params.get("income_cert_age_years") if params.get("income_cert_age_years") is not None else 1.0)
    cert_valid = income_cert_age_years <= 3.0
    toolkit_months_ago = params.get("months_since_last_toolkit")
    if toolkit_months_ago is not None and toolkit_months_ago != "":
        toolkit_months_ago = int(toolkit_months_ago)
    else:
        toolkit_months_ago = None
    seeking_enterprise_loan = bool(params.get("seeking_enterprise_loan", False))
    trade_raw = str(params.get("trade") or "").strip()
    children_count = int(params.get("children_count") if params.get("children_count") is not None else 2)
    accident_days_ago = params.get("accident_days_ago")
    if accident_days_ago is not None and accident_days_ago != "":
        accident_days_ago = int(accident_days_ago)
    else:
        accident_days_ago = None
    is_girl_milestone = bool(params.get("is_girl_milestone", gender.lower() == "female" and age <= 25))
    marriage_planned = bool(params.get("marriage_planned", marital_status.lower() in {"single", "widow"} and gender.lower() == "female" and age >= 18))
    has_other_pension = bool(params.get("has_other_pension", False))
    is_taxpayer = bool(params.get("is_taxpayer", False))
    govt_pension_monthly = int(params.get("govt_pension_monthly") or 0)
    has_skill_cert = bool(params.get("has_skill_cert", False))
    has_active_loan_subsidy = bool(params.get("has_active_loan_subsidy", False))

    results: List[Dict[str, Any]] = []
    eligible_count = 0
    total_benefit_inr = 0

    for s in schemes_list:
        scheme_id = s.get("scheme_id", "")
        elig = s.get("eligibility_rules", {})
        allowed_cats = s.get("allowed_categories") or elig.get("allowed_categories") or []
        min_age = int(s.get("min_age") if s.get("min_age") is not None else (elig.get("min_age") or 0))
        max_age = int(s.get("max_age") or elig.get("max_age") or 120)

        eligible = False
        reason = ""

        if scheme_id == "up_post_matric_obc":
            cap = int(elig.get("max_annual_income_inr") or 200000)
            if not cert_valid:
                reason = f"Blocked: Income Cert age {income_cert_age_years:.1f} yrs exceeds UP 3.0-yr limit."
            elif category not in allowed_cats:
                reason = f"Requires OBC category (selected: {category})."
            elif not is_student or not _is_post_class10(edu_level):
                reason = "Requires enrolled post-Class 10 student status."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} exceeds OBC cap INR {cap:,}."
            else:
                eligible = True
                reason = f"Eligible: OBC student, income INR {annual_income:,} <= INR {cap:,}, cert active ({income_cert_age_years:.1f} yrs)."

        elif scheme_id == "up_post_matric_sc_st":
            cap = int(elig.get("max_annual_income_inr") or 250000)
            if not cert_valid:
                reason = f"Blocked: Income Cert age {income_cert_age_years:.1f} yrs exceeds UP 3.0-yr limit."
            elif category not in allowed_cats:
                reason = f"Requires SC or ST category (selected: {category})."
            elif not is_student or not _is_post_class10(edu_level):
                reason = "Requires enrolled post-Class 10 student status."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} exceeds SC/ST cap INR {cap:,}."
            else:
                eligible = True
                reason = f"Eligible: {category} student, income INR {annual_income:,} <= INR {cap:,}."

        elif scheme_id == "up_kanya_sumangala":
            cap = int(elig.get("max_annual_income_inr") or 300000)
            max_children = int(elig.get("max_children_per_family") or 2)
            if gender.lower() != "female":
                reason = "Applicable to female beneficiaries only."
            elif not (min_age <= age <= max_age) or not is_girl_milestone:
                reason = f"Requires female milestone beneficiary aged {min_age}-{max_age} yrs."
            elif children_count > max_children:
                reason = f"Family children count ({children_count}) exceeds 2-child norm."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} exceeds MKSY cap INR {cap:,}."
            else:
                eligible = True
                reason = f"Eligible: Female milestone (age {age}), <= 2 children, income INR {annual_income:,} <= INR {cap:,}."

        elif scheme_id == "up_old_age_pension":
            cap = int(
                elig.get("max_annual_income_rural_inr", 46080)
                if residence_area == "Rural"
                else elig.get("max_annual_income_urban_inr", 56460)
            )
            min_oap = int(elig.get("min_age") or 60)
            if not cert_valid:
                reason = f"Blocked: Income Cert age {income_cert_age_years:.1f} yrs exceeds UP 3.0-yr limit."
            elif age < min_oap:
                reason = f"Age {age} below {min_oap}-year senior citizen minimum."
            elif has_other_pension or govt_pension_monthly > 0:
                reason = "Blocked: receiving another govt pension."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} > {residence_area} ceiling INR {cap:,}."
            else:
                eligible = True
                reason = f"Eligible: Senior citizen (age {age} >= {min_oap}), {residence_area} income INR {annual_income:,} <= INR {cap:,}."

        elif scheme_id == "up_widow_pension":
            cap = int(elig.get("max_annual_income_inr") or 200000)
            if not cert_valid:
                reason = f"Blocked: Income Cert age {income_cert_age_years:.1f} yrs exceeds UP 3.0-yr limit."
            elif gender.lower() != "female" or not is_widow:
                reason = "Requires widowed female beneficiary status."
            elif age < int(elig.get("min_age") or 18):
                reason = f"Age {age} below 18-year minimum."
            elif has_other_pension or govt_pension_monthly > 0:
                reason = "Blocked: receiving another govt pension."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} exceeds Widow Pension cap INR {cap:,}."
            else:
                eligible = True
                reason = f"Eligible: Destitute widow (age {age}), income INR {annual_income:,} <= INR {cap:,}."

        elif scheme_id == "up_divyang_pension":
            min_pct = int(elig.get("min_disability_percent") or 40)
            cap = int(
                elig.get("max_annual_income_rural_inr", 46080)
                if residence_area == "Rural"
                else elig.get("max_annual_income_urban_inr", 56460)
            )
            if not cert_valid:
                reason = f"Blocked: Income Cert age {income_cert_age_years:.1f} yrs exceeds UP 3.0-yr limit."
            elif disability_pct < min_pct:
                reason = f"Disability {disability_pct}% below {min_pct}% RPwD threshold."
            elif age < int(elig.get("min_age") or 18):
                reason = f"Age {age} below 18-year minimum."
            elif has_other_pension or govt_pension_monthly > 0:
                reason = "Blocked: receiving another govt pension."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} > {residence_area} ceiling INR {cap:,}."
            else:
                eligible = True
                reason = f"Eligible: UDID {disability_pct}% >= {min_pct}%, {residence_area} income INR {annual_income:,} <= INR {cap:,}."

        elif scheme_id == "up_samuhik_vivah":
            cap = int(elig.get("max_annual_income_inr") or 300000)
            bride_min = int(elig.get("bride_min_age") or 18)
            if gender.lower() != "female" or not (is_unmarried or is_widow) or not marriage_planned:
                reason = "Applies to unmarried/widow female applicants planning marriage."
            elif age < bride_min:
                reason = f"Bride age {age} below {bride_min}-year minimum."
            elif annual_income > cap:
                reason = f"Income INR {annual_income:,} exceeds INR {cap:,} cap."
            else:
                eligible = True
                reason = f"Eligible: Unmarried/widow bride (age {age} >= {bride_min}), income INR {annual_income:,} <= INR {cap:,}."

        elif scheme_id == "up_pm_kisan_agristack":
            if not has_khatauni:
                reason = "Requires Khatauni land record in applicant name."
            elif age < 18:
                reason = f"Age {age} below 18 minimum."
            elif is_taxpayer or govt_pension_monthly >= 10000:
                reason = "Excluded: income taxpayer or govt pensioner >= INR 10,000/mo."
            else:
                eligible = True
                reason = "Eligible: Landholding UP farmer (Khatauni verified) with zero exclusions."

        elif scheme_id == "up_krishak_durghatna":
            hard_cap = int(elig.get("claim_hard_cap_days") or 75)
            if not has_khatauni:
                reason = "Requires UP Khatauni / recorded Bataidar cultivator proof."
            elif accident_days_ago is None:
                reason = "Applies upon qualifying accident/disability claim within 75 days."
            elif not (18 <= age <= 70):
                reason = f"Age {age} outside 18-70 farmer window."
            elif accident_days_ago > hard_cap or accident_days_ago < 0:
                reason = f"Blocked: {accident_days_ago} days exceeds {hard_cap}-day hard filing cap."
            else:
                eligible = True
                reason = f"Eligible: Claim at {accident_days_ago} days (<= {hard_cap}-day window), age {age}."

        elif scheme_id == "up_cm_yuva":
            if not seeking_enterprise_loan:
                reason = "Enable 'Seeking CM-YUVA Enterprise Loan' to evaluate self-employment bracket."
            elif not (21 <= age <= 40):
                reason = f"Age {age} outside 21-40 youth entrepreneur window."
            elif not _meets_class8(edu_level):
                reason = "Requires minimum Class 8 education."
            elif not has_skill_cert:
                reason = "Requires recognized skill certificate."
            elif has_active_loan_subsidy:
                reason = "Blocked: active govt loan subsidy conflict."
            else:
                eligible = True
                reason = f"Eligible: Youth entrepreneur (age {age}, Class 8+, skill cert verified)."

        elif scheme_id == "up_vishwakarma_2":
            canonical_trade = _matches_vishwakarma_trade(trade_raw, s)
            if not trade_raw:
                reason = "Specify a notified traditional/technical trade (e.g., Tailor, Carpenter) to evaluate."
            elif age < 18:
                reason = f"Age {age} below 18-year minimum."
            elif toolkit_months_ago is not None and toolkit_months_ago < 24:
                reason = f"Blocked: Previous toolkit received {toolkit_months_ago} mo ago (< 24 mo cooldown)."
            elif not canonical_trade:
                reason = f"Trade '{trade_raw}' not in 25 notified VSSY 2.0 trades."
            else:
                eligible = True
                reason = f"Eligible: Notified craft '{canonical_trade}', toolkit cooldown satisfied."

        benefit = int(s.get("annual_benefit_inr") or 0)
        if eligible:
            eligible_count += 1
            total_benefit_inr += benefit

        results.append({
            "scheme_id": scheme_id,
            "scheme_name": s.get("scheme_name"),
            "department": s.get("department"),
            "benefit_type": s.get("benefit_type"),
            "annual_benefit_inr": benefit,
            "eligible": eligible,
            "reason": reason,
        })

    eval_ms = round((datetime.now() - t0).total_seconds() * 1000.0, 2)
    return {
        "total_schemes": len(results),
        "eligible_count": eligible_count,
        "blocked_count": len(results) - eligible_count,
        "total_annual_benefit_inr": total_benefit_inr,
        "total_annual_benefit_formatted": _format_inr_indian(total_benefit_inr),
        "income_cert_valid": cert_valid,
        "eval_ms": eval_ms,
        "schemes": results,
    }
