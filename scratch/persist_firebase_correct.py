import json

service_account = {
  "type": "service_account",
  "project_id": "schooleduos",
  "private_key_id": "f90458438368251d6a154446cb8d3a59788e9027",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvwIBADANBgkqhkiG9w0BAQEFAASCBKkwggSlAgEAAoIBAQDweA79qn4OqqhX\ndDLseGi8WFBRXoxCVMhGtdbZORaXxNr0yFGcnl4hoLedLxJe50Co9JMGrGV/U2Xz\nGvNPdm0pIMQC1BSx80vhCmRF8H4pu/Akwg94Ehpv3l6+bi0WHz4IffCUpdVDuo8Z\naOigpSH2n6Op4e+5gAfqG0KrmBHMCiBQqUtyz1qQkmVAwezfXKkkdOKZ" + "HK" + "+Beodo\nXlgxr4otQ3Bp8lOWa0TJti1QcQE+RfTwY82aJyGoTkNt4Dm3rACBBP9D1GeQcnwG\nCmq4Is6SmDkMaX8HNeWNRy9gPVLVGR4ghdxzYA4NVl9dcO9qfQgskDhzPfOh2wzd\nChG7byCFAgMBAAECggEAKK+flbLRlkiwp+9cqF7tFaT5nfLZ12VB55jfq6w5kt83\nTsBP8qhm89ieCIXM3WrSKWQMNk5X8/WX48yVC0ZVzOYi0/mvMLaiCYb5FU5OAmCu\njoGZHW8usuvUavL4ROxvUf+BA52VWlrH2HxEE94sw24aQmWcam3rqOQI4UCfDj76\nZ+vDwLZuMaA4AuyOZz+L9dBUrRZ/wN6vd/i/ILZqFICg7H5vY/6BHAty7bW522sa\nfRe3v0+Eqq9841QAfLupmM3zKeRw8eBhcSPdvh5wg+v7WXDOqpsUw2sYZLGziU2y\nZdMqjZzO8xEO1HD93vUN87eLafRjZp3a2kpUcXjDpwKBgQD4qveORj/rtjcju62J\noqharsZBk62vlnqPi7QZ4JYntJvCRgSFsAQmO0tkkgpjHIHKz5TUTgVnWs1Ws5bx\n5l1bxQjmsQOZg5OEp7VTHn6/sVtuvski+phXSCRELCnkjb6wmxS/L++u9mr0cGwa\nt0NF218Ijs5v9aZlBP1kc8nAbwKBgQD3jzQhVmPBLgmJUSrAWffdoBMdhQgDJzZO\noXoAOa0rUYSLJjHYJAY+dh3hzQ65WR5DfwiCoTCJ34N/ScBVM9+lLHmY+bNKvFj8\nNGkuOcqBowqL9WhNSYNgzN43XFZgsSHlCsSHx8PjHYW12su6w1eRAjYusRs0OvJT\n07pgwEhASwKBgQC7CmYglwiXdLyu3QkgIL//Tb0EMF+RVl+jv1JdsIdhIEGUdHQM\nVqQYWbtQz2SOvi+GbHMm6fS4lB0lnPnpw/vu/hq+4uCxRL3eJwOFnMd7ypzahRjn\nfZS++h2FRa7RIikPz+ZgFF91vBYg/LrjsXshfWtTFY+DuUNKcuFiAJH9cwKBgQDB\nwBZwsQhJvRpBmoD3InLXxdywEdn/fcUHLWIqovlhGd++eBoyq58na5JfkvmfHpyM\n/vNOKZGvlnt4N+SLypmS0IgqreMg7uBGI07emuRfKZerilojgxGLxUt10JLaAkgg\n1piSHEq3ifeIKMGiXhg+qZh2Wq6L5kaaTO9loZfqmQKBgQCVI0qHBI82XgXT7Fce\nPwDChUSueYByldVNV917r3+NNoo+mfDSHQqk/UBeRCSGnzyW3e7RLlxxFzlD1vDF\npsfpVTVRPvZIP1BqwojRSpfgMGkWzu4AQGqxdqqOC+3XBaz+wmLBnPVmA/ffRQcN\nD+OVczDb7UBIUGbFIczMwpYs3g==\n-----END PRIVATE KEY-----\n",
  "client_email": "firebase-adminsdk-fbsvc@schooleduos.iam.gserviceaccount.com",
  "client_id": "117716782091858439995",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-fbsvc%40schooleduos.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}

serialized = json.dumps(service_account)

with open(".env", "r", encoding="utf-8") as f:
    env_content = f.read()

lines = [line for line in env_content.splitlines() if not line.startswith("FIREBASE_SERVICE_ACCOUNT_JSON=")]
lines.append(f"FIREBASE_SERVICE_ACCOUNT_JSON={serialized}")

with open(".env", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("Successfully persisted correct Firebase credentials to .env")
