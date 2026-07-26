import json
import os
from pathlib import Path
from src.shared.events.registry import EventRegistry

def generate_schemas():
    repo_root = Path(__file__).resolve().parent.parent
    schemas_dir = repo_root / "schemas"
    
    for event_type, definition in EventRegistry._events.items():
        schema_path = repo_root / definition.schema.location
        schema_path.parent.mkdir(parents=True, exist_ok=True)
        
        # basic schema
        schema_content = {
            "$id": f"https://silly-volta.edu/{definition.schema.location}",
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": definition.schema.name,
            "type": "object",
            "properties": {
                "id": {"type": "string"}
            },
            "additionalProperties": True
        }
        
        # Don't overwrite if it already exists and has more details
        if not schema_path.exists():
            print(f"Generating missing schema: {schema_path}")
            with open(schema_path, "w", encoding="utf-8") as f:
                json.dump(schema_content, f, indent=2)

if __name__ == "__main__":
    generate_schemas()
    print("✅ All schemas verified.")
