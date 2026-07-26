.PHONY: test install run docker-up docker-down k8s-deploy

install:
	pip install -r requirements.txt

test:
	pytest src/tests/ src/domain/*/tests/

test-chaos:
	pytest src/tests/chaos/

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

build-images:
	docker build -t core-platform/admissions -f Dockerfile .
	docker build -t core-platform/graphql-gateway -f Dockerfile .
	# We would typically use a script to build all services

k8s-deploy:
	helm upgrade --install core-platform ./k8s/helm/core-platform --namespace core-education --create-namespace
