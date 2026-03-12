PROJECT=deployradar

up:
	docker compose up --build -d

down:
	docker compose down

seed:
	docker compose exec api python /mock_data/generate_mock_data.py --days 90 --scenario normal

seed-chaotic:
	docker compose exec api python /mock_data/generate_mock_data.py --days 90 --scenario chaotic

seed-elite:
	docker compose exec api python /mock_data/generate_mock_data.py --days 90 --scenario elite

simulate:
	docker compose up -d mock-simulator

reset:
	docker compose down -v
	docker compose up --build -d postgres redis api
	sleep 10
	docker compose exec api python /mock_data/generate_mock_data.py --days 90 --scenario normal

logs:
	docker compose logs -f --tail=150

shell-api:
	docker compose exec api bash

shell-db:
	docker compose exec postgres psql -U $$POSTGRES_USER -d $$POSTGRES_DB

test:
	docker compose exec api pytest -q /tests

webhook-test:
	python mock_data/webhook_simulator.py --provider github --service auth-service --api http://localhost/api
