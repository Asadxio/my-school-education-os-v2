import os, glob

for file_path in glob.glob('apps/web/src/**/*.tsx', recursive=True):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'variant="primary"' in content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content.replace('variant="primary"', 'variant="default"'))
        print(f"Fixed {file_path}")
