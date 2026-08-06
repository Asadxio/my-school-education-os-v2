#!/bin/bash
set -e

echo "=== 1. Setting up 4GB Swap Space ==="
if [ ! -f /swapfile ]; then
    sudo fallocate -l 4G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
    echo "Swap space configured successfully!"
else
    echo "Swap space already exists."
fi

echo "=== 2. Updating Packages ==="
sudo apt-get update -y

echo "=== 3. Installing Docker, Docker Compose, Git, Nginx ==="
sudo apt-get install -y docker.io docker-compose git nginx

echo "=== 4. Adding ubuntu user to docker group ==="
sudo usermod -aG docker ubuntu || true

echo "=== 5. Cloning Repository ==="
cd /home/ubuntu
# GH_PAT must be injected as a secret by the CI/CD pipeline or set before calling this script.
# Never hardcode tokens in source files.
if [ -z "${GH_PAT}" ]; then
    echo "ERROR: GH_PAT environment variable is not set. Aborting." >&2
    exit 1
fi
if [ ! -d "my-school-education-os" ]; then
    git clone "https://${GH_PAT}@github.com/Asadxio/my-school-education-os.git"
else
    cd my-school-education-os
    git pull "https://${GH_PAT}@github.com/Asadxio/my-school-education-os.git" main
    cd ..
fi

echo "=== 6. Configuring Environment Variables ==="
cd /home/ubuntu/my-school-education-os

cat << 'EOF' > .env
POSTGRES_USER=core
POSTGRES_PASSWORD=SuperSecurePassword123!
POSTGRES_DB=core_db
DATABASE_URL=postgresql://core:SuperSecurePassword123!@myschool-db.c90wu2mgy4vd.ap-south-1.rds.amazonaws.com:5432/core_db
REDIS_PASSWORD=SuperSecureRedisPassword123!
REDIS_URL=redis://:SuperSecureRedisPassword123!@master.myschool-redis.pxslhr.aps1.cache.amazonaws.com:6379/0
MINIO_ROOT_USER=admin
MINIO_ROOT_PASSWORD=password
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=admin
GF_SECURITY_ADMIN_PASSWORD=admin
EOF

echo "=== 7. Modifying docker-compose.yml API Gateway Port ==="
# Map container port 80 to host port 8082 to avoid conflict with system Nginx on port 80
sed -i 's/- 80:80/- 8082:80/g' docker-compose.yml

echo "=== 8. Starting Backend Services via Docker Compose ==="
sudo docker-compose down || true
sudo docker-compose up -d --build

echo "=== 9. Running Database Migrations ==="
sudo docker-compose run --rm alembic_migrator

echo "=== 10. Building and Running Next.js Frontend Container ==="
# Stop any existing frontend container
sudo docker stop nextjs-frontend || true
sudo docker rm nextjs-frontend || true

# Build and run
sudo docker build -t nextjs-frontend -f apps/web/Dockerfile .
sudo docker run -d --name nextjs-frontend --restart always -p 3001:3000 nextjs-frontend

echo "=== 11. Configuring Nginx Reverse Proxy ==="
sudo tee /etc/nginx/sites-available/myschool.conf << 'NGINX_EOF'
server {
    listen 80;
    server_name _;

    # Next.js Frontend
    location / {
        proxy_pass http://127.0.0.1:3001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # API and GraphQL gateway routing
    location ~ ^/(api/v1|graphql|health) {
        proxy_pass http://127.0.0.1:8082;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGINX_EOF

sudo ln -sf /etc/nginx/sites-available/myschool.conf /etc/nginx/sites-enabled/default
sudo systemctl restart nginx

echo "=== Remote Deployment Script Execution Complete ==="
