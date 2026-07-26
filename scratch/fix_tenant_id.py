import os
import re

def remove_hardcoded_tenant_id():
    src_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src')
    
    # Regex to find `tenant_id="default",` or `tenant_id="default"`
    pattern1 = re.compile(r'\s*tenant_id\s*=\s*["\']default["\']\s*,?')
    pattern2 = re.compile(r'\s*["\']tenant_id["\']\s*:\s*["\']default["\']\s*,?')
    
    for root, dirs, files in os.walk(src_dir):
        for file in files:
            if file.endswith('.py') and file != 'envelope.py' and file != 'tenant.py' and file != 'outbox.py':
                path = os.path.join(root, file)
                
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                if 'tenant_id="default"' in content or "tenant_id='default'" in content or '"tenant_id": "default"' in content or "'tenant_id': 'default'" in content:
                    new_content = pattern1.sub('', content)
                    new_content = pattern2.sub('', new_content)
                    
                    if new_content != content:
                        with open(path, 'w', encoding='utf-8') as f:
                            f.write(new_content)
                        print(f"Removed hardcoded tenant_id from {path}")

if __name__ == '__main__':
    remove_hardcoded_tenant_id()
