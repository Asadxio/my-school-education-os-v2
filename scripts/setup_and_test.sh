#!/bin/bash
set -e

echo "Starting Core Education Platform Developer Setup..."

echo "1. Checking dependencies..."
if ! command -v docker-compose &> /dev/null
then
    echo "docker-compose could not be found. Please install Docker."
    exit 1
fi

echo "2. Starting infrastructure (Kafka, Postgres, Redis, Observability)..."
docker-compose up -d postgres zookeeper kafka kafka-ui redis minio keycloak jaeger prometheus grafana loki
echo "Waiting for databases to initialize..."
sleep 15

echo "3. Running database migrations (simulated by SQLAlchemy create_all in tests)"
# In a real environment, we would run Alembic here.

echo "4. Running test suite..."
export DATABASE_URL="sqlite:///./platform_test.db"
export KAFKA_BROKERS="mock"
pytest src/tests/ src/domain/*/tests/

echo "5. Starting Microservices (Local Development Mode)..."
# This would typically use Honcho or Foreman to spin up all FastAPI services
echo "Use 'docker-compose up' to run the full stack, or run individual services via uvicorn."
echo "Setup Complete!"
