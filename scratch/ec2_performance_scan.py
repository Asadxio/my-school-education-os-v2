import subprocess

cmd = """export HOME=/home/ubuntu && cd /home/ubuntu/my-school-education-os
echo "=== DOCKER CONTAINERS STATUS ==="
docker ps --format "table {{.Names}}\t{{.Status}}"

echo ""
echo "=== API LATENCY & HEALTH CHECKS ==="
for s in academics admissions attendance crm finance hr library; do
  res=$(curl -s -w "\\n%{http_code}\\n%{time_total}" http://localhost:8082/api/v1/$s/health)
  echo "Service: $s -> $res"
done

echo ""
echo "=== FRONTEND LATENCY CHECK ==="
curl -s -w "Frontend HTTP: %{http_code} Time: %{time_total}s\n" http://localhost:3001
"""

res = subprocess.run(
    ["python", "scratch/run_ssm.py", cmd],
    capture_output=True,
    text=True
)

print(res.stdout)
