import os

for root, dirs, files in os.walk('src/domain'):
    if 'presentation' in root:
        for f in files:
            if f == 'api.py':
                path = os.path.join(root, f)
                with open(path, 'r', encoding='utf-8') as file:
                    content = file.read()
                
                changed = False
                
                if 'consumer.handle(event)' in content:
                    content = content.replace('consumer.handle(event)', 'consumer.process_event(event.model_dump() if hasattr(event, "model_dump") else event.dict())')
                    changed = True
                    
                if 'consumer = AnalyticsEventConsumer(db, service)' in content:
                    content = content.replace('consumer = AnalyticsEventConsumer(db, service)', 'consumer = AnalyticsEventConsumer(db)')
                    changed = True
                    
                if changed:
                    with open(path, 'w', encoding='utf-8') as file:
                        file.write(content)
