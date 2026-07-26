import requests

print("1. Login as admin")
r = requests.post("http://localhost:80/api/v1/auth/login", json={"username": "admin", "password": "adminpassword"})
if r.status_code != 200:
    print("Login failed!", r.text)
    exit(1)
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print("Got token")

print("\n2. Admit Student")
r = requests.post("http://localhost:80/api/v1/admissions/students", json={
    "first_name": "John",
    "last_name": "Doe",
    "program": "Computer Science"
}, headers=headers)
if r.status_code != 200:
    print("Admit failed!", r.text)
    exit(1)
student = r.json()
student_id = student["id"]
print("Admitted student:", student)

print("\n3. Get Student")
r = requests.get(f"http://localhost:80/api/v1/admissions/students/{student_id}", headers=headers)
print("Got student:", r.json())

print("\n4. List Students")
r = requests.get("http://localhost:80/api/v1/admissions/students", headers=headers)
print("List of students:", r.json())

print("\n5. Update Student")
r = requests.put(f"http://localhost:80/api/v1/admissions/students/{student_id}", json={
    "first_name": "John Updated",
    "last_name": "Doe",
    "program": "Computer Science"
}, headers=headers)
print("Updated student:", r.json())

print("\n6. Delete Student")
r = requests.delete(f"http://localhost:80/api/v1/admissions/students/{student_id}", headers=headers)
print("Deleted student:", r.json())

print("\n7. Get Student (should be 404)")
r = requests.get(f"http://localhost:80/api/v1/admissions/students/{student_id}", headers=headers)
print("Get student after delete:", r.status_code, r.text)
