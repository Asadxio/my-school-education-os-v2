# Enterprise API Reference

**Gateway URL**: `http://52.66.214.67:8082`  
**Swagger UI**: Available at `/docs` in staging environment.  

---

## Service Endpoints

| Domain | Health Check Endpoint | Base Router Path |
| :--- | :--- | :--- |
| **Academics** | `GET /api/v1/academics/health` | `/api/v1/academics` |
| **Admissions** | `GET /api/v1/admissions/health` | `/api/v1/admissions` |
| **Attendance** | `GET /api/v1/attendance/health` | `/api/v1/attendance` |
| **CRM** | `GET /api/v1/crm/health` | `/api/v1/crm` |
| **Finance** | `GET /api/v1/finance/health` | `/api/v1/finance` |
| **HR & Payroll** | `GET /api/v1/hr/health` | `/api/v1/hr` |
| **Library** | `GET /api/v1/library/health` | `/api/v1/library` |

---

## Required Request Headers

```http
Authorization: Bearer <JWT_ACCESS_TOKEN>
X-Tenant-ID: <TENANT_UUID>
Content-Type: application/json
```
