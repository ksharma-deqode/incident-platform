"""Service dependency map for the 8 simulated services."""

# service -> list of services it depends on
DEPENDENCIES: dict[str, list[str]] = {
    "gateway": ["orders", "users", "search"],
    "orders": ["payments", "stock", "users", "email"],
    "checkout": ["orders", "payments"], 
    "payments": ["database"],
    "stock": ["database"],
    "users": ["database"],
    "email": ["database"],
    "search": ["database"],
    "database": [],
}


def depends_on(service: str) -> list[str]:
    """Return the services that `service` depends on."""
    return DEPENDENCIES.get(service, [])


def is_dependency(service_a: str, service_b: str) -> bool:
    """True if either service depends on the other (directly)."""
    return (
        service_b in depends_on(service_a)
        or service_a in depends_on(service_b)
    )