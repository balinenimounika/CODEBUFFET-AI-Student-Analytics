"""
CODEBUFFET — Shared CGPA-Based Placement Package Tier & Eligibility Classifier
Provides uniform, transparent CGPA-to-LPA package brackets across TPO, Faculty,
Institution, and Student portals.
"""

from typing import Any, Dict, List

PACKAGE_TIERS: List[Dict[str, Any]] = [
    {
        "tier_id": "TIER_1",
        "tier_name": "Tier 1 — Super Dream",
        "package_lpa": "18+ LPA",
        "min_cgpa": 9.0,
        "max_cgpa": 10.0,
        "label": "CGPA >= 9.0",
        "description": "Marquee product & quantitative engineering roles (18–45 LPA)",
    },
    {
        "tier_id": "TIER_2",
        "tier_name": "Tier 2 — Dream Product",
        "package_lpa": "10–18 LPA",
        "min_cgpa": 8.0,
        "max_cgpa": 8.999,
        "label": "CGPA 8.0 – 8.99",
        "description": "Cloud, AI, and high-growth product engineering roles (10–18 LPA)",
    },
    {
        "tier_id": "TIER_3",
        "tier_name": "Tier 3 — Core & IT",
        "package_lpa": "6–10 LPA",
        "min_cgpa": 7.0,
        "max_cgpa": 7.999,
        "label": "CGPA 7.0 – 7.99",
        "description": "Enterprise software & consulting placements (6–10 LPA)",
    },
    {
        "tier_id": "TIER_4",
        "tier_name": "Tier 4 — Standard IT",
        "package_lpa": "3.5–6 LPA",
        "min_cgpa": 6.0,
        "max_cgpa": 6.999,
        "label": "CGPA 6.0 – 6.99",
        "description": "Associate software & campus foundation drives (3.5–6 LPA)",
    },
    {
        "tier_id": "RECOVERY",
        "tier_name": "Academic Recovery",
        "package_lpa": "Not Eligible (< 6.0 CGPA)",
        "min_cgpa": 0.0,
        "max_cgpa": 5.999,
        "label": "CGPA < 6.0",
        "description": "Below 6.0 CGPA placement cutoff — remedial mentoring recommended",
    },
]


def classify_cgpa_package(cgpa_value: Any) -> Dict[str, Any]:
    """
    Classifies a student's CGPA into their highest package bracket and returns
    every package tier they are eligible for.
    """
    cgpa = float(cgpa_value or 0.0)
    eligible_packages: List[str] = []
    if cgpa >= 9.0:
        eligible_packages = ["18+ LPA (Super Dream)", "10–18 LPA (Dream Product)", "6–10 LPA (Core & IT)", "3.5–6 LPA (Standard IT)"]
        top = PACKAGE_TIERS[0]
        elig_status = "ELIGIBLE"
    elif cgpa >= 8.0:
        eligible_packages = ["10–18 LPA (Dream Product)", "6–10 LPA (Core & IT)", "3.5–6 LPA (Standard IT)"]
        top = PACKAGE_TIERS[1]
        elig_status = "ELIGIBLE"
    elif cgpa >= 7.0:
        eligible_packages = ["6–10 LPA (Core & IT)", "3.5–6 LPA (Standard IT)"]
        top = PACKAGE_TIERS[2]
        elig_status = "ELIGIBLE"
    elif cgpa >= 6.0:
        eligible_packages = ["3.5–6 LPA (Standard IT)"]
        top = PACKAGE_TIERS[3]
        elig_status = "ELIGIBLE"
    else:
        eligible_packages = []
        top = PACKAGE_TIERS[4]
        elig_status = "INELIGIBLE"

    return {
        "tier_id": top["tier_id"],
        "tier_name": top["tier_name"],
        "package_lpa": top["package_lpa"],
        "eligible_packages": eligible_packages,
        "eligibility_status": elig_status,
    }
