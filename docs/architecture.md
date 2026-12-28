# Architecture

## System picture

┌────────────────────┐ ┌────────────┐ ┌──────────────────┐ ┌─────────────────┐
│ Simulated services │──▶│ FastAPI │──▶│ Correlation job │──▶│ Agent workflow │
│ logs, metrics, │ │ receives │ │ one incident │ │ LangGraph │
│ alerts │ │ events │ │ │ │ │
└────────────────────┘ └────────────┘ └──────────────────┘ └────────┬────────┘
│
┌─────────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────────┐ │
│ Agent workflow │──▶│ MCP tools │──▶│ Risk rules │──▶│ Approval page│──▶ Simulator
│ │ │ logs, │ │ Python code│ │ human decides│ repair + check
│ │ │ metrics, │ │ │ │ │
│ │ │ changes, │ └────────────┘ └──────────────┘
│ │ │ runbooks │
└─────────────────┘ └────────────┘

┌──────────────────┐ ┌────────────┐ ┌──────────────────┐ ┌─────────────────┐
│ Large log history│──▶│ PySpark │──▶│ Normal levels & │──▶│ Agent and │
│ │ │ daily job │ │ trends │ │ dashboard │
└──────────────────┘ └────────────┘ └──────────────────┘ └─────────────────┘


## Main parts

| Part | Its job | It must not |
|------|---------|-------------|
| **Simulator** | Runs 8 fake services, creates failures and accepts repairs | Touch real systems |
| **Event service** | Checks and saves events | Trust the time or text without checks |
| **Correlation engine** | Joins alerts into incidents | Use the model |
| **Knowledge search** | Finds runbooks and past incidents | Return a runbook for another version without a warning |
| **Agent workflow** | Investigates and proposes | Run an action |
| **Risk rules** | Give each action a risk level | Accept actions outside the list |
| **Approval and action service** | Records the decision, acts once, checks health | Act on an expired approval |

## Stage 0 components (what exists today)

| Component | File | Purpose |
|-----------|------|---------|
| Fingerprint | `core/fingerprint.py` | Turn noisy alert messages into stable keys |
| Simulator (2 services) | `simulator/services.py` | Emit JSON logs from `payments` and `orders` |
| Tests | `tests/test_fingerprint.py` | Verify fingerprint behaviour |
| CI | `.github/workflows/ci.yml` | Run tests on every PR |

## Data flow (one incident, future stages)

1. Simulator breaks a service
2. Alerts flood in from 6 services
3. Event service validates and normalises to UTC
4. Correlation engine groups alerts → **one incident**
5. Knowledge search runs 4 lookups in parallel
6. Agent workflow forms hypotheses with evidence
7. Risk rules assign a risk level
8. Human approves on the approval page
9. Action service runs the repair **once**
10. Simulator checks health → recovered or not