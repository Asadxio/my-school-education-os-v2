import os, glob

for file_path in glob.glob('apps/web/src/app/**/error.tsx', recursive=True):
    with open(file_path, 'r') as f:
        content = f.read()
    
    if '"use client"' not in content and "'use client'" not in content:
        with open(file_path, 'w') as f:
            f.write('"use client";\n' + content)
        print(f"Fixed {file_path}")
