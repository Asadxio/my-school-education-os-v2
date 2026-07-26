import random
import uuid
from locust import HttpUser, task, between

class SchoolUser(HttpUser):
    # Simulated user think time between tasks (1 to 3 seconds)
    wait_time = between(1, 3)
    
    # Store token and headers
    token = None
    auth_headers = {}
    
    # Hardcoded test identifiers seeded in setup_load_test.py
    FISCAL_PERIOD_ID = "5a0e09c7-6996-4187-8188-dc024c032343"
    DEBIT_ACCOUNT_ID = "4a6a7c96-0711-42ad-b433-f9b8b9b3d671"
    CREDIT_ACCOUNT_ID = "bfda3b97-d9ca-4be8-8ee9-e4aa6aa1438e"
    
    ACADEMIC_YEAR_ID = "ay_1"
    SESSION_ID = "session_1"
    CAMPUS_ID = "campus_1"
    CLASS_ID = "class_1"
    SECTION_ID = "section_1"

    def on_start(self):
        """Executed when a simulated user starts, gets JWT token from Keycloak."""
        self.authenticate()

    def authenticate(self):
        """Authenticates with Keycloak to fetch JWT and configure auth headers."""
        payload = {
            "client_id": "web-app",
            "username": "secuser_loadtest",
            "password": "testpass",
            "grant_type": "password"
        }
        response = self.client.post(
            "http://localhost:8081/realms/my-school-os/protocol/openid-connect/token",
            data=payload,
            name="Keycloak JWT Authentication"
        )
        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.auth_headers = {
                "Authorization": f"Bearer {self.token}",
                "x-tenant-id": "default",
                "Content-Type": "application/json"
            }
        else:
            print(f"Authentication failed: {response.status_code} {response.text}")

    @task(3)
    def dashboard_flow(self):
        """Dashboard Flow - lists dashboards and gets widget configurations."""
        if not self.token:
            return
        
        response = self.client.get(
            "/intelligence/v1/dashboards",
            headers=self.auth_headers,
            name="GET /intelligence/v1/dashboards"
        )
        if response.status_code == 200:
            dashboards = response.json()
            if dashboards:
                # Get details for first dashboard to retrieve widgets
                db_id = dashboards[0]["id"]
                self.client.get(
                    f"/intelligence/v1/dashboards/{db_id}",
                    headers=self.auth_headers,
                    name="GET /intelligence/v1/dashboards/{id}"
                )

    @task(4)
    def attendance_flow(self):
        """Attendance Flow - list attendance records and mark a new attendance record."""
        if not self.token:
            return

        # 1. List records
        self.client.get(
            f"/api/v1/attendance/records?date_from=2026-06-01&date_to=2026-07-31&campus_id={self.CAMPUS_ID}",
            headers=self.auth_headers,
            name="GET /api/v1/attendance/records"
        )

        # 2. Mark attendance
        payload = {
            "person_id": f"STUDENT-LOCUST-{random.randint(1, 10000)}",
            "person_type": "STUDENT",
            "date": "2026-07-25",
            "status": "PRESENT",
            "attendance_type": "DAILY",
            "remarks": "Marked by Locust load test runner",
            "arrival_time": "09:00:00",
            "departure_time": "15:00:00",
            "academic_year_id": self.ACADEMIC_YEAR_ID,
            "session_id": self.SESSION_ID,
            "campus_id": self.CAMPUS_ID,
            "class_id": self.CLASS_ID,
            "section_id": self.SECTION_ID
        }
        self.client.post(
            "/api/v1/attendance/records",
            json=payload,
            headers=self.auth_headers,
            name="POST /api/v1/attendance/records"
        )

    @task(3)
    def fee_flow(self):
        """Fee Flow - list fee plans and AR invoices."""
        if not self.token:
            return

        self.client.get(
            "/api/v1/finance/feeplans",
            headers=self.auth_headers,
            name="GET /api/v1/finance/feeplans"
        )
        
        self.client.get(
            "/finance/v2/ar/invoices",
            headers=self.auth_headers,
            name="GET /finance/v2/ar/invoices"
        )

    @task(2)
    def examination_flow(self):
        """Examination Flow - retrieves academics session details."""
        if not self.token:
            return

        self.client.get(
            "/api/v1/academics/academicsessions",
            headers=self.auth_headers,
            name="GET /api/v1/academics/academicsessions"
        )

    @task(2)
    def finance_flow(self):
        """Finance Flow - list accounts and submit a balanced journal entry."""
        if not self.token:
            return

        # 1. Get Accounts
        self.client.get(
            "/finance/v2/accounts",
            headers=self.auth_headers,
            name="GET /finance/v2/accounts"
        )

        # 2. Submit Balanced Journal Entry
        payload = {
            "entry_number": f"JN-LOCUST-{str(uuid.uuid4())[:8]}",
            "entry_date": "2026-07-25",
            "description": "Locust automated performance test entry",
            "fiscal_period_id": self.FISCAL_PERIOD_ID,
            "lines": [
                {
                    "account_id": self.DEBIT_ACCOUNT_ID,
                    "debit_amount": 150.0,
                    "credit_amount": 0.0,
                    "description": "Locust test debit line"
                },
                {
                    "account_id": self.CREDIT_ACCOUNT_ID,
                    "debit_amount": 0.0,
                    "credit_amount": 150.0,
                    "description": "Locust test credit line"
                }
            ]
        }
        self.client.post(
            "/finance/v2/journals",
            json=payload,
            headers=self.auth_headers,
            name="POST /finance/v2/journals"
        )

    @task(4)
    def library_flow(self):
        """Library Flow - search books catalog."""
        if not self.token:
            return

        self.client.get(
            f"/api/v1/library/search?q=C&campus_id={self.CAMPUS_ID}",
            headers=self.auth_headers,
            name="GET /api/v1/library/search"
        )

    @task(3)
    def inventory_flow(self):
        """Inventory Flow - list vendors and stores."""
        if not self.token:
            return

        self.client.get(
            "/inventory/vendors",
            headers=self.auth_headers,
            name="GET /inventory/vendors"
        )
        
        self.client.get(
            "/inventory/stores",
            headers=self.auth_headers,
            name="GET /inventory/stores"
        )

    @task(3)
    def ai_dashboard_flow(self):
        """AI Dashboard Flow - submit query and review recommendations."""
        if not self.token:
            return

        # 1. Submit AI Assistant query
        payload = {
            "user_id": "secuser_loadtest",
            "query_text": f"Generate optimization recommendations for class_id {self.CLASS_ID}",
            "user_role": "teacher"
        }
        self.client.post(
            "/intelligence/v1/ai/queries",
            json=payload,
            headers=self.auth_headers,
            name="POST /intelligence/v1/ai/queries"
        )

        # 2. Get recommendations
        self.client.get(
            "/intelligence/v1/recommendations",
            headers=self.auth_headers,
            name="GET /intelligence/v1/recommendations"
        )
