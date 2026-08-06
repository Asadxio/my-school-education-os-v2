import os

app_dir = "apps/web/src/app"
for root, dirs, files in os.walk(app_dir):
    for file in files:
        if file.endswith(".tsx") or file.endswith(".jsx"):
            rel_path = os.path.relpath(os.path.join(root, file), app_dir)
            print(f"Page/Component: {rel_path}")
