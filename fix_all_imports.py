import os
import re

for root, dirs, files in os.walk('src'):
    for f in files:
        if f.endswith('.py'):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            changed = False
            
            if 'from src.shared.events.outbox import OutboxMessage, InboxMessage' in content:
                content = content.replace('from src.shared.events.outbox import OutboxMessage, InboxMessage', 'from src.shared.events.outbox import OutboxMessage\nfrom src.shared.events.inbox import InboxMessage')
                changed = True
                
            if 'from shared.events.outbox import OutboxMessage, InboxMessage' in content:
                content = content.replace('from shared.events.outbox import OutboxMessage, InboxMessage', 'from src.shared.events.outbox import OutboxMessage\nfrom src.shared.events.inbox import InboxMessage')
                changed = True

            if changed:
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(content)
                print(f"Fixed {path}")
