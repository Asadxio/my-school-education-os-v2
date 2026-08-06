import os
import json
import glob
import subprocess

modules = [
    "academics", "admissions", "ai", "analytics", "attendance", "auth", "automation",
    "bi", "billing", "communication", "crm", "documents", "examination", "finance",
    "hostel", "hr", "hrms", "integrations", "inventory", "library", "lms",
    "onboarding", "platform", "students", "super_admin", "timetable", "transport"
]

results = {}

for mod in modules:
    res = {
        "backend_has_code": os.path.exists(f"src/domain/{mod}"),
        "models_exist": os.path.exists(f"src/domain/{mod}/infrastructure/models.py") or os.path.exists(f"src/domain/{mod}/models.py"),
        "api_routes_exist": os.path.exists(f"src/domain/{mod}/presentation/api.py") or os.path.exists(f"src/domain/{mod}/api.py"),
        "tests_exist": len(glob.glob(f"tests/*{mod}*.py")) > 0 or len(glob.glob(f"tests/**/*{mod}*.py", recursive=True)) > 0,
        "frontend_page_exists": os.path.exists(f"apps/web/src/app/dashboard/{mod}") or os.path.exists(f"apps/web/src/app/admin/{mod}") or os.path.exists(f"apps/web/src/app/{mod}"),
    }
    results[mod] = res

print(json.dumps(results, indent=2))
