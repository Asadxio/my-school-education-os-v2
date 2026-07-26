import httpx
import uuid
import sys
from sqlalchemy import create_engine, text

KEYCLOAK_URL = "http://localhost:8081"
DB_URL = "postgresql://core:corepassword@127.0.0.1:5433/core_db"
REALM = "my-school-os"
USERNAME = "secuser_loadtest"
PASSWORD = "testpass"

def get_admin_token():
    client = httpx.Client(timeout=30.0)
    resp = client.post(f"{KEYCLOAK_URL}/realms/master/protocol/openid-connect/token", data={
        "client_id": "admin-cli",
        "username": "admin",
        "password": "admin",
        "grant_type": "password"
    })
    if resp.status_code != 200:
        raise Exception(f"Failed to get master admin token: {resp.text}")
    return resp.json()["access_token"]

def setup_keycloak():
    print("Setting up Keycloak realm, client, roles and user...")
    admin_token = get_admin_token()
    headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
    client = httpx.Client(timeout=30.0)

    # 1. Create realm if not exists
    realm_resp = client.post(f"{KEYCLOAK_URL}/admin/realms", json={
        "realm": REALM,
        "enabled": True
    }, headers=headers)
    if realm_resp.status_code in [201, 409]:
        print("  Realm created or already exists")
    else:
        print(f"  Warning creating realm: {realm_resp.status_code} {realm_resp.text}")

    # 2. Create client if not exists
    client_resp = client.post(f"{KEYCLOAK_URL}/admin/realms/{REALM}/clients", json={
        "clientId": "web-app",
        "publicClient": True,
        "directAccessGrantsEnabled": True,
        "redirectUris": ["*"]
    }, headers=headers)
    if client_resp.status_code in [201, 409]:
        print("  Client created or already exists")
    else:
        print(f"  Warning creating client: {client_resp.status_code} {client_resp.text}")

    # 3. Create admin role if not exists
    role_resp = client.post(f"{KEYCLOAK_URL}/admin/realms/{REALM}/roles", json={
        "name": "Super Admin"
    }, headers=headers)
    if role_resp.status_code in [201, 409]:
        print("  Super Admin role created or already exists")
    else:
        role_resp_2 = client.post(f"{KEYCLOAK_URL}/admin/realms/{REALM}/roles", json={
            "name": "admin"
        }, headers=headers)
        print("  Fallback admin role status:", role_resp_2.status_code)

    # 4. Create performance test user
    user_resp = client.post(f"{KEYCLOAK_URL}/admin/realms/{REALM}/users", json={
        "username": USERNAME,
        "enabled": True,
        "credentials": [{"type": "password", "value": PASSWORD, "temporary": False}]
    }, headers=headers)
    
    if user_resp.status_code == 201:
        print(f"  Created user {USERNAME}")
    elif user_resp.status_code == 409:
        print(f"  User {USERNAME} already exists")
    else:
        raise Exception(f"Failed to create user: {user_resp.status_code} {user_resp.text}")

    # 5. Get user ID
    users_resp = client.get(f"{KEYCLOAK_URL}/admin/realms/{REALM}/users?username={USERNAME}", headers=headers)
    user_id = users_resp.json()[0]["id"]

    # 6. Map role (admin and Super Admin)
    # Get role IDs
    roles_to_assign = ["admin", "Super Admin"]
    assigned = []
    for role_name in roles_to_assign:
        r_resp = client.get(f"{KEYCLOAK_URL}/admin/realms/{REALM}/roles/{role_name}", headers=headers)
        if r_resp.status_code == 200:
            role = r_resp.json()
            assigned.append({"id": role["id"], "name": role["name"]})
    
    if assigned:
        map_resp = client.post(f"{KEYCLOAK_URL}/admin/realms/{REALM}/users/{user_id}/role-mappings/realm", json=assigned, headers=headers)
        print(f"  Role mapping status: {map_resp.status_code}")

    print("Keycloak setup successfully verified.")

def seed_database():
    print("Connecting to database and seeding test data...")
    engine = create_engine(DB_URL)
    with engine.begin() as conn:
        # Check and seed fiscal year
        fy_exists = conn.execute(text("SELECT id FROM finance_fiscal_years WHERE name='FY 2026'")).fetchone()
        if not fy_exists:
            fy_id = str(uuid.uuid4())
            conn.execute(text(
                "INSERT INTO finance_fiscal_years (id, tenant_id, name, start_date, end_date, is_active, is_closed) "
                "VALUES (:id, 'default', 'FY 2026', '2026-01-01', '2026-12-31', True, False)"
            ), {"id": fy_id})
            print(f"  Seeded Fiscal Year: {fy_id}")
        else:
            fy_id = fy_exists[0]
            print(f"  Fiscal Year already exists: {fy_id}")

        # Check and seed fiscal period
        fp_exists = conn.execute(text("SELECT id FROM finance_fiscal_periods WHERE fiscal_year_id=:fy_id"), {"fy_id": fy_id}).fetchone()
        if not fp_exists:
            fp_id = str(uuid.uuid4())
            conn.execute(text(
                "INSERT INTO finance_fiscal_periods (id, tenant_id, fiscal_year_id, name, period_number, start_date, end_date, status) "
                "VALUES (:id, 'default', :fy_id, 'Period 7', 7, '2026-07-01', '2026-07-31', 'OPEN')"
            ), {"id": fp_id, "fy_id": fy_id})
            print(f"  Seeded Fiscal Period: {fp_id}")
        else:
            fp_id = fp_exists[0]
            print(f"  Fiscal Period already exists: {fp_id}")

        # Seed Accounts (Debit and Credit)
        acc_debit_exists = conn.execute(text("SELECT id FROM finance_chart_of_accounts WHERE account_code='1001-CASH'")).fetchone()
        if not acc_debit_exists:
            debit_id = str(uuid.uuid4())
            conn.execute(text(
                "INSERT INTO finance_chart_of_accounts (id, tenant_id, account_code, name, account_type, account_nature, current_balance, is_active) "
                "VALUES (:id, 'default', '1001-CASH', 'Cash Account', 'ASSET', 'DEBIT', 100000.0, True)"
            ), {"id": debit_id})
            print(f"  Seeded Debit Account: {debit_id}")
        else:
            debit_id = acc_debit_exists[0]
            print(f"  Debit Account already exists: {debit_id}")

        acc_credit_exists = conn.execute(text("SELECT id FROM finance_chart_of_accounts WHERE account_code='4001-REV'")).fetchone()
        if not acc_credit_exists:
            credit_id = str(uuid.uuid4())
            conn.execute(text(
                "INSERT INTO finance_chart_of_accounts (id, tenant_id, account_code, name, account_type, account_nature, current_balance, is_active) "
                "VALUES (:id, 'default', '4001-REV', 'Revenue Account', 'INCOME', 'CREDIT', 0.0, True)"
            ), {"id": credit_id})
            print(f"  Seeded Credit Account: {credit_id}")
        else:
            credit_id = acc_credit_exists[0]
            print(f"  Credit Account already exists: {credit_id}")

        # Seed academics year, session, campus, class, section
        ay_exists = conn.execute(text("SELECT id FROM academics_years WHERE name='2026-2027'")).fetchone()
        if not ay_exists:
            ay_id = "ay_1"
            conn.execute(text(
                "INSERT INTO academics_years (id, tenant_id, name, start_date, end_date, is_active, created_at, updated_at) "
                "VALUES (:id, 'default', '2026-2027', '2026-06-01', '2027-05-31', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": ay_id})
            print(f"  Seeded Academic Year: {ay_id}")
        else:
            ay_id = ay_exists[0]

        as_exists = conn.execute(text("SELECT id FROM academics_sessions WHERE name='Morning'")).fetchone()
        if not as_exists:
            as_id = "session_1"
            conn.execute(text(
                "INSERT INTO academics_sessions (id, tenant_id, name, academic_year_id, start_date, end_date, created_at, updated_at) "
                "VALUES (:id, 'default', 'Morning', :ay_id, '2026-06-01', '2027-05-31', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": as_id, "ay_id": ay_id})
            print(f"  Seeded Academic Session: {as_id}")
        else:
            as_id = as_exists[0]

        camp_exists = conn.execute(text("SELECT id FROM academics_campuses WHERE name='Main Campus'")).fetchone()
        if not camp_exists:
            camp_id = "campus_1"
            conn.execute(text(
                "INSERT INTO academics_campuses (id, tenant_id, name, created_at, updated_at) "
                "VALUES (:id, 'default', 'Main Campus', '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": camp_id})
            print(f"  Seeded Campus: {camp_id}")
        else:
            camp_id = camp_exists[0]

        cls_exists = conn.execute(text("SELECT id FROM academics_classes WHERE name='Grade 10'")).fetchone()
        if not cls_exists:
            cls_id = "class_1"
            conn.execute(text(
                "INSERT INTO academics_classes (id, tenant_id, name) "
                "VALUES (:id, 'default', 'Grade 10')"
            ), {"id": cls_id})
            print(f"  Seeded Class: {cls_id}")
        else:
            cls_id = cls_exists[0]

        sec_exists = conn.execute(text("SELECT id FROM academics_sections WHERE name='Section A'")).fetchone()
        if not sec_exists:
            sec_id = "section_1"
            conn.execute(text(
                "INSERT INTO academics_sections (id, tenant_id, name) "
                "VALUES (:id, 'default', 'Section A')"
            ), {"id": sec_id})
            print(f"  Seeded Section: {sec_id}")
        else:
            sec_id = sec_exists[0]

        # Seed student domain academic tables (academic_years, academic_sessions, campuses, academic_classes, academic_sections)
        y_exists = conn.execute(text("SELECT id FROM academic_years WHERE id='ay_1'")).fetchone()
        if not y_exists:
            conn.execute(text(
                "INSERT INTO academic_years (id, tenant_id, start_date, end_date, is_active, version, created_at, updated_at) "
                "VALUES ('ay_1', 'default', '2026-06-01 00:00:00', '2027-05-31 00:00:00', True, 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ))
            print("  Seeded student domain academic year: ay_1")

        s_exists = conn.execute(text("SELECT id FROM academic_sessions WHERE id='session_1'")).fetchone()
        if not s_exists:
            conn.execute(text(
                "INSERT INTO academic_sessions (id, tenant_id, academic_year_id, name, version, created_at, updated_at) "
                "VALUES ('session_1', 'default', 'ay_1', 'Morning', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ))
            print("  Seeded student domain session: session_1")

        c_exists = conn.execute(text("SELECT id FROM campuses WHERE id='campus_1'")).fetchone()
        if not c_exists:
            conn.execute(text(
                "INSERT INTO campuses (id, tenant_id, name, code, version, created_at, updated_at) "
                "VALUES ('campus_1', 'default', 'Main Campus', 'MC', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ))
            print("  Seeded student domain campus: campus_1")

        cl_exists = conn.execute(text("SELECT id FROM academic_classes WHERE id='class_1'")).fetchone()
        if not cl_exists:
            conn.execute(text(
                "INSERT INTO academic_classes (id, tenant_id, campus_id, session_id, name, capacity, version, created_at, updated_at) "
                "VALUES ('class_1', 'default', 'campus_1', 'session_1', 'Grade 10', 40, 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ))
            print("  Seeded student domain class: class_1")

        sc_exists = conn.execute(text("SELECT id FROM academic_sections WHERE id='section_1'")).fetchone()
        if not sc_exists:
            conn.execute(text(
                "INSERT INTO academic_sections (id, tenant_id, class_id, name, version, created_at, updated_at) "
                "VALUES ('section_1', 'default', 'class_1', 'Section A', 1, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ))
            print("  Seeded student domain section: section_1")

        # Seed library book catalog
        book_exists = conn.execute(text("SELECT id FROM library_books WHERE isbn='978-0131103627'")).fetchone()
        if not book_exists:
            book_id = str(uuid.uuid4())
            conn.execute(text(
                "INSERT INTO library_books (id, tenant_id, campus_id, title, author, category, isbn, language, donation_flag) "
                "VALUES (:id, 'default', 'campus_1', 'The C Programming Language', 'Ritchie', 'Computer Science', '978-0131103627', 'English', False)"
            ), {"id": book_id})
            print(f"  Seeded Library Book: {book_id}")
        else:
            print("  Library Book already exists")

        # Seed inventory vendor
        vendor_exists = conn.execute(text("SELECT id FROM inventory_vendors WHERE name='Acme Supplies'")).fetchone()
        if not vendor_exists:
            vendor_id = str(uuid.uuid4())
            conn.execute(text(
                "INSERT INTO inventory_vendors (id, tenant_id, vendor_code, name, email, phone, is_active, blacklisted, payment_terms_days, rating, created_at, updated_at) "
                "VALUES (:id, 'default', 'VEND-ACME', 'Acme Supplies', 'acme@supplies.local', '123-456-7890', True, False, 30, 5.0, '2026-07-25 00:00:00', '2026-07-25 00:00:00')"
            ), {"id": vendor_id})
            print(f"  Seeded Inventory Vendor: {vendor_id}")
        else:
            print("  Inventory Vendor already exists")

    print("Database seeding successfully verified.")

if __name__ == "__main__":
    try:
        setup_keycloak()
        seed_database()
        print("Setup complete. Environment ready for Locust load testing.")
    except Exception as e:
        print(f"Error during setup: {e}")
        sys.exit(1)
