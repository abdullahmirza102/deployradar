#!/usr/bin/env python3
import argparse
import random
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

ROOT = Path(__file__).resolve().parents[1]
for candidate in [Path("/app"), ROOT / "backend"]:
    if candidate.exists():
        sys.path.append(str(candidate))

from app.core.database import SessionLocal  # noqa: E402
from app.models.activity_event import ActivityEvent  # noqa: E402
from app.models.deployment import Deployment  # noqa: E402
from app.models.health_check import HealthCheck  # noqa: E402
from app.models.incident import Incident  # noqa: E402
from app.models.rollback import Rollback  # noqa: E402
from app.models.service import Service  # noqa: E402

fake = Faker()

SERVICES = [
    ("auth-service", "Python/FastAPI", "Platform"),
    ("payment-gateway", "Java/Spring", "Payments"),
    ("user-api", "Node.js/Express", "Core"),
    ("notification-service", "Go", "Platform"),
    ("product-catalog", "Python/Django", "Commerce"),
    ("order-processor", "Java/Spring", "Commerce"),
    ("search-service", "Node.js", "Search"),
    ("analytics-pipeline", "Python", "Data"),
    ("media-service", "Go", "Core"),
    ("api-gateway", "Nginx/Lua", "Platform"),
]

TEAM_ENGINEERS = {
    "Platform": ["sarah.chen", "omar.khan", "lena.park", "mike.ross", "john.doe", "ravi.iyer"],
    "Payments": ["nina.patel", "farhan.ali", "kristen.lee", "ivan.kim", "dina.malik"],
    "Core": ["alex.ng", "zoe.li", "samir.hassan", "noah.carter", "emma.wu"],
    "Commerce": ["julia.brown", "yusuf.ali", "mia.garcia", "ethan.long", "hana.kim"],
    "Search": ["liam.king", "sadia.r", "harper.reed", "amir.zafar", "owen.clark"],
    "Data": ["fatima.naqvi", "kevin.moore", "aya.saito", "aaron.cho", "megan.shah"],
}

COMMITS = [
    "fix: resolve memory leak in connection pool",
    "feat: add retry logic for payment processor",
    "chore: update dependencies",
    "fix: harden timeout handling for upstream API",
    "feat: improve cache invalidation path",
    "refactor: simplify deployment configuration loader",
    "fix: patch race condition in worker shutdown",
    "feat: add request tracing span attributes",
    "perf: optimize read path for high traffic endpoint",
    "chore: bump base image and security patches",
]

SCENARIO_TUNING = {
    "normal": {"success_low": 0.85, "success_high": 0.92, "incidents": (15, 20)},
    "chaotic": {"success_low": 0.62, "success_high": 0.78, "incidents": (24, 34)},
    "elite": {"success_low": 0.94, "success_high": 0.99, "incidents": (4, 8)},
    "degrading": {"success_low": 0.72, "success_high": 0.92, "incidents": (16, 24)},
}


def parse_args():
    parser = argparse.ArgumentParser(description="Generate DeployRadar mock data")
    parser.add_argument("--days", type=int, default=90, help="History depth in days")
    parser.add_argument("--services", type=str, default="all", help="Comma-separated service names")
    parser.add_argument(
        "--scenario",
        type=str,
        default="normal",
        choices=["normal", "chaotic", "elite", "degrading"],
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    return parser.parse_args()


def semver_bump(version: str, level: str) -> str:
    major, minor, patch = [int(x) for x in version.split(".")]
    if level == "major":
        major += 1
        minor = 0
        patch = 0
    elif level == "minor":
        minor += 1
        patch = 0
    else:
        patch += 1
    return f"{major}.{minor}.{patch}"


def status_for_scenario(scenario: str, day_age: int) -> str:
    tuning = SCENARIO_TUNING[scenario]
    success_rate = random.uniform(tuning["success_low"], tuning["success_high"])
    if scenario == "degrading" and day_age < 14:
        success_rate -= 0.22

    roll = random.random()
    if roll < success_rate:
        return "success"
    if roll < success_rate + 0.08:
        return "rolled_back"
    return "failed"


def baseline_metrics(scenario: str, day_age: int) -> tuple[float, float, float, float]:
    if scenario == "chaotic":
        return (
            random.uniform(160, 620),
            random.uniform(0.3, 3.2),
            random.uniform(35, 86),
            random.uniform(45, 92),
        )
    if scenario == "elite":
        return (
            random.uniform(70, 210),
            random.uniform(0.05, 0.45),
            random.uniform(20, 55),
            random.uniform(35, 68),
        )
    if scenario == "degrading":
        multiplier = 1.0 if day_age > 14 else 1.7
        return (
            random.uniform(90, 280) * multiplier,
            random.uniform(0.1, 0.9) * multiplier,
            random.uniform(25, 65) * multiplier,
            random.uniform(40, 72) * multiplier,
        )
    return (
        random.uniform(80, 300),
        random.uniform(0.1, 0.6),
        random.uniform(20, 60),
        random.uniform(40, 70),
    )


def clear_existing(db, service_names):
    service_rows = db.query(Service).filter(Service.name.in_(service_names)).all()
    ids = [service.id for service in service_rows]
    if not ids:
        return
    db.query(Rollback).filter(Rollback.service_id.in_(ids)).delete(synchronize_session=False)
    db.query(Incident).filter(Incident.service_id.in_(ids)).delete(synchronize_session=False)
    db.query(HealthCheck).filter(HealthCheck.service_id.in_(ids)).delete(synchronize_session=False)
    db.query(Deployment).filter(Deployment.service_id.in_(ids)).delete(synchronize_session=False)
    db.query(Service).filter(Service.id.in_(ids)).delete(synchronize_session=False)
    db.commit()


def main():
    args = parse_args()
    if args.seed is not None:
        random.seed(args.seed)
        Faker.seed(args.seed)

    selected = SERVICES
    if args.services != "all":
        requested = {x.strip() for x in args.services.split(",") if x.strip()}
        selected = [row for row in SERVICES if row[0] in requested]

    db = SessionLocal()
    try:
        clear_existing(db, [name for name, _, _ in selected])

        start = datetime.utcnow() - timedelta(days=args.days)
        now = datetime.utcnow()

        service_rows = {}
        deployment_tracker = defaultdict(list)

        for name, language, team in selected:
            service = Service(
                name=name,
                repo_url=f"https://github.com/example/{name}",
                language=language,
                team=team,
                owner_email=f"{team.lower()}@deployradar.local",
                current_version="1.0.0",
                previous_version="0.9.0",
                health_status="healthy",
                health_score=random.uniform(80, 99),
                created_at=start,
            )
            db.add(service)
            db.flush()
            service_rows[name] = service

            version = "1.0.0"
            current = start
            while current < now:
                weekly_target = random.randint(2, 8)
                day_target = max(0, round(weekly_target / 7 + random.uniform(-0.3, 0.8)))
                for _ in range(day_target):
                    deploy_time = current + timedelta(hours=random.randint(0, 23), minutes=random.randint(0, 59))
                    if deploy_time > now:
                        continue
                    day_age = (now - deploy_time).days
                    status = status_for_scenario(args.scenario, day_age)
                    bump = random.choices(["patch", "minor", "major"], weights=[76, 20, 4])[0]
                    new_version = semver_bump(version, bump)
                    duration = random.randint(120, 900)
                    deployment = Deployment(
                        service_id=service.id,
                        version=new_version,
                        previous_version=version,
                        deployed_by=random.choice(TEAM_ENGINEERS[team]),
                        deploy_source=random.choice(["github_actions", "gitlab_ci", "manual", "api"]),
                        environment=random.choices(
                            ["production", "staging", "development"],
                            weights=[68, 20, 12],
                        )[0],
                        status=status,
                        started_at=deploy_time,
                        completed_at=deploy_time + timedelta(seconds=duration),
                        duration_seconds=duration,
                        commit_sha=fake.sha1()[:12],
                        commit_message=random.choice(COMMITS),
                        branch=random.choice(["main", "release", "hotfix", "develop"]),
                        pr_url=f"https://github.com/example/{name}/pull/{random.randint(10, 3000)}",
                        config_changes={
                            random.choice(
                                [
                                    "DB_CONNECTION_POOL_SIZE",
                                    "WORKER_CONCURRENCY",
                                    "REDIS_TIMEOUT_MS",
                                    "API_RETRY_BACKOFF",
                                    "REQUEST_TIMEOUT_MS",
                                ]
                            ): str(random.randint(5, 200))
                        },
                        caused_incident=False,
                    )
                    db.add(deployment)
                    deployment_tracker[service.id].append(deployment)
                    version = new_version
                    service.previous_version = deployment.previous_version
                    service.current_version = deployment.version
                current += timedelta(days=1)

            # Hourly health checks.
            t = start
            while t < now:
                day_age = (now - t).days
                response, error, cpu, memory = baseline_metrics(args.scenario, day_age)
                is_healthy = response < 2000 and error < 5 and cpu < 95 and memory < 96
                status_code = 200 if is_healthy else random.choice([500, 502, 503, 504])
                db.add(
                    HealthCheck(
                        service_id=service.id,
                        checked_at=t,
                        response_time_ms=round(response, 2),
                        status_code=status_code,
                        is_healthy=is_healthy,
                        cpu_percent=round(cpu, 2),
                        memory_percent=round(memory, 2),
                        error_rate_percent=round(error, 3),
                        endpoint_checked=f"https://{name}.svc.cluster.local/health",
                    )
                )
                t += timedelta(hours=1)

        db.commit()

        incident_target_low, incident_target_high = SCENARIO_TUNING[args.scenario]["incidents"]
        incident_target = random.randint(incident_target_low, incident_target_high)
        deployment_incident_count = min(8, max(4, incident_target // 2))
        infra_incident_count = max(3, incident_target - deployment_incident_count)

        all_deployments = db.query(Deployment).filter(Deployment.status.in_(["success", "failed", "rolled_back"])).all()
        random.shuffle(all_deployments)

        # Deployment-caused incidents.
        for deployment in all_deployments[:deployment_incident_count]:
            service = db.query(Service).filter(Service.id == deployment.service_id).first()
            if not service:
                continue
            deploy_end = deployment.completed_at or deployment.started_at
            detected = deploy_end + timedelta(minutes=random.randint(3, 12))
            duration = random.randint(15, 180)
            severity = random.choices(["critical", "high", "medium"], weights=[20, 45, 35])[0]
            resolved = random.random() < 0.72
            incident = Incident(
                service_id=service.id,
                deployment_id=deployment.id,
                title=f"Post-deploy regression in {service.name}",
                description="Health score dropped shortly after deployment",
                severity=severity,
                status="resolved" if resolved else random.choice(["open", "investigating"]),
                detected_at=detected,
                resolved_at=detected + timedelta(minutes=duration) if resolved else None,
                duration_minutes=duration if resolved else None,
                is_deployment_caused=True,
                root_cause_hint=(
                    f"Health score dropped from {random.randint(82, 98)} to {random.randint(35, 69)} within "
                    f"{random.randint(4, 10)} minutes of {deployment.version} deployment by {deployment.deployed_by}. "
                    f"Possible causes: config change in {', '.join((deployment.config_changes or {}).keys())}, "
                    f"memory increase detected (+{random.randint(12, 45)}%)."
                ),
                resolution_notes="Rollback completed and memory threshold tuned."
                if resolved and random.random() < 0.4
                else None,
            )
            deployment.caused_incident = True
            db.add(incident)

            # Inject degraded checks around incident.
            for minute in [2, 4, 8, 12]:
                db.add(
                    HealthCheck(
                        service_id=service.id,
                        checked_at=deploy_end + timedelta(minutes=minute),
                        response_time_ms=random.uniform(900, 2600),
                        status_code=random.choice([500, 502, 503]),
                        is_healthy=False,
                        cpu_percent=random.uniform(70, 98),
                        memory_percent=random.uniform(75, 99),
                        error_rate_percent=random.uniform(2.5, 11.0),
                        endpoint_checked=f"https://{service.name}.svc.cluster.local/health",
                    )
                )

        infra_causes = [
            "DB connection pool exhaustion",
            "Memory leak accumulation in background workers",
            "Upstream API timeout cascade",
            "Redis saturation due to unbounded queue",
            "Node pressure causing intermittent packet loss",
        ]

        services_all = list(service_rows.values())
        for _ in range(infra_incident_count):
            service = random.choice(services_all)
            detected = now - timedelta(days=random.randint(0, args.days), hours=random.randint(0, 12))
            duration = random.randint(20, 360)
            resolved = random.random() < 0.8
            notes = None
            if resolved and random.random() < 0.5:
                notes = random.choice(
                    [
                        "Scaled database read replicas and tuned pool sizing.",
                        "Restarted leaking worker pods and applied patch.",
                        "Added retries with jitter to upstream integration.",
                    ]
                )

            db.add(
                Incident(
                    service_id=service.id,
                    deployment_id=None,
                    title=f"Infrastructure incident affecting {service.name}",
                    description=random.choice(infra_causes),
                    severity=random.choice(["high", "medium", "low"]),
                    status="resolved" if resolved else random.choice(["open", "investigating"]),
                    detected_at=detected,
                    resolved_at=detected + timedelta(minutes=duration) if resolved else None,
                    duration_minutes=duration if resolved else None,
                    is_deployment_caused=False,
                    root_cause_hint="Pattern indicates infrastructure degradation rather than a single deployment.",
                    resolution_notes=notes,
                )
            )

        # Activity feed seed.
        for service in services_all:
            db.add(
                ActivityEvent(
                    event_type="seed_complete",
                    service_name=service.name,
                    message=f"Seeded history for {service.name}",
                    payload={"service_id": service.id, "service_name": service.name},
                    created_at=now,
                )
            )

        db.commit()

        print(
            f"Seeded scenario={args.scenario} days={args.days} services={len(selected)} incidents~{incident_target}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
