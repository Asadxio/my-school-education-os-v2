import re

with open('docker-compose.yml', 'r') as f:
    content = f.read()

services_to_patch = ['graphql_gateway', 'academics', 'admissions', 'finance', 'crm', 'outbox_worker', 'consumer_worker']

for svc in services_to_patch:
    # Find the service block and add environment block if missing
    pattern = r'(  ' + svc + r':\n    build:[^\n]+\n(?:    command:[^\n]+\n)?    depends_on:\n(?:      - [^\n]+\n)+)'
    
    replacement = r'\1    environment:\n      - DATABASE_URL=postgresql://core:corepassword@postgres:5432/core_db\n      - OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317\n'
    
    content = re.sub(pattern, replacement, content)

with open('docker-compose.yml', 'w') as f:
    f.write(content)
