"""Two fake services that write JSON log lines. Stage 0 only."""
import json
import random
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def payments_log(rng: random.Random) -> dict:
    """Payments service emits a timeout error with a random order id."""
    return {
        "service": "payments",
        "level": "ERROR",
        "message": f"Timeout after {rng.randint(1000, 5000)} ms for order {rng.randint(1, 9999)}",
        "time": _now(),
    }


def orders_log(rng: random.Random) -> dict:
    """Orders service complains that payments failed."""
    return {
        "service": "orders",
        "level": "ERROR",
        "message": f"Payments call failed, request {rng.randrange(16**10):010x}",
        "time": _now(),
    }


def generate_logs(n: int = 10, seed: int = 42) -> list[dict]:
    """Generate n log lines from the two services, deterministic by seed."""
    rng = random.Random(seed)
    logs = []
    for _ in range(n):
        service = rng.choice([payments_log, orders_log])
        logs.append(service(rng))
    return logs


if __name__ == "__main__":
    for line in generate_logs(6):
        print(json.dumps(line))