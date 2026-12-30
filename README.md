# Autonomous IT Operations & Incident Management System

Turns logs and alerts into one clear incident, finds the cause and the right
runbook, and repairs only after approval.

> **Project 3** — GenAI and agentic AI engineer handbook by Shivam Maithil.
> Free tools, runs entirely on your own computer. All data is synthetic.

---

## Table of contents

- [What this is](#what-this-is)
- [System picture](#system-picture)
- [Status](#status)
- [Requirements](#requirements)
- [Quick start (under 15 minutes)](#quick-start-under-15-minutes)
- [Project layout](#project-layout)
- [How to work on this project](#how-to-work-on-this-project)
- [Testing](#testing)
- [Configuration](#configuration)
- [Decision records](#decision-records)
- [Safety rules](#safety-rules)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## What this is

A company runs many small services that depend on each other. When one
database becomes slow, ten services complain and an engineer receives 200
alerts in five minutes. This system:

1. Receives logs, metrics, alerts and deployment events from a **simulated**
   company.
2. Gives every event the same shape and the same time zone (UTC).
3. Removes repeated alerts and joins related ones into **one incident**.
4. Searches runbooks, architecture notes and old incident reports.
5. Writes a summary with a timeline and event IDs as evidence.
6. Suggests several possible causes, with evidence for and against.
7. Proposes a repair, **waits for human approval**, runs it in the simulator
   and checks whether the service recovered.
8. Writes the first draft of the incident report.
9. Measures itself: grouping quality, correct cause, unsafe proposals.

**What it does not do:**

- It works only with simulated services. It never touches a real server.
- It never runs a free command written by the model. Only a short list of
  prepared actions exists.
- It does not claim that a deployment caused a problem just because it came
  first.

---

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

### Main parts

| Part                            | Its job                                                    | It must not                                            |
| ------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------ |
| **Simulator**                   | Runs 8 fake services, creates failures and accepts repairs | Touch real systems                                     |
| **Event service**               | Checks and saves events                                    | Trust the time or text without checks                  |
| **Correlation engine**          | Joins alerts into incidents                                | Use the model                                          |
| **Knowledge search**            | Finds runbooks and past incidents                          | Return a runbook for another version without a warning |
| **Agent workflow**              | Investigates and proposes                                  | Run an action                                          |
| **Risk rules**                  | Give each action a risk level                              | Accept actions outside the list                        |
| **Approval and action service** | Records the decision, acts once, checks health             | Act on an expired approval                             |

### One example from start to finish

1. At **14:02**, version 2.3 of `payments` is deployed. At **14:07**, checkout
   becomes slow. By **14:10**, 63 alerts have arrived from `payments`,
   `orders`, `gateway` and three others.
2. The correlation engine removes repeats and uses the dependency map. It
   creates **one incident**. The first unhealthy service is `payments`.
3. Four lookups run together. Logs show `ERR_POOL_57` 412 times, first at
   14:06. Metrics show 100 of 100 database connections in use. The change
   history shows the deployment. Past incidents show a similar case in May.
4. The system writes two ideas. **A:** version 2.3 doesn't return connections
   (for: started after the deployment, connections grow steadily). **B:**
   higher traffic (against: traffic is normal).
5. Search finds runbook **RB-12** for version 2.x: restart one instance to
   recover, then roll back.
6. The risk rules say: restart one instance, medium risk. The owner approves.
7. The simulator restarts it. After two minutes, the error rate is normal.
   The system reports: _"Recovered for now. The cause is still there. Next
   proposal: roll back to 2.2."_

---

## Status

| Stage | Course                       | What the product can do after it                                        | Status     |
| ----- | ---------------------------- | ----------------------------------------------------------------------- | ---------- |
| 0     | Git and basics               | Anyone can download and test the project                                | ✅ Done    |
| 1     | Python                       | Reads logs and groups many alerts into one incident                     | ✅ Done    |
| 2     | FastAPI                      | Receives alerts and shows incidents through an API with login           | ✅ Done    |
| 3     | PySpark                      | Analyses large log history and compares it with deployments             | ⬜ Planned |
| 4     | GenAI fundamentals           | Writes a clear incident summary from the facts                          | ⬜ Planned |
| 5     | RAG                          | Finds the right runbook for the right version, with sources             | ⬜ Planned |
| 6     | Agents and MCP               | Investigates, proposes a repair, waits for approval and checks recovery | ⬜ Planned |
| 7     | Fine-tuning and optimisation | Sorts alerts better or faster, and is ready to hand over                | ⬜ Planned |

> Update this table at the end of every stage. See [`CHANGELOG.md`](CHANGELOG.md)
> for what each stage added.

---

## Requirements

| Need   | This project uses                                          |
| ------ | ---------------------------------------------------------- |
| OS     | Ubuntu 24.04 (also works on macOS / Windows + WSL2)        |
| Python | 3.11 or newer (`python3 --version`)                        |
| Docker | For PostgreSQL + pgvector in Stage 5+ (`docker --version`) |
| RAM    | 16 GB recommended (8 GB works with a 3B model)             |
| GPU    | Not required. LLM runs on CPU                              |
| Disk   | ~10 GB free for models and generated data                  |

### Model guidance for this machine

This project is developed on a **16 GB RAM, no-GPU** laptop.

| Purpose                | Model                          | Notes                               |
| ---------------------- | ------------------------------ | ----------------------------------- |
| Development & tests    | **Fake model** (fixed answers) | Instant. No LLM calls.              |
| Real evaluation & demo | `qwen2.5:3b` (4-bit)           | ~5–15 tokens/sec on CPU             |
| Final demo (optional)  | `llama3.1:8b` (4-bit)          | Slow on CPU; pre-generate summaries |

> **Trick from the handbook:** most of the project does not need a model at
> all. Give the model facts already calculated by code, not raw logs. Keep the
> model name in `.env`, never inside the code, because you will change it.

---

## Quick start (under 15 minutes)

Tested from a **fresh clone** on Ubuntu 24.04 with Python 3.11/3.12.

```bash
# 1. Clone
git clone <your-repo-url> incident-platform
cd incident-platform

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Configure (safe defaults, no real secrets)
cp .env.example .env

# 5. Run the tests
pytest -q

# 6. Run the Stage 0 simulator (two fake services)
python -m simulator.services
```
