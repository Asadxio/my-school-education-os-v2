import urllib.request
import ssl
import sys

# Disable certificate verification for self-signed certificates
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = "https://localhost/api/v1/admissions/"
print(f"Triggering 40 rapid requests to {url}...")

status_codes = []
for i in range(40):
    try:
        with urllib.request.urlopen(url, context=ctx, timeout=2) as res:
            status_codes.append(res.status)
    except urllib.error.HTTPError as e:
        status_codes.append(e.code)
    except Exception as e:
        status_codes.append(str(e))

success_count = status_codes.count(404) # admissions root returns 404 which is normal for API check
rate_limited_count = status_codes.count(503)

print("Results:")
print(f"  Total Requests: {len(status_codes)}")
print(f"  Admissions Responses (404): {success_count}")
print(f"  Rate Limited (503): {rate_limited_count}")
print(f"  Other outcomes: {len(status_codes) - success_count - rate_limited_count}")

if rate_limited_count > 0:
    print("VERDICT: PASS (Rate limiting is working!)")
    sys.exit(0)
else:
    print("VERDICT: FAIL (No rate limiting occurred!)")
    sys.exit(1)
