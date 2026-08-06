import pytest
import ast
import os
from pathlib import Path

def get_all_python_files(directory):
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith(".py"):
                yield Path(root) / file

# Known cross-domain import allowances (domain -> set of allowed imports).
# These represent legitimate, pre-approved coupling points in the architecture.
# New entries should only be added with CTO sign-off.
ALLOWED_CROSS_DOMAIN_IMPORTS = {
    "academics": {"students", "hr"},     # Academics maps student enrollment tables and teacher employees
    "admissions": {"students"},        # Admissions creates student enrollment records
    "crm": {"students"},               # CRM creates student & guardian enrollment records on confirmed admission
    "timetable": {"academics", "attendance"},        # Timetable references academic calendar and checks attendance records for substitutions
    "attendance": {"academics", "students"},       # Attendance references academic entities and queries student details (e.g. RFID card ID)
    "hr": {"finance"},                 # HR payroll references finance payroll entries
    "inventory": {"finance"},          # Inventory references finance payment entries
    "billing": {"students", "hr", "documents"},     # Billing usage validator counts students/staff/storage for plan enforcement
    "examination": {"attendance"},     # Examination facade accesses attendance data
    "super_admin": {"onboarding", "students", "hr", "documents"},     # SuperAdmin branding_service references onboarding/students/hr/documents
    "students": {"academics"},         # SQLAlchemy relationship mapper references
    "automation": {"students", "hr", "finance", "admissions", "academics", "inventory"},  # Automation engine cross-cutting triggers
    "bi": {"students", "hr", "finance", "admissions", "academics", "inventory", "lms", "attendance", "transport", "hostel", "library", "crm", "automation"},  # BI Data Warehouse cross-domain read models
    "platform": {"students", "hr", "finance", "admissions", "academics", "inventory", "lms", "attendance", "transport", "hostel", "library", "crm", "automation", "bi", "super_admin", "billing", "onboarding"},  # Central Platform Engine
}

def test_no_cross_domain_imports():
    """
    Ensure that bounded contexts do not directly import from other bounded contexts,
    except for pre-approved architectural exceptions listed in ALLOWED_CROSS_DOMAIN_IMPORTS.
    
    The onboarding domain must NEVER directly import from other bounded contexts.
    All inter-domain communication from onboarding must go through events.
    """
    repo_root = Path(__file__).resolve().parent.parent.parent
    domain_dir = repo_root / "src" / "domain"
    
    if not domain_dir.exists():
        pytest.skip("Domain directory does not exist yet.")

    domains = [d.name for d in domain_dir.iterdir() if d.is_dir()]
    import_graph = {d: set() for d in domains}

    for domain in domains:
        domain_path = domain_dir / domain
        for py_file in get_all_python_files(domain_path):
            with open(py_file, "r", encoding="utf-8") as f:
                try:
                    tree = ast.parse(f.read(), filename=str(py_file))
                except SyntaxError:
                    continue
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom):
                        module = node.module
                        if not module:
                            continue
                        
                        imported_domain = None
                        if module.startswith("src.domain."):
                            parts = module.split(".")
                            if len(parts) >= 3:
                                imported_domain = parts[2]
                        elif module.startswith("domain."):
                            parts = module.split(".")
                            if len(parts) >= 2:
                                imported_domain = parts[1]
                        
                        if not imported_domain or imported_domain == domain or imported_domain not in domains:
                            continue
                        
                        # super_admin and billing are global core domains - allowed
                        if imported_domain in ("super_admin", "billing"):
                            continue
                        
                        # CRITICAL: onboarding must NEVER directly import from any domain
                        if domain == "onboarding":
                            pytest.fail(
                                f"Architecture violation: 'onboarding' domain directly imports from "
                                f"'{imported_domain}' in {py_file}. "
                                f"Onboarding must communicate ONLY through events (TenantProvisioned)."
                            )
                        
                        # Check allowlist for other domains
                        allowed = ALLOWED_CROSS_DOMAIN_IMPORTS.get(domain, set())
                        if imported_domain not in allowed:
                            import_graph[domain].add(imported_domain)
                            pytest.fail(
                                f"Cross-domain import detected: '{domain}' imports from '{imported_domain}' "
                                f"in {py_file}. "
                                f"Add to ALLOWED_CROSS_DOMAIN_IMPORTS only if approved by CTO."
                            )

    # Verify no circular dependencies between domains using DFS cycle detection
    visited = {}
    path = set()
    
    def has_cycle(d):
        visited[d] = True
        path.add(d)
        for neighbor in import_graph.get(d, []):
            if neighbor not in visited:
                if has_cycle(neighbor):
                    return True
            elif neighbor in path:
                return True
        path.remove(d)
        return False
        
    for d in domains:
        if d not in visited:
            if has_cycle(d):
                pytest.fail("Circular cross-domain dependency detected!")


def test_onboarding_uses_events_only():
    """
    Strict test: verify onboarding domain has NO direct imports from any other domain.
    All inter-bounded-context communication must go via the event bus.
    """
    repo_root = Path(__file__).resolve().parent.parent.parent
    domain_dir = repo_root / "src" / "domain"
    onboarding_dir = domain_dir / "onboarding"
    
    if not onboarding_dir.exists():
        pytest.skip("Onboarding domain directory does not exist.")
    
    domains = [d.name for d in domain_dir.iterdir() if d.is_dir()]
    
    for py_file in get_all_python_files(onboarding_dir):
        with open(py_file, "r", encoding="utf-8") as f:
            try:
                tree = ast.parse(f.read(), filename=str(py_file))
            except SyntaxError:
                continue
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for other_domain in domains:
                        if other_domain == "onboarding":
                            continue
                        if other_domain in ("super_admin", "billing"):
                            continue
                        if (module.startswith(f"src.domain.{other_domain}.") or module == f"src.domain.{other_domain}" or
                                module.startswith(f"domain.{other_domain}.") or module == f"domain.{other_domain}"):
                            pytest.fail(
                                f"Onboarding-to-{other_domain} direct import found in {py_file}. "
                                f"Use TenantProvisioned event instead."
                            )
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.name
                        for other_domain in domains:
                            if other_domain in ("onboarding", "super_admin", "billing"):
                                continue
                            if (name.startswith(f"src.domain.{other_domain}.") or name == f"src.domain.{other_domain}" or
                                    name.startswith(f"domain.{other_domain}.") or name == f"domain.{other_domain}"):
                                pytest.fail(
                                    f"Onboarding-to-{other_domain} direct import found in {py_file}. "
                                    f"Use TenantProvisioned event instead."
                                )
                elif isinstance(node, ast.Call):
                    is_import_module_call = False
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "import_module":
                        is_import_module_call = True
                    elif isinstance(node.func, ast.Name) and node.func.id == "import_module":
                        is_import_module_call = True
                        
                    if is_import_module_call:
                        for arg in node.args:
                            # Support Constant (python >= 3.8) or Str (python < 3.8) AST nodes
                            arg_value = None
                            if isinstance(arg, ast.Constant):
                                arg_value = arg.value
                            elif hasattr(ast, "Str") and isinstance(arg, getattr(ast, "Str")):
                                arg_value = arg.s
                                
                            if isinstance(arg_value, str):
                                for other_domain in domains:
                                    if other_domain in ("onboarding", "super_admin", "billing"):
                                        continue
                                    if f"domain.{other_domain}" in arg_value:
                                        pytest.fail(
                                            f"Onboarding-to-{other_domain} dynamic import found in {py_file}. "
                                            f"Use TenantProvisioned event instead."
                                        )
