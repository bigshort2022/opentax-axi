"""Deterministic synthetic households: illustrative data, not taxpayer records or statistics.

Only the amounts in BASIS come from a public statistic. Everything else is an
illustrative choice. Identifiers use never-issued ranges (Social Security area 000,
employer identification prefix 00), so no record can match a person or employer and
upstream e-file identity rules reject every return built from them.
"""

import random

from .contracts import PublicCodeError

SCHEMA = "synthetic-households/1"
TAX_YEAR = 2025
ARCHETYPES = ("wage-earner", "small-business-owner")
MAX_COUNT = 50

_WAGES = 62608
_RECEIPTS = 67154
_EXPENSES = 53960
BASIS = (
    {
        "parameter": "wage-earner W-2 box 1 wages",
        "value": _WAGES,
        "derivation": "$1,204 median usual weekly earnings of full-time wage and salary "
        "workers, 2025 annual average, times 52",
        "source": "U.S. Bureau of Labor Statistics, The Economics Daily, 2026-02-27",
        "url": "https://www.bls.gov/opub/ted/2026/median-weekly-earnings-were-1204-in-2025.htm",
    },
    {
        "parameter": "small-business-owner Schedule C gross receipts",
        "value": _RECEIPTS,
        "derivation": "$2,080.7 billion business receipts over 30,983.8 thousand nonfarm sole "
        "proprietorship returns, tax year 2022, not adjusted for inflation",
        "source": "IRS Statistics of Income, Sole Proprietorship Returns, Tax Year 2022, Figure A",
        "url": "https://www.irs.gov/pub/irs-soi/soi-a-insp-id2502.pdf",
    },
    {
        "parameter": "small-business-owner Schedule C total expenses",
        "value": _EXPENSES,
        "derivation": "$1,671.9 billion business deductions over the same 30,983.8 thousand "
        "returns, tax year 2022, not adjusted for inflation",
        "source": "IRS Statistics of Income, Sole Proprietorship Returns, Tax Year 2022, Figure A",
        "url": "https://www.irs.gov/pub/irs-soi/soi-a-insp-id2502.pdf",
    },
)
# Illustrative split of total expenses; the remainder goes to other expenses.
_EXPENSE_SHARES = (
    ("line_8_advertising", 0.05),
    ("line_15_insurance", 0.06),
    ("line_17_professional_services", 0.08),
    ("line_18_office_expense", 0.10),
    ("line_22_supplies", 0.30),
    ("line_23_taxes_licenses", 0.04),
    ("line_25_utilities", 0.12),
)
_QUARTER_DATES = ("2025-04-15", "2025-06-16", "2025-09-15", "2026-01-15")


def _general(serial, last_name, occupation):
    return {
        "filing_status": "single",
        "taxpayer_first_name": "Sample",
        "taxpayer_last_name": last_name,
        "taxpayer_ssn": f"000-00-{serial:04d}",
        "taxpayer_dob": "1985-01-01",
        "taxpayer_occupation": occupation,
        "address_line1": f"{serial} Example Street",
        "address_city": "Anytown",
        "address_state": "CA",
        "address_zip": "90001",
        "digital_assets": False,
    }


def _wage_statement(wages):
    return {
        "box1_wages": wages,
        "box3_ss_wages": wages,
        "box4_ss_withheld": round(wages * 0.062, 2),
        "box5_medicare_wages": wages,
        "box6_medicare_withheld": round(wages * 0.0145, 2),
    }


def _wage_earner(name, serial, factor):
    wages = round(_WAGES * factor)
    return {
        "entries": [
            {
                "key": "general",
                "node_type": "general",
                "fields": _general(serial, "Wageearner", "Synthetic employee"),
            },
            {
                "key": "w2",
                "node_type": "w2",
                "fields": {
                    "employer_ein": f"00-{serial:07d}",
                    "employer_name": "Synthetic Employer LLC",
                    "employer_address_line1": "1 Example Plaza",
                    "employer_address_city": "Anytown",
                    "employer_address_state": "CA",
                    "employer_address_zip": "90001",
                    "employee_ssn": f"000-00-{serial:04d}",
                    "source_document_reference": f"synthetic-w2-{name}",
                    **_wage_statement(wages),
                    "box2_fed_withheld": round(wages * 0.10),
                    "box12_entries": [{"code": "DD", "amount": 8500}],
                },
            },
            {
                "key": "interest",
                "node_type": "f1099int",
                "fields": {
                    "payer_name": "Synthetic Bank",
                    "payer_tin": f"00-{9000000 + serial:07d}",
                    "recipient_tin": f"00000{serial:04d}",
                    "source_document_reference": f"synthetic-1099int-{name}",
                    "box1": 300,
                },
            },
        ],
        "correction": {
            "entry": "w2",
            "reason": "Corrected wage statement restates wages $500 higher.",
            "patch": _wage_statement(wages + 500),
        },
    }


def _business_owner(name, serial, factor):
    receipts, expenses = round(_RECEIPTS * factor), round(_EXPENSES * factor)
    lines = {line: round(expenses * share) for line, share in _EXPENSE_SHARES}
    lines["line_27b_other_expenses"] = expenses - sum(lines.values())
    quarterly = max(50, round((receipts - expenses) * 0.06 / 50) * 50)
    return {
        "entries": [
            {
                "key": "general",
                "node_type": "general",
                "fields": _general(serial, "Proprietor", "Synthetic consultant"),
            },
            {
                "key": "business",
                "node_type": "schedule_c",
                "fields": {
                    "line_a_principal_business": "Synthetic consulting services",
                    "line_b_business_code": "541990",
                    "line_c_business_name": "Synthetic Sole Proprietorship",
                    "business_reference": f"synthetic-business-{name}",
                    "line_f_accounting_method": "cash",
                    "line_g_material_participation": True,
                    "line_1_gross_receipts": receipts,
                    **lines,
                },
            },
            {
                "key": "estimates",
                "node_type": "f1040es",
                "fields": {
                    **{f"payment_q{quarter}": quarterly for quarter in range(1, 5)},
                    "quarter_payment_records": [
                        {
                            "tax_year": TAX_YEAR,
                            "quarter": f"q{quarter}",
                            "amount": quarterly,
                            "payer_tin": f"000-00-{serial:04d}",
                            "payment_date": date,
                            "payment_record_reference": f"synthetic-estimate-{name}-q{quarter}",
                        }
                        for quarter, date in enumerate(_QUARTER_DATES, 1)
                    ],
                },
            },
        ],
        "correction": {
            "entry": "business",
            "reason": "A late-reported client payment raises gross receipts by $1,200.",
            "patch": {"line_1_gross_receipts": receipts + 1200},
        },
    }


_BUILDERS = {"wage-earner": _wage_earner, "small-business-owner": _business_owner}


def generate(seed=0, count=1):
    """Return a new dataset; the same seed and count always produce the same one."""
    if (
        type(seed) is not int
        or not 0 <= seed < 2**32
        or type(count) is not int
        or not 1 <= count <= MAX_COUNT
    ):
        raise PublicCodeError("synthetic_invalid_request")
    households = []
    for archetype in ARCHETYPES:
        for variant in range(count):
            name = f"{archetype}-{variant:03d}"
            # Variant 0 is the calibrated profile itself; only later variants are scaled.
            factor = random.Random(f"{seed}:{name}").uniform(0.6, 1.6) if variant else 1.0
            household = _BUILDERS[archetype](name, len(households) + 1, factor)
            households.append({"id": name, "archetype": archetype, "variant": variant, **household})
    return {
        "schema": SCHEMA,
        "seed": seed,
        "tax_year": TAX_YEAR,
        "basis": [dict(item) for item in BASIS],
        "households": households,
    }


def corrected_entries(household):
    """Entries as the store must hold them once the household's correction is applied."""
    correction = household["correction"]
    return [
        {**entry, "fields": {**entry["fields"], **correction["patch"]}}
        if entry["key"] == correction["entry"]
        else entry
        for entry in household["entries"]
    ]
