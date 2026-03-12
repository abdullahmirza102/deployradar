# DeployRadar

> **Every deployment. Every incident. Total control.**

![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql&logoColor=white)

DeployRadar is a self-hosted deployment tracking and incident correlation platform for modern engineering teams running frequent releases across many services.

## The Problem

When incidents hit production, most teams lose critical minutes opening multiple dashboards just to answer one question: _did a deployment cause this?_ During outages, context is fragmented across CI/CD tools, logs, chat threads, and manual runbooks.

High-frequency deployment environments amplify this pain. Multiple teams deploy overlapping changes every day, and the on-call engineer has to reconstruct event timelines under pressure. Correlation becomes guesswork, and rollback decisions become slow and risky.

The result is extended downtime, unclear accountability, noisy incidents, and missed learning loops. Teams need one place that unifies deployments, health signals, incident detection, and rollback actions.

## The Solution

DeployRadar ingests CI/CD webhook events, monitors health metrics, computes live health scores, correlates incidents to recent deployments, and exposes real-time operational context in a single dashboard. It is fully containerized and runs locally with Docker Compose.

- Centralized deployment + incident timeline
- Live service health scoring with degradation thresholds
- Automatic deployment-caused incident correlation
- One-click rollback trigger from deployment history
- DORA-oriented insights and service/team trends
- Built-in mock data and live simulation engine for demos

## Architecture

```mermaid
flowchart LR
    GH[GitHub Actions Webhooks] --> API
    GL[GitLab CI Webhooks] --> API
    SIM[Mock Simulator] --> API
    SIM --> PG[(PostgreSQL 15)]

    API[FastAPI API] <--> PG
    API <--> REDIS[(Redis 7)]

    WORKER[Celery Worker] <--> REDIS
    WORKER <--> PG
    BEAT[Celery Beat] --> WORKER

    REDIS --> WS[WebSocket Live Feed]
    API --> WS

    FE[React + Tailwind Dashboard] <-->|/api + /ws| NGINX[Reverse Proxy Nginx]
    NGINX --> API
    NGINX --> FE
```

## Features

- Command Center dashboard with live health and incident banners
- Service detail view with health history, deployment timeline, and incident panel
- Deployment history with filters, expanded commit/config details, rollback action
- Incident center with Open / Investigating / Resolved workflow
- DORA-inspired Insights dashboard
- Redis-backed dashboard cache (`/api/dashboard/overview`, 60s TTL)
- WebSocket live event stream: deployments, health shifts, incidents, rollbacks
- Celery periodic analysis tasks with retry + exponential backoff
- Mock data generation scenarios: `normal`, `chaotic`, `elite`, `degrading`

### Screenshots (Placeholders)

- `docs/screenshots/command-center.png`
- `docs/screenshots/service-detail.png`
- `docs/screenshots/deployments.png`
- `docs/screenshots/incidents.png`
- `docs/screenshots/insights.png`

## DORA Metrics in DeployRadar

DeployRadar tracks the four core DORA dimensions:

- **Deployment Frequency**: deployments per week, per service
- **Lead Time for Changes**: deployment duration proxy + trend surfaces
- **Change Failure Rate**: failed/rolled-back deployment ratio
- **Mean Time to Recovery (MTTR)**: average incident resolution time

Why it matters: these metrics expose delivery speed _and_ stability together. Teams can optimize without trading reliability for release throughput.

## Quick Start (3 minutes)

```bash
git clone <your-repo-url>
cd deployradar
cp .env.example .env
docker compose up --build -d
```

Then open:

- App via reverse proxy: `http://localhost`
- Frontend direct: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`

Seed realistic demo data:

```bash
make seed
```

## Mock Data Guide

Seed defaults (90 days):

```bash
python mock_data/generate_mock_data.py --days 90 --scenario normal
```

Scenarios:

- `normal`: mostly healthy org, occasional incidents
- `chaotic`: high failure and incident volume (great demo mode)
- `elite`: excellent reliability posture and fast recovery
- `degrading`: healthy baseline trending worse in last 2 weeks

Examples:

```bash
python mock_data/generate_mock_data.py --scenario chaotic --seed 42
python mock_data/generate_mock_data.py --services auth-service,payment-gateway --scenario elite
```

Live simulation service continuously emits health/deploy events:

```bash
make simulate
```

## Webhook Integration Guide

### GitHub Actions

Point your webhook to:

```text
POST http://<host>/api/webhooks/github
```

Expected payload shape includes:

- `repository.name`
- `repository.html_url`
- `deployment.environment`
- `deployment.ref`
- `deployment.sha`
- `sender.login`

### GitLab CI

Point webhook to:

```text
POST http://<host>/api/webhooks/gitlab
```

Expected payload shape includes:

- `project.name`
- `project.web_url`
- `object_attributes.ref`
- `object_attributes.sha`
- `user.username`

Local webhook smoke test:

```bash
make webhook-test
# or
python mock_data/webhook_simulator.py --provider gitlab --service search-service --api http://localhost/api
```

## API

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

Key API groups:

- `/api/services`
- `/api/deployments`
- `/api/incidents`
- `/api/dashboard/overview`
- `/api/webhooks/github`, `/api/webhooks/gitlab`
- `WS /api/ws/live-feed`

## Makefile Commands

- `make up` / `make down`
- `make seed` / `make seed-chaotic` / `make seed-elite`
- `make simulate`
- `make reset`
- `make logs`
- `make shell-api` / `make shell-db`
- `make test`
- `make webhook-test`

## Contributing

1. Fork and create a feature branch.
2. Keep changes scoped and include tests for behavior changes.
3. Run formatting and tests before opening PRs.
4. Document operational impacts in PR descriptions.

Suggested local checks:

```bash
python -m pytest -q
python -m black backend mock_data tests
python -m isort backend mock_data tests
```

## Why I Built This

I built DeployRadar to model a real on-call pain point: deployment velocity increased, but incident triage workflows stayed fragmented. I wanted a single platform where release events, health regressions, and incident decisions are connected in real time so teams can restore service faster and learn from failures with clear evidence.
