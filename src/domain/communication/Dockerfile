FROM python:3.13-slim

WORKDIR /app

# Install dependencies (stub)
# COPY requirements.txt .
# RUN pip install --no-cache-dir -r requirements.txt

# Copy service code and shared libraries
COPY src/templates/golden_service/ /app/
COPY src/shared/ /app/shared/
COPY src/platform_sdk/ /app/platform_sdk/

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
