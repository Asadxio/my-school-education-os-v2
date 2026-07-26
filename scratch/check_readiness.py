import urllib.request
import urllib.error

try:
    resp = urllib.request.urlopen('http://localhost:8000/readiness')
    print("STATUS:", resp.status)
    print("BODY:", resp.read())
except urllib.error.HTTPError as e:
    print("ERROR STATUS:", e.code)
    print("ERROR BODY:", e.read().decode())
