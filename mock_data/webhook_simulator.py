#!/usr/bin/env python3
import argparse
import random
import requests


def github_payload(service: str):
    return {
        "repository": {
            "name": service,
            "html_url": f"https://github.com/example/{service}",
        },
        "deployment": {
            "environment": "production",
            "ref": f"v{random.randint(1,4)}.{random.randint(0,9)}.{random.randint(0,20)}",
            "sha": f"{random.getrandbits(48):012x}",
            "description": "Webhook simulator deploy",
        },
        "sender": {"login": random.choice(["sarah.chen", "john.doe", "nina.patel", "alex.ng"])},
    }


def gitlab_payload(service: str):
    return {
        "project": {"name": service, "web_url": f"https://gitlab.com/example/{service}"},
        "object_attributes": {
            "ref": f"v{random.randint(1,4)}.{random.randint(0,9)}.{random.randint(0,20)}",
            "sha": f"{random.getrandbits(48):012x}",
            "status": "running",
            "detailed_status": "running",
        },
        "user": {"username": random.choice(["farhan.ali", "julia.brown", "liam.king"])},
    }


def main():
    parser = argparse.ArgumentParser(description="DeployRadar webhook simulator")
    parser.add_argument("--provider", choices=["github", "gitlab"], default="github")
    parser.add_argument("--service", default="auth-service")
    parser.add_argument("--api", default="http://localhost/api")
    args = parser.parse_args()

    if args.provider == "github":
        payload = github_payload(args.service)
        url = f"{args.api}/webhooks/github"
    else:
        payload = gitlab_payload(args.service)
        url = f"{args.api}/webhooks/gitlab"

    response = requests.post(url, json=payload, timeout=15)
    print(response.status_code)
    print(response.text)


if __name__ == "__main__":
    main()
