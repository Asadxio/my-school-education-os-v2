import os
import re
import ast

WORKSPACE_DIR = os.getcwd()

def run_quality_checks():
    print("=========================================")
    print("STARTING CODE QUALITY & ARCHITECTURE AUDIT")
    print("=========================================\n")

    violations_count = 0

    # 1. Layer Isolation Audit (DDD boundaries)
    print("--- 1. DDD Layer Isolation Audit ---")
    domain_dir = os.path.join(WORKSPACE_DIR, "src", "domain")
    isolation_violations = []
    
    for root, dirs, files in os.walk(domain_dir):
        if "domain" in root.split(os.sep):
            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                        # Check for forbidden imports in Domain Layer
                        if "fastapi" in content.lower():
                            isolation_violations.append(f"Forbidden FastAPI import in Domain Model: {file_path}")
                        if "sqlalchemy.orm" in content.lower() and "baseentity" not in content.lower():
                            isolation_violations.append(f"Forbidden SQLAlchemy ORM import in Domain Model: {file_path}")
                        if "infrastructure" in content.lower():
                            isolation_violations.append(f"Forbidden Infrastructure import in Domain Model: {file_path}")
                            
    if not isolation_violations:
        print("  - Layer Isolation: PASS (No domain leakage)")
    else:
        print(f"  - Layer Isolation: WARNING/FAIL ({len(isolation_violations)} violations found)")
        for v in isolation_violations[:5]:
            print(f"    - {v}")
        violations_count += len(isolation_violations)

    # 2. DDD Repository Boundary Audit (session.commit() leaks)
    print("\n--- 2. Repository Transaction Boundary Audit ---")
    commit_violations = []
    for root, dirs, files in os.walk(domain_dir):
        if "infrastructure" in root.split(os.sep):
            for file in files:
                if file == "repositories.py":
                    file_path = os.path.join(root, file)
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f, 1):
                            if "self.session.commit()" in line:
                                commit_violations.append(f"{file_path}:{i} - self.session.commit() leak")
                                
    if not commit_violations:
        print("  - Repository Commit Boundaries: PASS")
    else:
        print(f"  - Repository Commit Boundaries: WARNING/FAIL ({len(commit_violations)} commit leaks found in repositories)")
        for c in commit_violations[:5]:
            print(f"    - {c}")
        violations_count += len(commit_violations)

    # 3. Complexity & Cognitive Code Smells Audit
    print("\n--- 3. Complexity & Large Classes Audit ---")
    large_methods = []
    for root, dirs, files in os.walk(os.path.join(WORKSPACE_DIR, "src")):
        if "tests" in root or "__pycache__" in root:
            continue
        for file in files:
            if file.endswith(".py"):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        node = ast.parse(f.read(), filename=file_path)
                        for child in ast.walk(node):
                            if isinstance(child, ast.FunctionDef):
                                length = len(child.body)
                                if length > 40:  # Functions with more than 40 statements
                                    large_methods.append(f"{file_path} - Function '{child.name}' has {length} statements")
                except Exception:
                    pass
                    
    if not large_methods:
        print("  - Method Length Audit: PASS (All methods <= 40 statements)")
    else:
        print(f"  - Method Length Audit: WARNING ({len(large_methods)} large methods found)")
        for m in large_methods[:5]:
            print(f"    - {m}")

    # 4. Security Code Smells (eval, exec, weak randomness)
    print("\n--- 4. Security Code Smells Audit ---")
    security_smells = []
    for root, dirs, files in os.walk(os.path.join(WORKSPACE_DIR, "src")):
        if "tests" in root or "__pycache__" in root:
            continue
        for file in files:
            if file.endswith(".py"):
                file_path = os.path.join(root, file)
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    for i, line in enumerate(f, 1):
                        if "eval(" in line and "deval" not in line:
                            security_smells.append(f"{file_path}:{i} - Use of eval()")
                        if "exec(" in line and "execute" not in line:
                            security_smells.append(f"{file_path}:{i} - Use of exec()")
                            
    if not security_smells:
        print("  - Security Code Smells: PASS")
    else:
        print(f"  - Security Code Smells: WARNING/FAIL ({len(security_smells)} smells found)")
        for s in security_smells[:5]:
            print(f"    - {s}")
        violations_count += len(security_smells)

    # 5. Documentation & Docstring Coverage
    print("\n--- 5. Documentation Density Audit ---")
    total_funcs = 0
    documented_funcs = 0
    for root, dirs, files in os.walk(os.path.join(WORKSPACE_DIR, "src")):
        if "tests" in root or "__pycache__" in root:
            continue
        for file in files:
            if file.endswith(".py"):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        node = ast.parse(f.read(), filename=file_path)
                        for child in ast.walk(node):
                            if isinstance(child, ast.FunctionDef):
                                total_funcs += 1
                                if ast.get_docstring(child):
                                    documented_funcs += 1
                except Exception:
                    pass
                    
    coverage_pct = (documented_funcs / total_funcs * 100) if total_funcs > 0 else 100.0
    print(f"  - Docstring Coverage: {coverage_pct:.2f}% ({documented_funcs}/{total_funcs} functions documented)")
    if coverage_pct >= 80.0:
        print("  - Documentation Density: PASS")
    else:
        print("  - Documentation Density: WARNING (Coverage below 80%)")

    print("\n=========================================")
    print("CODE QUALITY & ARCHITECTURE AUDIT COMPLETED")
    print("=========================================")

if __name__ == "__main__":
    run_quality_checks()
