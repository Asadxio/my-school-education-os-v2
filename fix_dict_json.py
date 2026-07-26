import os

for root, dirs, files in os.walk('src'):
    for f in files:
        if f.endswith('.py'):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            changed = False
            
            if 'event.model_dump() if hasattr(event, "model_dump") else event.dict()' in content:
                content = content.replace('event.model_dump() if hasattr(event, "model_dump") else event.dict()', 'import json; json.loads(event.json())')
                changed = True
                
            if changed:
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(content)
