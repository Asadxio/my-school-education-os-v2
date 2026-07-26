.PHONY: dev up down logs clean shell

dev: up

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

clean:
	docker compose down -v
	rm -rf prometheus_data grafana_data postgres_data redis_data minio_data loki_data

shell-kafka:
	docker compose exec kafka kafka-topics --bootstrap-server localhost:9092 --list

test:
	docker run --rm -v ${PWD}/../../:/app -w /app/silly-volta -e PYTHONPATH=/app/silly-volta python:3.13-slim bash -c "pip install -r requirements.txt && pytest src/domain/crm/tests/"

test-e2e:
	docker run --rm -v ${PWD}/../../:/app -w /app/silly-volta -e PYTHONPATH=/app/silly-volta python:3.13-slim bash -c "pip install -r requirements.txt && pytest src/tests/e2e/"
