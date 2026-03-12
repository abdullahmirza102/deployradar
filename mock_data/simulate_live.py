#!/usr/bin/env python3
import random
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
for candidate in [Path("/app"), ROOT / "backend"]:
    if candidate.exists():
        sys.path.append(str(candidate))

from app.core.database import SessionLocal  # noqa: E402
from app.models.deployment import Deployment  # noqa: E402
from app.models.health_check import HealthCheck  # noqa: E402
from app.models.service import Service  # noqa: E402

API_BASE = "http://api:8000/api"


def create_health_burst(db, services):
    for service in random.sample(services, k=min(len(services), random.randint(2, 3))):
        response = random.uniform(90, 420)
        error_rate = random.uniform(0.05, 1.4)
        cpu = random.uniform(25, 75)
        memory = random.uniform(45, 82)
        if random.random() < 0.08:
            response = random.uniform(900, 2400)
            error_rate = random.uniform(2.2, 8.2)
            cpu = random.uniform(68, 97)
            memory = random.uniform(72, 98)

        old_score = service.health_score
        new_score = max(0, 100 - (error_rate * 5 + response / 100))

        db.add(
            HealthCheck(
                service_id=service.id,
                checked_at=datetime.utcnow(),
                response_time_ms=round(response, 2),
                status_code=200 if response < 2000 else 503,
                is_healthy=response < 2000 and error_rate < 5,
                cpu_percent=round(cpu, 2),
                memory_percent=round(memory, 2),
                error_rate_percent=round(error_rate, 3),
                endpoint_checked=f"https://{service.name}.svc.cluster.local/health",
            )
        )
        service.health_score = round(new_score, 2)
        if new_score < 40:
            service.health_status = "down"
        elif new_score < 70:
            service.health_status = "degraded"
        else:
            service.health_status = "healthy"
        service.last_health_check = datetime.utcnow()

        print(
            f"[HEALTH] {service.name} score: {old_score:.0f} -> {new_score:.0f} "
            f"(response_time spike: {response:.0f}ms)"
        )

    db.commit()


def fire_deploy_webhook(services):
    service = random.choice(services)
    payload = {
        "repository": {
            "name": service.name,
            "html_url": f"https://github.com/example/{service.name}",
        },
        "deployment": {
            "environment": "production",
            "ref": f"v{random.randint(1,4)}.{random.randint(0,9)}.{random.randint(0,20)}",
            "sha": f"{random.getrandbits(48):012x}",
            "description": random.choice(
                [
                    "feat: optimize worker queue backpressure",
                    "fix: patch connection pool race",
                    "chore: roll minor dependency updates",
                ]
            ),
        },
        "sender": {"login": random.choice(["sarah.chen", "john.doe", "nina.patel", "alex.ng"])},
    }

    response = requests.post(f"{API_BASE}/webhooks/github", json=payload, timeout=10)
    response.raise_for_status()
    deployment_id = response.json()["deployment_id"]
    print(
        f"[DEPLOY] {service.name} {payload['deployment']['ref']} -> RUNNING "
        f"(deployed by {payload['sender']['login']})"
    )

    time.sleep(5)
    final_status = "success" if random.random() < 0.84 else "failed"
    requests.patch(
        f"{API_BASE}/deployments/{deployment_id}/status",
        json={"status": final_status},
        timeout=10,
    ).raise_for_status()
    print(f"[DEPLOY] {service.name} {payload['deployment']['ref']} -> {final_status.upper()}")


def maybe_inject_degradation(db, services):
    if random.random() > 0.10:
        return
    service = random.choice(services)
    latest = (
        db.query(Deployment)
        .filter(Deployment.service_id == service.id, Deployment.status == "success")
        .order_by(Deployment.completed_at.desc())
        .first()
    )

    db.add(
        HealthCheck(
            service_id=service.id,
            checked_at=datetime.utcnow(),
            response_time_ms=random.uniform(1400, 2600),
            status_code=503,
            is_healthy=False,
            cpu_percent=random.uniform(80, 98),
            memory_percent=random.uniform(84, 99),
            error_rate_percent=random.uniform(4.0, 12.0),
            endpoint_checked=f"https://{service.name}.svc.cluster.local/health",
        )
    )
    db.commit()

    if latest:
        print(f"[INCIDENT] Potential degradation near deploy {latest.version} on {service.name}")


def main():
    print("Starting DeployRadar live simulator...")
    last_deploy = datetime.utcnow()
    last_degradation = datetime.utcnow()

    while True:
        db = SessionLocal()
        try:
            services = db.query(Service).all()
            if not services:
                print("No services found. Waiting for seed data...")
                time.sleep(10)
                continue

            create_health_burst(db, services)

            now = datetime.utcnow()
            if (now - last_deploy) >= timedelta(minutes=5):
                fire_deploy_webhook(services)
                last_deploy = now

            if (now - last_degradation) >= timedelta(minutes=15):
                maybe_inject_degradation(db, services)
                last_degradation = now

        except Exception as exc:
            print(f"Simulator error: {exc}")
        finally:
            db.close()

        time.sleep(30)


if __name__ == "__main__":
    main()
