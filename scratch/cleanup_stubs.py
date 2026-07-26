import os

app_dir = r"C:\Users\xioas\antigravity\silly-volta\apps\web\src\app"

files_to_delete = []

for root, dirs, files in os.walk(app_dir):
    # We want to keep page.tsx files, but delete layout.tsx, loading.tsx, error.tsx in subfolders
    # under C:\Users\xioas\antigravity\silly-volta\apps\web\src\app\app
    if "app\\app\\" in root or "app/app/" in root:
        for file in files:
            if file in ["layout.tsx", "loading.tsx", "error.tsx"]:
                full_path = os.path.join(root, file)
                files_to_delete.append(full_path)

print(f"Found {len(files_to_delete)} stub files to delete:")
for f in files_to_delete:
    print(f"- {f}")
    os.remove(f)

print("Redundant stub files deleted successfully.")
