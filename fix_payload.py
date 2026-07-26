import os

for root, dirs, files in os.walk('src/domain'):
    for f in files:
        if f.endswith('.py'):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            if 'event.data' in content:
                content = content.replace('event.data', 'event.payload')
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(content)
