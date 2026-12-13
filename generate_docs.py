import json
from pathlib import Path
from docx import Document
from fpdf import FPDF

BASE_DIR = Path("data")


def save_md(doc: dict, path: Path) -> None:
    lines = [f"# {doc['title']}\n"]
    for heading, content in doc["sections"]:
        lines.append(f"## {heading}\n")
        if isinstance(content, list):
            header = "| " + " | ".join(str(x) for x in content[0]) + " |"
            sep = "| " + " | ".join(["---"] * len(content[0])) + " |"
            rows = ["| " + " | ".join(str(x) for x in r) + " |" for r in content[1:]]
            lines.extend([header, sep, *rows, ""])
        else:
            lines.append(f"{content}\n")
    path.write_text("\n".join(lines), encoding="utf-8")


def save_docx(doc: dict, path: Path) -> None:
    d = Document()
    d.add_heading(doc["title"], level=1)
    for heading, content in doc["sections"]:
        d.add_heading(heading, level=2)
        if isinstance(content, list):
            table = d.add_table(rows=len(content), cols=len(content[0]))
            for r_idx, row in enumerate(content):
                for c_idx, val in enumerate(row):
                    table.cell(r_idx, c_idx).text = str(val)
        else:
            d.add_paragraph(content)
    d.save(path)


def save_pdf(doc: dict, path: Path) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, 10, doc["title"])
    pdf.ln(2)
    for heading, content in doc["sections"]:
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 8, f"## {heading}")
        pdf.set_font("Helvetica", "", 11)
        if isinstance(content, list):
            for row in content:
                pdf.set_x(pdf.l_margin)
                pdf.multi_cell(pdf.epw, 7, " | ".join(str(x) for x in row))
        else:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 7, content)
        pdf.ln(2)
    pdf.output(str(path))


ALL_ROLES = ["intern", "employee", "engineer", "hr", "finance", "legal", "executive"]
FULL_TIME = ["employee", "engineer", "hr", "finance", "legal", "executive"]

DOCS = [
    # ==================== HR (8 docs) ====================
    {
        "doc_id": "hr_onboarding_guide",
        "title": "New Hire and Intern Onboarding Guide",
        "department": "hr",
        "format": "md",
        "allowed_roles": ALL_ROLES,
        "sections": [
            ("First Week Checklist", "All new hires and interns must complete security training within 5 business days of their start date. Laptop setup and badge activation happen at the front desk on Day 1 at 9:00 AM."),
            ("Office Wi-Fi and Tools", "Connect to the corporate network 'CorpNet-5G' using your SSO credentials. Guest Wi-Fi 'CorpGuest' is available for visitors and resets every 24 hours."),
            ("Buddy Program", "Every intern and new employee is paired with an onboarding buddy for their first 30 days."),
        ],
    },
    {
        "doc_id": "hr_travel_policy",
        "title": "Travel and Expense Policy",
        "department": "hr",
        "format": "md",
        "allowed_roles": FULL_TIME,
        "sections": [
            ("Meals > Domestic", "Employees can claim up to $75 per day for domestic meals while travelling for business. Itemized receipts are required for any single meal exceeding $25."),
            ("Meals > Per Diem Table", [
                ["Region", "Breakfast", "Lunch", "Dinner", "Daily Limit"],
                ["Domestic (US)", "$15", "$25", "$35", "$75"],
                ["International", "$20", "$35", "$55", "$110"],
            ]),
            ("Flights and Lodging", "Economy class is mandatory for flights under 6 hours. Premium economy is permitted for international flights over 6 hours with director approval. Hotel rates are capped at $250 per night in tier-1 cities."),
        ],
    },
    {
        "doc_id": "hr_pto_leave_policy",
        "title": "Paid Time Off and Leave Policy",
        "department": "hr",
        "format": "docx",
        "allowed_roles": FULL_TIME,
        "sections": [
            ("Annual PTO Allowance", "Full-time employees receive 20 days of paid time off (PTO) per calendar year, accrued monthly. Up to 5 unused PTO days can roll over into the next year."),
            ("Sick and Parental Leave", "Employees receive 10 paid sick days per year. Primary and secondary caregivers are eligible for 16 weeks of 100% paid parental leave after 6 months of tenure."),
        ],
    },
    {
        "doc_id": "hr_remote_work_policy",
        "title": "Hybrid and Remote Work Policy",
        "department": "hr",
        "format": "pdf",
        "allowed_roles": ALL_ROLES,
        "sections": [
            ("Core Collaboration Hours", "All team members, including interns, must be available online between 10:00 AM and 3:00 PM in their team's primary time zone. Hybrid employees work from the office Tuesday through Thursday."),
            ("Home Office Stipend", "Full-time employees receive a one-time $1,000 home office equipment stipend. Interns receive a $250 peripheral stipend."),
        ],
    },
    {
        "doc_id": "hr_benefits_health",
        "title": "Health Insurance and Wellness Benefits",
        "department": "hr",
        "format": "md",
        "allowed_roles": FULL_TIME,
        "sections": [
            ("Medical and Dental Coverage", "The company covers 90% of medical, dental, and vision premiums for full-time employees and 75% for dependents."),
            ("Wellness Reimbursement", "Employees can expense up to $100 per month for gym memberships, fitness classes, or mental health apps."),
        ],
    },
    {
        "doc_id": "hr_performance_rubric",
        "title": "Annual Performance Review Rubric",
        "department": "hr",
        "format": "docx",
        "allowed_roles": FULL_TIME,
        "sections": [
            ("Review Cycles", "Formal performance reviews occur twice a year in June and December. Ratings follow a 4-point scale: Below Expectations, Meets Expectations, Exceeds Expectations, and Outstanding."),
            ("Promotion Criteria", "Employees must achieve two consecutive 'Exceeds Expectations' ratings or one 'Outstanding' rating to be nominated for promotion."),
        ],
    },
    {
        "doc_id": "hr_salary_bands",
        "title": "2026 Compensation and Salary Bands",
        "department": "hr",
        "format": "pdf",
        "allowed_roles": ["hr", "executive"],
        "sections": [
            ("Engineering Salary Bands", [
                ["Level", "Base Min", "Base Mid", "Base Max", "Equity Target"],
                ["L3 Junior", "$115,000", "$130,000", "$145,000", "0.02%"],
                ["L4 Mid", "$145,000", "$165,000", "$185,000", "0.05%"],
                ["L5 Senior", "$180,000", "$205,000", "$230,000", "0.10%"],
                ["L6 Staff", "$220,000", "$250,000", "$280,000", "0.20%"],
            ]),
            ("Bonus Structure", "Annual target bonus is 10% for L3-L4 and 15% for L5-L6, tied 70% to company ARR goals and 30% to individual performance."),
        ],
    },
    {
        "doc_id": "hr_executive_severance",
        "title": "Executive Severance and Retention Policy",
        "department": "hr",
        "format": "docx",
        "allowed_roles": ["executive"],
        "sections": [
            ("Severance Terms", "VP-level and C-suite executives terminated without cause receive 9 months of base salary continuation and 12 months of COBRA coverage."),
            ("Change in Control", "In the event of an acquisition, unvested executive equity accelerates by 50% on a double-trigger basis."),
        ],
    },

    # ==================== FINANCE (8 docs) ====================
    {
        "doc_id": "fin_expense_faq",
        "title": "Expense Reimbursement FAQ",
        "department": "finance",
        "format": "md",
        "allowed_roles": ALL_ROLES,
        "sections": [
            ("Submission Deadlines", "All expense reports must be submitted in Expensify within 30 days of the transaction date. Approved reimbursements are paid out on the 15th and last business day of each month."),
            ("Non-Reimbursable Items", "Alcohol-only tabs, traffic fines, personal entertainment, and first-class flight upgrades are not reimbursable."),
        ],
    },
    {
        "doc_id": "fin_procurement_limits",
        "title": "Software and Vendor Procurement Policy",
        "department": "finance",
        "format": "docx",
        "allowed_roles": FULL_TIME,
        "sections": [
            ("Approval Thresholds", [
                ["Spend Tier", "Required Approver", "SLA"],
                ["Under $2,500", "Department Manager", "2 business days"],
                ["$2,500 - $25,000", "VP + Finance Controller", "5 business days"],
                ["Over $25,000", "CFO + Legal Review", "10 business days"],
            ]),
            ("Security Review", "Any SaaS tool handling customer PII requires an InfoSec vendor assessment before contract signature."),
        ],
    },
    {
        "doc_id": "fin_q1_revenue",
        "title": "Q1 Financial Results Report",
        "department": "finance",
        "format": "pdf",
        "allowed_roles": ["finance", "executive"],
        "sections": [
            ("Q1 Top-Line Performance", "Q1 total revenue was $41.5 million, representing 14% year-over-year growth. Net dollar retention (NDR) stood at 112%."),
            ("Operating Expenses", "Q1 operating expenses totaled $34.2 million, driven by 18 new engineering hires."),
        ],
    },
    {
        "doc_id": "fin_q2_revenue",
        "title": "Q2 Financial Results Report",
        "department": "finance",
        "format": "pdf",
        "allowed_roles": ["finance", "executive"],
        "sections": [
            ("Q2 Top-Line Performance", "Q2 total revenue reached $44.8 million, up 16% year-over-year. Enterprise customer count grew from 310 to 342."),
            ("Cash Position", "Cash and cash equivalents at the end of Q2 stood at $92.4 million with zero long-term debt."),
        ],
    },
    {
        "doc_id": "fin_q3_revenue",
        "title": "Q3 Financial Results and Revenue Report",
        "department": "finance",
        "format": "pdf",
        "allowed_roles": ["finance", "executive"],
        "sections": [
            ("Q3 Revenue Summary", "Total Q3 revenue reached $48.2 million, up 18% year-over-year. Recurring SaaS ARR accounted for $41.0 million of total revenue."),
            ("Gross Margin and EBITDA", "Q3 gross margin improved to 76.4% due to cloud infrastructure optimizations. Adjusted EBITDA was positive $6.1 million."),
        ],
    },
    {
        "doc_id": "fin_fy26_budget",
        "title": "FY2026 Annual Operating Budget",
        "department": "finance",
        "format": "docx",
        "allowed_roles": ["finance", "executive"],
        "sections": [
            ("Departmental Allocations", [
                ["Department", "FY26 Budget", "Headcount Cap"],
                ["Engineering", "$28.5M", "145"],
                ["Sales and Marketing", "$19.0M", "85"],
                ["G&A (HR, Finance, Legal)", "$9.5M", "42"],
            ]),
            ("Travel Freeze Rule", "Non-essential conference travel is capped at $1,500 per employee for FY2026."),
        ],
    },
    {
        "doc_id": "fin_vendor_pricing",
        "title": "Enterprise Cloud and AI Vendor Discounts",
        "department": "finance",
        "format": "md",
        "allowed_roles": ["finance", "executive"],
        "sections": [
            ("AWS Enterprise Discount", "Under our 3-year AWS EDP agreement, the company receives an 18% flat discount on EC2 and RDS compute in exchange for a $4.2M annual commit."),
            ("LLM API Commitments", "We hold a $300K annual committed spend tier with our primary model provider yielding a 22% token discount."),
        ],
    },
    {
        "doc_id": "fin_board_deck_summary",
        "title": "Q3 Board of Directors Financial Summary",
        "department": "finance",
        "format": "pdf",
        "allowed_roles": ["executive"],
        "sections": [
            ("IPO Readiness Timeline", "Management targets S-1 confidential filing readiness by Q4 2027 assuming ARR crosses $250M."),
            ("Strategic M&A Reserve", "The Board approved a $25 million cash reserve for tuck-in AI tooling acquisitions."),
        ],
    },

    # ==================== ENGINEERING (8 docs) ====================
    {
        "doc_id": "eng_git_workflow",
        "title": "Git Branching and Pull Request Workflow",
        "department": "engineering",
        "format": "md",
        "allowed_roles": ALL_ROLES,
        "sections": [
            ("Branch Naming", "Use feature/<ticket>-short-desc or fix/<ticket>-short-desc. Direct commits to main are blocked by branch protection."),
            ("Code Review Rules", "Every pull request requires at least 2 approving reviews from code owners and a green CI build before merging."),
        ],
    },
    {
        "doc_id": "eng_local_dev_setup",
        "title": "Local Development Environment Setup",
        "department": "engineering",
        "format": "md",
        "allowed_roles": ["intern", "engineer", "executive"],
        "sections": [
            ("Prerequisites", "Install Python 3.12+, Docker Desktop, and Node.js 20 LTS. Run 'make bootstrap' in the monorepo root to seed local Postgres and Redis."),
            ("Running Tests", "Execute 'pytest -q' for unit tests. Integration tests require Docker containers running via 'docker compose up -d'."),
        ],
    },
    {
        "doc_id": "eng_api_rate_limits",
        "title": "Public API Rate Limits and SLA Tiers",
        "department": "engineering",
        "format": "docx",
        "allowed_roles": ["intern", "engineer", "employee", "executive"],
        "sections": [
            ("Rate Limit Tiers", [
                ["Plan", "Requests per Minute", "Burst Limit", "Uptime SLA"],
                ["Free", "60 rpm", "100", "99.0%"],
                ["Pro", "600 rpm", "1,000", "99.9%"],
                ["Enterprise", "5,000 rpm", "10,000", "99.99%"],
            ]),
            ("Retry Headers", "When a client receives HTTP 429, it must respect the 'Retry-After' header before retrying."),
        ],
    },
    {
        "doc_id": "eng_incident_runbook",
        "title": "Production Incident Response Runbook",
        "department": "engineering",
        "format": "md",
        "allowed_roles": ["engineer", "executive"],
        "sections": [
            ("Severity Definitions", "SEV-1 means complete customer-facing outage or data loss; response SLA is 15 minutes. SEV-2 means degraded performance affecting >10% of users; response SLA is 30 minutes."),
            ("Escalation Path", "Page the primary on-call engineer via PagerDuty. If unacknowledged after 10 minutes, PagerDuty auto-escalates to the VP of Engineering."),
        ],
    },
    {
        "doc_id": "eng_postmortem_auth",
        "title": "Postmortem: October Auth Token Outage",
        "department": "engineering",
        "format": "pdf",
        "allowed_roles": ["engineer", "executive"],
        "sections": [
            ("Incident Summary", "On October 14, a misconfigured Redis eviction policy dropped active JWT refresh tokens for 42 minutes, impacting 18% of EU users."),
            ("Action Items", "Moved session tokens to a dedicated Redis cluster with 'noeviction' policy and added synthetic login probes every 60 seconds."),
        ],
    },
    {
        "doc_id": "eng_security_architecture",
        "title": "Secrets Management and Encryption Architecture",
        "department": "engineering",
        "format": "docx",
        "allowed_roles": ["engineer", "executive"],
        "sections": [
            ("Encryption Standards", "All customer data at rest is encrypted with AES-256-GCM using AWS KMS customer-managed keys. Data in transit enforces TLS 1.3."),
            ("Secret Rotation", "Production database credentials and API signing keys rotate automatically every 30 days via HashiCorp Vault."),
        ],
    },
    {
        "doc_id": "eng_cloud_costs",
        "title": "Q3 Cloud Infrastructure Cost Breakdown",
        "department": "engineering",
        "format": "pdf",
        "allowed_roles": ["engineer", "finance", "executive"],
        "sections": [
            ("Monthly Spend by Service", [
                ["Service", "Monthly Cost", "Share"],
                ["EKS Kubernetes Compute", "$142,000", "52%"],
                ["RDS PostgreSQL", "$68,000", "25%"],
                ["S3 and CloudFront", "$35,000", "13%"],
                ["Observability (Datadog)", "$27,000", "10%"],
            ]),
            ("Optimization Target", "Migrating batch ML jobs to Spot instances is projected to save $22,000 per month in Q4."),
        ],
    },
    {
        "doc_id": "eng_db_migration",
        "title": "Zero-Downtime Database Migration Guide",
        "department": "engineering",
        "format": "md",
        "allowed_roles": ["engineer", "executive"],
        "sections": [
            ("Expand and Contract Pattern", "Never drop or rename a column in a single deployment. First add the new column, dual-write in application code, backfill historical rows, and drop the old column in a subsequent release."),
            ("Lock Timeout Guard", "Every Alembic migration must set 'SET lock_timeout = 2000ms' to prevent blocking production queries."),
        ],
    },

    # ==================== LEGAL (8 docs) ====================
    {
        "doc_id": "legal_code_of_conduct",
        "title": "Company Code of Conduct and Ethics",
        "department": "legal",
        "format": "md",
        "allowed_roles": ALL_ROLES,
        "sections": [
            ("Conflict of Interest", "Employees and interns must disclose any outside consulting work or financial interest exceeding 5% in a vendor or competitor to Legal."),
            ("Anti-Harassment", "The company enforces a zero-tolerance policy for harassment or discrimination. Violations can be reported anonymously via EthicsPoint."),
        ],
    },
    {
        "doc_id": "legal_acceptable_use",
        "title": "IT Acceptable Use Policy",
        "department": "legal",
        "format": "pdf",
        "allowed_roles": ALL_ROLES,
        "sections": [
            ("Company Devices", "Company laptops may not be used for cryptocurrency mining, torrenting, or unauthorized penetration testing. Public generative AI tools must never receive raw customer PII."),
            ("USB Storage", "Unencrypted USB flash drives are blocked by endpoint protection software on all corporate machines."),
        ],
    },
    {
        "doc_id": "legal_nda_guide",
        "title": "Mutual NDA and Confidentiality Guidelines",
        "department": "legal",
        "format": "docx",
        "allowed_roles": FULL_TIME,
        "sections": [
            ("Standard NDA Term", "Our standard Mutual NDA carries a 3-year confidentiality obligation from the date of disclosure, with trade secrets protected indefinitely."),
            ("Signing Authority", "Only Directors, VPs, and Legal Counsel are authorized to countersign customer or vendor NDAs."),
        ],
    },
    {
        "doc_id": "legal_gdpr_retention",
        "title": "GDPR Data Retention and Deletion Policy",
        "department": "legal",
        "format": "md",
        "allowed_roles": ["legal", "engineer", "hr", "executive"],
        "sections": [
            ("Retention Schedule", [
                ["Data Category", "Retention Period", "Deletion Method"],
                ["Customer Account Data", "Active + 30 days post-churn", "Hard delete + KMS shred"],
                ["Application Audit Logs", "365 days", "Automated S3 lifecycle"],
                ["Candidate Resumes", "24 months", "ATS purge"],
            ]),
            ("DSAR SLA", "Data Subject Access Requests (DSAR) and right-to-erasure requests must be fulfilled within 30 calendar days."),
        ],
    },
    {
        "doc_id": "legal_soc2_checklist",
        "title": "SOC 2 Type II Compliance Controls",
        "department": "legal",
        "format": "pdf",
        "allowed_roles": ["legal", "engineer", "executive"],
        "sections": [
            ("Access Reviews", "Quarterly user access reviews for AWS, GitHub, and production databases must be completed and signed off by system owners."),
            ("Background Checks", "Criminal and employment background checks are mandatory prior to Day 1 for all full-time hires and contractors with production access."),
        ],
    },
    {
        "doc_id": "legal_dpa_template",
        "title": "Enterprise Customer DPA Summary",
        "department": "legal",
        "format": "docx",
        "allowed_roles": ["legal", "finance", "executive"],
        "sections": [
            ("Subprocessors", "We maintain an up-to-date subprocessor list (AWS, Snowflake, Stripe) and provide customers 30 days advance notice before adding new subprocessors."),
            ("Breach Notification", "In the event of a confirmed personal data breach, Legal will notify affected enterprise customers within 48 hours."),
        ],
    },
    {
        "doc_id": "legal_patent_strategy",
        "title": "2026 Patent Filing and IP Strategy",
        "department": "legal",
        "format": "pdf",
        "allowed_roles": ["legal", "executive"],
        "sections": [
            ("Core Filings", "Legal is filing 4 utility patents in 2026 covering hybrid permission-aware vector indexing and low-latency stream deduplication."),
            ("Inventor Bonus", "Engineers named on a granted utility patent receive a $5,000 bonus upon filing and $5,000 upon grant."),
        ],
    },
    {
        "doc_id": "legal_pending_litigation",
        "title": "Confidential Pending Litigation Summary",
        "department": "legal",
        "format": "docx",
        # INTENTIONALLY OMITTED 'allowed_roles' to test default-restrictive fallback -> ["executive"]!
        "sections": [
            ("Active Patent Dispute", "Acme Corp filed a preliminary patent infringement claim in Q2 regarding distributed workflow caching. Outside counsel estimates settlement exposure under $1.2 million."),
            ("Discovery Hold", "A legal preservation hold is active for all engineering emails referencing 'cache-v2' between January 2024 and March 2025."),
        ],
    },
]

WRITERS = {"md": save_md, "docx": save_docx, "pdf": save_pdf}


def main() -> None:
    manifest = {}
    for doc in DOCS:
        dept_dir = BASE_DIR / doc["department"]
        dept_dir.mkdir(parents=True, exist_ok=True)
        out_path = dept_dir / f"{doc['doc_id']}.{doc['format']}"
        WRITERS[doc["format"]](doc, out_path)

        entry = {
            "title": doc["title"],
            "department": doc["department"],
            "format": doc["format"],
            "file_path": str(out_path).replace("\\", "/"),
        }
        if "allowed_roles" in doc:
            entry["allowed_roles"] = doc["allowed_roles"]
        manifest[doc["doc_id"]] = entry

    (BASE_DIR / "access_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Generated {len(DOCS)} documents and data/access_manifest.json!")


if __name__ == "__main__":
    main()
