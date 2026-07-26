import os

for root, dirs, files in os.walk('src/domain'):
    if 'repositories.py' in files:
        path = os.path.join(root, 'repositories.py')
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if 'event.to_dict()' in content:
            content = content.replace('event.to_dict()', 'event.model_dump() if hasattr(event, "model_dump") else event.dict()')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
