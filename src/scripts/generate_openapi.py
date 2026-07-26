import json
import sys
from fastapi.openapi.utils import get_openapi
from src.main import app

def generate_openapi(output_file: str):
    with open(output_file, 'w') as f:
        json.dump(get_openapi(
            title=app.title,
            version=app.version,
            openapi_version=app.openapi_version,
            description=app.description,
            routes=app.routes,
        ), f, indent=2)
    print(f"OpenAPI documentation generated at {output_file}")

if __name__ == "__main__":
    generate_openapi("openapi.json")
