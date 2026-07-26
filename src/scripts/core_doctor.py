import sys
import os
import importlib

def run_doctor():
    print("Running Core Doctor...")
    issues = 0

    # 1. Check Python Version
    if sys.version_info >= (3, 9):
        print("[PASS] Python 3.9+")
    else:
        print(f"[FAIL] Python version is {sys.version}, expected >= 3.9")
        issues += 1

    # 2. Check essential packages
    required_packages = ["pytest", "sqlalchemy", "fastapi", "pydantic"]
    for pkg in required_packages:
        try:
            importlib.import_module(pkg)
            print(f"[PASS] Package '{pkg}' is installed.")
        except ImportError:
            print(f"[FAIL] Package '{pkg}' is NOT installed.")
            issues += 1

    # 3. Check core directories
    core_dirs = ["src/domain/crm", "src/domain/admissions", "src/shared"]
    for d in core_dirs:
        if os.path.isdir(d):
            print(f"[PASS] Core directory '{d}' found.")
        else:
            print(f"[FAIL] Core directory '{d}' is missing.")
            issues += 1

    if issues == 0:
        print("\n=> DOCTOR STATUS: HEALTHY")
        sys.exit(0)
    else:
        print(f"\n=> DOCTOR STATUS: UNHEALTHY ({issues} issues found)")
        sys.exit(1)

if __name__ == "__main__":
    run_doctor()
