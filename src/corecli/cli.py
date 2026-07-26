import argparse
import sys
import shutil
from pathlib import Path

def new_service(args):
    service_name = args.name.lower()
    print(f"Scaffolding new service: {service_name}...")
    
    # Path logic
    repo_root = Path(__file__).resolve().parent.parent.parent
    template_dir = repo_root / "src" / "templates" / "golden_service"
    target_dir = repo_root / "src" / "domain" / service_name

    if target_dir.exists():
        print(f"Error: Service {service_name} already exists.")
        sys.exit(1)

    print(f"Copying template from {template_dir} to {target_dir}")
    shutil.copytree(template_dir, target_dir)
    print(f"✅ Service '{service_name}' created successfully.")
    print(f"Don't forget to update the README and ports!")

import ast

def check_cross_imports(repo_root: Path):
    domain_dir = repo_root / "src" / "domain"
    if not domain_dir.exists():
        return True

    domains = [d.name for d in domain_dir.iterdir() if d.is_dir() and d.name != "__pycache__"]
    violations = []

    for domain in domains:
        domain_path = domain_dir / domain
        for py_file in domain_path.rglob("*.py"):
            if "tests" in py_file.parts:
                continue
            with open(py_file, "r", encoding="utf-8") as f:
                try:
                    tree = ast.parse(f.read(), filename=str(py_file))
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ImportFrom):
                            module = node.module
                            if module and module.startswith("src.domain."):
                                imported_domain = module.split(".")[2]
                                if imported_domain != domain:
                                    violations.append((domain, py_file.name, imported_domain))
                except Exception as e:
                    pass

    if violations:
        for v in violations:
            print(f"❌ Architecture Violation: Domain '{v[0]}' imports from '{v[2]}' in file {v[1]}. Must use async events!")
        return False
    else:
        print("✅ No Cross Imports detected. Boundaries are isolated.")
        return True

def doctor(args):
    print("Running Architecture Doctor...")
    repo_root = Path(__file__).resolve().parent.parent.parent
    
    cross_imports_ok = check_cross_imports(repo_root)
    
    registry_path = repo_root / "src" / "shared" / "events" / "registry.py"
    if registry_path.exists():
        print("✅ Event Registry present")
    else:
        print("❌ Event Registry missing")
        
    if cross_imports_ok:
        print("✅ All architecture checks passed.")
    else:
        print("❌ Architecture fitness checks failed.")
        sys.exit(1)

def dev(args):
    print("Starting local developer platform...")
    import subprocess
    repo_root = Path(__file__).resolve().parent.parent.parent
    infra_dir = repo_root / "infrastructure" / "local"
    subprocess.run(["make", "dev"], cwd=infra_dir)

def test(args):
    print(f"Running tests for platform...")
    import subprocess
    subprocess.run(["pytest", "tests/"])

def main():
    parser = argparse.ArgumentParser(description="CORE_EDUCATION_PLATFORM Developer CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # new-service
    parser_new = subparsers.add_parser("new-service", help="Scaffold a new bounded context")
    parser_new.add_argument("name", type=str, help="Name of the service (e.g., Inventory)")
    parser_new.set_defaults(func=new_service)

    # doctor
    parser_doctor = subparsers.add_parser("doctor", help="Run architecture fitness tests")
    parser_doctor.set_defaults(func=doctor)

    # dev
    parser_dev = subparsers.add_parser("dev", help="Start local infrastructure (Docker Compose)")
    parser_dev.set_defaults(func=dev)
    
    # test
    parser_test = subparsers.add_parser("test", help="Run platform tests")
    parser_test.set_defaults(func=test)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
