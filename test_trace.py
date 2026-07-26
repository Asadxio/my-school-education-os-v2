import urllib.request
import json
req = urllib.request.Request('http://localhost:80/api/v1/crm/leads', 
    data=json.dumps({'first_name':'Trace','last_name':'Tester','email':'t@ex.com','source':'web'}).encode('utf-8'),
    headers={'Content-Type':'application/json'},
    method='POST')
try:
    print(urllib.request.urlopen(req).read().decode('utf-8'))
except Exception as e:
    print(e)
