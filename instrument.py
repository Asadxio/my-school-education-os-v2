import os
import re

services = ['academics', 'library', 'hr', 'attendance', 'crm', 'admissions', 'finance']
for svc in services:
    path = f'src/domain/{svc}/main.py'
    if not os.path.exists(path):
        continue
    with open(path, 'r') as f:
        content = f.read()

    # Remove any existing manual metrics mounting
    content = re.sub(r'from prometheus_client import make_asgi_app\n', '', content)
    content = re.sub(r'metrics_app = make_asgi_app\(\)\napp\.mount\(\"/metrics\", metrics_app\)\n', '', content)
    
    # Remove existing setup_telemetry without app
    content = re.sub(r'setup_telemetry\(\".*?\"\)\n', '', content)
    content = re.sub(r'configure_platform_logger\(\".*?\"\)\n', '', content)
    
    # Remove existing imports of setup_telemetry to avoid duplicates
    content = re.sub(r'from src.shared.observability.logging import configure_platform_logger\n', '', content)
    content = re.sub(r'from src.shared.observability.telemetry import setup_telemetry\n', '', content)

    # Now inject them right after pp = FastAPI(...)
    injection = f'''
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
configure_platform_logger(\"{svc}\")
setup_telemetry(\"{svc}\", app=app)
'''
    
    content = re.sub(r'(app = FastAPI\([^)]*\))', r'\1' + injection, content)
    
    with open(path, 'w') as f:
        f.write(content)
    print(f'Instrumented {svc}')
