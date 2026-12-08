import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "samples"
ROOT.mkdir(exist_ok=True)

# Define the enterprise architecture domains
systems = [
    "SYS-ERP",
    "SYS-CRM",
    "SYS-HR",
    "SYS-FINANCE",
    "SYS-SECURE",
    "SYS-PORTAL",
    "SYS-LEARNING",
    "SYS-ANALYTICS",
    "SYS-OPS",
    "SYS-INTEGRATION",
    "SYS-CATALOG",
    "SYS-IDENTITY",
    "SYS-MARKETING",
    "SYS-SALES",
    "SYS-SUPPORT",
    "SYS-REPORTING",
    "SYS-DEVICE",
    "SYS-INVENTORY",
    "SYS-PAYMENTS",
    "SYS-RISK",
    "SYS-PLATFORM",
]

backends = [
    "BE-ORDERS",
    "BE-INVOICING",
    "BE-CUSTOMERS",
    "BE-PAYMENTS",
    "BE-CONTACTS",
    "BE-HR",
    "BE-EMPLOYEES",
    "BE-RECRUITING",
    "BE-TAX",
    "BE-REPORTS",
    "BE-LOGGING",
    "BE-MONITORING",
    "BE-AUTH",
    "BE-SESSION",
    "BE-SEARCH",
    "BE-CATALOG",
    "BE-PRICING",
    "BE-STOCK",
    "BE-SHIPPING",
    "BE-PRODUCT",
    "BE-RETURNS",
    "BE-FEEDBACK",
    "BE-BILLING",
    "BE-ACCOUNTING",
    "BE-LOYALTY",
    "BE-ANALYTICS",
    "BE-EXPORT",
    "BE-IMPORT",
    "BE-EMAIL",
    "BE-API-GATEWAY",
    "BE-SECURITY",
    "BE-DEVICE",
    "BE-INVENTORY",
    "BE-RISK",
    "BE-MARKETING",
]

frontends = [
    "FE-PORTAL",
    "FE-DASHBOARD",
    "FE-MOBILE",
    "FE-ADMIN",
    "FE-CUSTOMER",
    "FE-EMPLOYEE",
    "FE-SALES",
    "FE-MARKETING",
    "FE-SUPPORT",
    "FE-REPORTING",
]

databases = [
    "DB-ORDERS",
    "DB-CUSTOMERS",
    "DB-INVENTORY",
    "DB-INVOICING",
    "DB-HR",
    "DB-EMPLOYEES",
    "DB-PAYROLL",
    "DB-TAX",
    "DB-ANALYTICS",
    "DB-LOGS",
    "DB-SECURITY",
    "DB-SESSION",
    "DB-PRODUCTS",
    "DB-PRICING",
    "DB-SHIPPING",
    "DB-PRODUCT-REFERENCE",
    "DB-REPORTS",
    "DB-MARKETING",
    "DB-SALES",
    "DB-RETAIL",
    "DB-PAYMENTS",
    "DB-BILLING",
    "DB-EXPORT",
]

externals = [
    "EXT-PAYMENT-PROVIDER",
    "EXT-SHIPPER",
    "EXT-EMAIL-SERVICE",
    "EXT-CRM-API",
    "EXT-LOAN-PROVIDER",
    "EXT-IDENTITY-PROVIDER",
    "EXT-FOREX",
    "EXT-TAX-API",
    "EXT-ANALYTICS-PLATFORM",
    "EXT-MOBILE-PUSH",
]

common_descriptions = {
    "system": "Core business capability.",
    "backend": "Backend service that supports a system or application.",
    "frontend": "User interface or experience layer.",
    "database": "Data store used by backend or system.",
    "external": "External partner or SaaS integration.",
}

# Simple mapping for the samples
relationships = [
    ("FE-PORTAL", "depends_on", "BE-API-GATEWAY"),
    ("FE-DASHBOARD", "depends_on", "BE-REPORTS"),
    ("FE-MOBILE", "depends_on", "BE-ORDERS"),
    ("FE-ADMIN", "depends_on", "BE-HR"),
    ("FE-CUSTOMER", "depends_on", "BE-CUSTOMERS"),
    ("FE-EMPLOYEE", "depends_on", "BE-EMPLOYEES"),
    ("FE-SALES", "depends_on", "BE-ORDERS"),
    ("FE-MARKETING", "depends_on", "BE-EMAIL"),
    ("FE-SUPPORT", "depends_on", "BE-FEEDBACK"),
    ("FE-REPORTING", "depends_on", "BE-ANALYTICS"),
]

backend_to_db = [
    ("BE-ORDERS", "DB-ORDERS"),
    ("BE-INVOICING", "DB-INVOICING"),
    ("BE-CUSTOMERS", "DB-CUSTOMERS"),
    ("BE-PAYMENTS", "DB-PAYMENTS"),
    ("BE-HR", "DB-HR"),
    ("BE-EMPLOYEES", "DB-EMPLOYEES"),
    ("BE-RECRUITING", "DB-HR"),
    ("BE-REPORTS", "DB-REPORTS"),
    ("BE-LOGGING", "DB-LOGS"),
    ("BE-MONITORING", "DB-LOGS"),
    ("BE-AUTH", "DB-SECURITY"),
    ("BE-SESSION", "DB-SESSION"),
    ("BE-SEARCH", "DB-PRODUCTS"),
    ("BE-CATALOG", "DB-PRODUCTS"),
    ("BE-PRICING", "DB-PRICING"),
    ("BE-STOCK", "DB-INVENTORY"),
    ("BE-SHIPPING", "DB-SHIPPING"),
    ("BE-PRODUCT", "DB-PRODUCTS"),
    ("BE-RETURNS", "DB-ORDERS"),
    ("BE-FEEDBACK", "DB-REPORTS"),
    ("BE-BILLING", "DB-BILLING"),
    ("BE-ACCOUNTING", "DB-PAYROLL"),
    ("BE-LOYALTY", "DB-CUSTOMERS"),
    ("BE-ANALYTICS", "DB-ANALYTICS"),
    ("BE-EXPORT", "DB-EXPORT"),
    ("BE-IMPORT", "DB-INVENTORY"),
    ("BE-EMAIL", "DB-LOGS"),
    ("BE-API-GATEWAY", "DB-SESSION"),
    ("BE-SECURITY", "DB-SECURITY"),
    ("BE-DEVICE", "DB-SESSION"),
    ("BE-INVENTORY", "DB-INVENTORY"),
    ("BE-RISK", "DB-ANALYTICS"),
]

external_links = [
    ("BE-PAYMENTS", "uses", "EXT-PAYMENT-PROVIDER"),
    ("BE-SHIPPING", "uses", "EXT-SHIPPER"),
    ("BE-EMAIL", "uses", "EXT-EMAIL-SERVICE"),
    ("BE-CUSTOMERS", "uses", "EXT-CRM-API"),
    ("BE-TAX", "uses", "EXT-TAX-API"),
    ("BE-ANALYTICS", "uses", "EXT-ANALYTICS-PLATFORM"),
    ("BE-AUTH", "uses", "EXT-IDENTITY-PROVIDER"),
    ("BE-MARKETING", "uses", "EXT-MOBILE-PUSH"),
]

system_map = {
    "SYS-ERP": ["BE-INVOICING", "BE-BILLING", "BE-ACCOUNTING", "BE-PAYMENTS"],
    "SYS-CRM": ["BE-CUSTOMERS", "BE-LOYALTY", "BE-EMAIL"],
    "SYS-HR": ["BE-HR", "BE-EMPLOYEES", "BE-RECRUITING"],
    "SYS-FINANCE": ["BE-ACCOUNTING", "BE-TAX", "BE-BILLING"],
    "SYS-SECURE": ["BE-AUTH", "BE-SESSION", "BE-SECURITY"],
    "SYS-PORTAL": ["FE-PORTAL", "FE-CUSTOMER", "BE-API-GATEWAY"],
    "SYS-LEARNING": ["BE-REPORTS", "FE-EMPLOYEE"],
    "SYS-ANALYTICS": ["BE-ANALYTICS", "BE-REPORTS", "DB-ANALYTICS"],
    "SYS-OPS": ["BE-MONITORING", "BE-LOGGING", "FE-ADMIN"],
    "SYS-INTEGRATION": ["BE-EXPORT", "BE-IMPORT", "BE-API-GATEWAY"],
    "SYS-CATALOG": ["BE-CATALOG", "BE-PRODUCT", "BE-SEARCH"],
    "SYS-IDENTITY": ["BE-AUTH", "EXT-IDENTITY-PROVIDER"],
    "SYS-MARKETING": ["FE-MARKETING", "BE-EMAIL", "BE-LOYALTY"],
    "SYS-SALES": ["FE-SALES", "BE-ORDERS", "BE-PAYMENTS"],
    "SYS-SUPPORT": ["FE-SUPPORT", "BE-FEEDBACK", "BE-EMAIL"],
    "SYS-REPORTING": ["FE-REPORTING", "BE-REPORTS", "DB-REPORTS"],
    "SYS-DEVICE": ["BE-DEVICE", "BE-API-GATEWAY"],
    "SYS-INVENTORY": ["BE-INVENTORY", "BE-STOCK", "DB-INVENTORY"],
    "SYS-PAYMENTS": ["BE-PAYMENTS", "EXT-PAYMENT-PROVIDER", "DB-PAYMENTS"],
    "SYS-RISK": ["BE-RISK", "BE-ANALYTICS", "DB-SECURITY"],
    "SYS-PLATFORM": ["BE-API-GATEWAY", "BE-SECURITY", "DB-SESSION"],
}

# Write basic artifact files

def write_artifact(name: str, kind: str, links: list[str], description: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\n"
        f"amark-id: {name}\n"
        f"amark-kind: {kind}\n"
        f"amark-text: {description}\n"
        "amark-links:\n"
        + "".join(f"  - {link}\n" for link in links)
        + "---\n\n"
        f"# {name}\n\n{description}\n",
        encoding="utf-8",
    )


# Ids created directly in main() outside the definition lists above.
extra_artifacts = ["CMP-ENTERPRISE-API", "FE-PORTAL-ANALYTICS"]

# Link targets used by the extra artifacts (see main()); listed so the
# consistency check below sees them.
extra_links = [
    "EXT-IDENTITY-PROVIDER",
    "DB-SESSION",
    "BE-ANALYTICS",
    "EXT-ANALYTICS-PLATFORM",
]


def defined_ids() -> set:
    return set(
        systems + backends + frontends + databases + externals + extra_artifacts
    )


def referenced_ids() -> set:
    referenced: set = set()
    for targets in system_map.values():
        referenced.update(targets)
    for source, target in backend_to_db:
        referenced.update((source, target))
    for source, _relation, target in external_links:
        referenced.update((source, target))
    for source, _relation, target in relationships:
        referenced.update((source, target))
    referenced.update(extra_links)
    referenced.add("BE-API-GATEWAY")  # backend fallback link target
    return referenced


def assert_all_referenced_defined() -> None:
    missing = referenced_ids() - defined_ids()
    if missing:
        raise SystemExit(
            "generate_samples: these ids are referenced but never defined: "
            + ", ".join(sorted(missing))
        )


def main() -> None:
    assert_all_referenced_defined()

    # Systems
    for name in systems:
        write_artifact(
            name,
            "system",
            [f"contains:{comp}" for comp in system_map.get(name, [])],
            common_descriptions["system"],
            ROOT / "systems" / f"{name.lower()}.md",
        )

    # Backends
    for name in backends:
        links = []
        for relation in backend_to_db:
            if relation[0] == name:
                links.append(f"persists_to:{relation[1]}")
        for relation in external_links:
            if relation[0] == name:
                links.append(f"integrates_with:{relation[2]}")
        if not links:
            links.append("depends_on:BE-API-GATEWAY")
        write_artifact(
            name,
            "backend",
            links,
            common_descriptions["backend"],
            ROOT / "backends" / f"{name.lower()}.md",
        )

    # Frontends
    for name in frontends:
        write_artifact(
            name,
            "frontend",
            [f"depends_on:{relation[2]}" for relation in relationships if relation[0] == name],
            common_descriptions["frontend"],
            ROOT / "frontends" / f"{name.lower()}.md",
        )

    # Databases
    for name in databases:
        write_artifact(
            name,
            "database",
            [],
            common_descriptions["database"],
            ROOT / "databases" / f"{name.lower()}.md",
        )

    # External systems
    for name in externals:
        write_artifact(
            name,
            "external",
            [],
            common_descriptions["external"],
            ROOT / "externals" / f"{name.lower()}.md",
        )

    # Add a few extra relationship artifacts for realism
    write_artifact(
        "CMP-ENTERPRISE-API",
        "backend",
        ["depends_on:EXT-IDENTITY-PROVIDER", "depends_on:DB-SESSION"],
        "Enterprise API gateway and orchestration backend.",
        ROOT / "backends" / "cmp-enterprise-api.md",
    )
    write_artifact(
        "FE-PORTAL-ANALYTICS",
        "frontend",
        ["depends_on:BE-ANALYTICS", "depends_on:EXT-ANALYTICS-PLATFORM"],
        "Analytics frontend with dashboarding and alerts.",
        ROOT / "frontends" / "fe-portal-analytics.md",
    )

    write_c4_document()


def write_c4_document() -> None:
    """The sample C4 document, generated by `amark c4` from the samples above."""
    sys.path.insert(0, str(ROOT.parent / "src"))
    from amark import scan_repository
    from amark.cli import build_c4

    target = ROOT / "docs" / "architecture" / "architecture-c4.md"
    target.unlink(missing_ok=True)  # an old hand-made copy must not be scanned
    document = build_c4(scan_repository(ROOT, diagnostics=[]))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document.rstrip("\n") + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
