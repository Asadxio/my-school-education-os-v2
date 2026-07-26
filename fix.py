import sys
c = open('docker-compose.yml', 'r').read()
c = c.replace('--workers`n      - "4"`n      - --host', '--workers\n      - "4"\n      - --host')
open('docker-compose.yml', 'w').write(c)
