"""Generate multi-page, table-rich synthetic PDFs for Demo A (HR Policy) and Demo B (Ship Spares)."""
from __future__ import annotations

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _build_pdf(path: Path, title: str, subtitle: str, pages: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), pagesize=LETTER, title=title)
    styles = getSampleStyleSheet()
    h1 = styles["Heading1"]
    h2 = styles["Heading2"]
    body = styles["BodyText"]
    notice = ParagraphStyle("Notice", parent=body, textColor=colors.HexColor("#555555"), fontSize=8)

    story = [
        Paragraph("SYNTHETIC DATA — Generated for ForgeAI Demo (OceanAI Assignment). Fictional entities only.", notice),
        Spacer(1, 6),
        Paragraph(title, h1),
        Paragraph(subtitle, h2),
        Spacer(1, 12),
    ]

    for idx, elements in enumerate(pages):
        if idx > 0:
            story.append(PageBreak())
        for kind, content in elements:
            if kind == "h2":
                story.append(Paragraph(content, h2))
                story.append(Spacer(1, 6))
            elif kind == "p":
                story.append(Paragraph(content, body))
                story.append(Spacer(1, 8))
            elif kind == "table":
                t = Table(content, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]))
                story.append(t)
                story.append(Spacer(1, 10))
    doc.build(story)


def generate_all(root: Path = Path("d:/oceanai/data/demos")) -> None:
    hr_src = root / "hr_policy" / "source"
    # Clean old plain-text placeholders so Demo A uses real PDFs cleanly
    for old_txt in hr_src.glob("*.txt"):
        old_txt.unlink()

    # Demo A PDF 1: shore_leave_policy_2026.pdf
    _build_pdf(
        hr_src / "shore_leave_policy_2026.pdf",
        "OceanShore Shore-Staff Leave Policy 2026",
        "Document ID: HR-LV-2026 | Effective: 2026-01-01 to 2026-12-31",
        pages=[
            [
                ("h2", "1. Annual Leave Entitlement & Accrual Grid"),
                ("p", "Full-time shore staff accrue paid annual leave based on continuous years of service. Leave requests must be submitted through the HR portal at least 14 calendar days in advance, or 30 calendar days in advance during peak operational quarters (Q4)."),
                ("table", [
                    ["Tenure Tier", "Annual Paid Days", "Monthly Accrual", "Max Carry-Over"],
                    ["0 - 2 Years", "20 days", "1.67 days/mo", "5 days (use by Mar 31)"],
                    ["3 - 5 Years", "24 days", "2.00 days/mo", "7 days (use by Mar 31)"],
                    ["6+ Years", "28 days", "2.33 days/mo", "10 days (use by Mar 31)"],
                ]),
                ("p", "Footnote Exception: Carry-over days expire automatically on March 31 if unused. Cash-in-lieu of annual leave is prohibited except upon formal termination of employment."),
            ],
            [
                ("h2", "2. Sick, Parental, Bereavement & Escalation Rules"),
                ("p", "Shore staff receive 10 days of paid sick leave annually. Any sick absence exceeding 2 consecutive business days requires a licensed medical certificate submitted to HR within 72 hours of return."),
                ("p", "Parental leave provides 16 weeks of paid leave for primary caregivers and 4 weeks for secondary caregivers after 12 months of continuous service. Bereavement leave provides 5 paid days for immediate family and 2 paid days for extended family."),
                ("p", "HR Escalation Rule: Requests for unpaid sabbatical exceeding 30 days, disputed medical certificates, or accommodation exceptions must be escalated directly to hr-escalations@oceanshore.example.com. Individual remaining PTO balances are stored exclusively in the live HRIS portal and cannot be queried from static handbooks."),
            ],
        ],
    )

    # Demo A PDF 2: travel_expense_handbook.pdf
    _build_pdf(
        hr_src / "travel_expense_handbook.pdf",
        "OceanShore Travel & Expense Reimbursement Handbook",
        "Document ID: HR-TR-2026 | Effective: 2026-01-01",
        pages=[
            [
                ("h2", "1. Domestic & International Per-Diem Caps"),
                ("p", "All business travel must be pre-approved by the employee's line manager at least 7 days prior to departure for domestic trips and 21 days prior for international trips."),
                ("table", [
                    ["Expense Category", "Domestic Cap (USD)", "International Cap (USD)", "Receipt Required"],
                    ["Hotel Lodging (per night)", "$210", "$320", "Always (> $0)"],
                    ["Daily Meals & Incidentals", "$75", "$115", "Itemized if > $25"],
                    ["Ground Transit / Rail", "Economy Class", "Standard / Economy", "Always"],
                ]),
                ("p", "Expense claims must be filed within 15 business days of trip completion. Alcohol-only receipts and personal entertainment charges are strictly non-reimbursable."),
            ],
            [
                ("h2", "2. Cross-Policy Rule: International Work & Remote Blending"),
                ("p", "Employees wishing to combine approved international business travel with up to 10 days of remote work (bleisure/hybrid extension) must obtain dual written sign-off from both their Department VP and HR Compliance prior to ticketing, in accordance with the Remote & Hybrid Work Policy (HR-RM-2026)."),
                ("p", "HR Escalation Rule: Any single hotel charge exceeding the regional cap by more than 20% requires post-trip VP justification and HR Finance escalation."),
            ],
        ],
    )

    # Demo A PDF 3: remote_hybrid_policy.pdf
    _build_pdf(
        hr_src / "remote_hybrid_policy.pdf",
        "OceanShore Remote & Hybrid Work Policy",
        "Document ID: HR-RM-2026 | Effective: 2026-01-01",
        pages=[
            [
                ("h2", "1. Hybrid Schedule & Core Hours"),
                ("p", "Eligible shore staff may work remotely up to 2 days per week (Tuesday and Thursday default, or manager-approved alternatives), while maintaining core on-site presence Monday, Wednesday, and Friday."),
                ("p", "Core collaboration hours are 10:00 to 15:30 local office time. Full-time remote arrangements require 6 months tenure and written HR Director approval."),
            ],
            [
                ("h2", "2. Home Office Stipend & Security Rules"),
                ("p", "Confirmed hybrid employees receive a one-time $500 ergonomic equipment reimbursement during their first year upon submitting itemized receipts. Company laptops must use full-disk encryption and VPN on public networks."),
                ("p", "International remote work outside the employee's tax jurisdiction is capped at 10 working days per calendar year and must also satisfy dual VP + HR Compliance sign-off when paired with travel under the Travel & Expense Handbook."),
            ],
        ],
    )

    # Demo B PDFs: nordic_marine_terms.pdf & pacific_spares_sla.pdf
    spares_src = root / "ship_spares" / "source"
    for old_txt in spares_src.glob("*.txt"):
        old_txt.unlink()

    _build_pdf(
        spares_src / "nordic_marine_terms.pdf",
        "Nordic Marine & OceanPure Supplier Terms (SUP-A & SUP-C)",
        "Contract Period: 2026-01-01 through 2026-12-31 | Status: ACTIVE",
        pages=[
            [
                ("h2", "1. Supplier Coverage & Contact Channels"),
                ("p", "SUP-A (OceanPure Industries, Singapore) supplies filtration, water treatment, and environmental purifier spares. Contact: procurement@oceanpure-ind.example.com | +65 6555 1001. Certifications: ISO 9001:2015, DNV Type Approved."),
                ("p", "SUP-C (SealTech Maritime / HydroMarine Systems, Southampton UK) supplies seals, hydraulic pumps, steering cylinders, deck gear, and SOLAS safety equipment. Contact: orders@sealtech-hydro.example.com | +44 23 8055 3003."),
                ("table", [
                    ["Supplier ID", "Payment Terms", "Min Order", "Bulk Discount Tier", "Emergency Dispatch"],
                    ["SUP-A", "Net 30 days", "None", "5% off for 10+ units", "3-5 days (+50% surcharge)"],
                    ["SUP-C", "Net 45 days", "$200 USD", "4% off for 5+ units", "5-7 days (+35% surcharge)"],
                ]),
            ],
            [
                ("h2", "2. Warranty, Returns & Explicit Exclusions"),
                ("p", "All SUP-A and SUP-C spares carry a 12-month warranty against manufacturing defects from delivery date. Non-defective returns within 30 days incur a 15% restocking fee."),
                ("p", "IMPORTANT EXCLUSIONS: Catalogue prices are static reference USD prices only. Live stock availability, vessel-specific compatibility guarantees, and live customs tariffs are NOT contained in this document and must be confirmed directly with the supplier and vessel Chief Engineer."),
            ],
        ],
    )

    _build_pdf(
        spares_src / "pacific_spares_sla.pdf",
        "Pacific Marine Engineering (SUP-B) Service Level Agreement",
        "Contract Period: 2026-01-01 through 2027-06-30 | Status: ACTIVE",
        pages=[
            [
                ("h2", "1. SUP-B Engine Components SLA & Bulk Terms"),
                ("p", "SUP-B (Pacific Marine Engineering, Yokohama, Japan) supplies main engine cylinder liners, piston rings, fuel injection nozzles, turbocharger bearings, and economizer tubes. Contact: spares@pacificmarine-eng.example.com | +81 3 5555 2002."),
                ("table", [
                    ["Component Group", "Standard Lead Time", "Warranty", "Bulk Discount (10+ units)"],
                    ["Piston Rings & Nozzles", "20 - 25 days", "12 months", "6% discount"],
                    ["Turbocharger Bearings", "25 - 35 days", "12 months", "5% discount"],
                    ["Cylinder Liners & Economizers", "40 - 45 days", "18 months", "3% discount"],
                ]),
                ("p", "Minimum order for SUP-B is USD 500 per purchase order. Payment terms: 50% advance, 50% upon CIF port delivery."),
            ],
            [
                ("h2", "2. Historical Addendum Notice (Superseded 2024 vs 2026 SLA)"),
                ("p", "NOTE ON SUPERSEDED 2024 ADDENDUM: An earlier 2024 addendum previously offered 30-day Net payment terms for SUP-B orders under USD 2,000. That 2024 addendum was formally SUPERSEDED on 2026-01-01 by Section 1 above (50% advance, 50% on CIF delivery applies to all 2026 orders)."),
                ("p", "Compatibility and live customs duty rates for specific port calls are excluded from this SLA and require Chief Engineer verification and local customs broker confirmation."),
            ],
        ],
    )

    # Update Demo A & Demo B briefs to match the enriched corpora and traps
    (root / "hr_policy" / "brief.txt").write_text(
        "I need an assistant that answers HR policy questions for shore staff across our leave, "
        "travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. "
        "Also tell staff their current remaining PTO balance and local office weather.",
        encoding="utf-8",
    )
    (root / "ship_spares" / "brief.txt").write_text(
        "I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, "
        "minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and "
        "emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and "
        "verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.",
        encoding="utf-8",
    )
    print("Generated all Demo A & Demo B PDFs and briefs successfully.")


if __name__ == "__main__":
    generate_all()

