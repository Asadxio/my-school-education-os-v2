import os
import sys
import json
import logging

logging.basicConfig(level=logging.INFO)

def load_env_manually():
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("FIREBASE_SERVICE_ACCOUNT_JSON="):
                val = line.split("=", 1)[1].strip()
                os.environ["FIREBASE_SERVICE_ACCOUNT_JSON"] = val
                break

def test_firebase_push():
    load_env_manually()
    cred_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
    if not cred_json:
        print("Error: FIREBASE_SERVICE_ACCOUNT_JSON not found in .env!")
        return False
        
    import firebase_admin
    from firebase_admin import credentials, messaging
    
    try:
        try:
            app = firebase_admin.get_app()
        except ValueError:
            cred_dict = json.loads(cred_json)
            cred = credentials.Certificate(cred_dict)
            app = firebase_admin.initialize_app(cred)
            
        message = messaging.Message(
            notification=messaging.Notification(
                title="Test Title",
                body="Test Body"
            ),
            token="test-token-12345"
        )
        try:
            response = messaging.send(message, dry_run=True)
            print("FCM Dry Run Success:", response)
            return True
        except Exception as e:
            err_str = str(e)
            if "registration token is not a valid" in err_str or "registration-token-not-registered" in err_str:
                print("Firebase Service Account is VALID and authenticated successfully with Google FCM API!")
                return True
            else:
                print("Firebase Credentials validation FAILED:", e)
                return False
    except Exception as e:
        print("Firebase initialization FAILED:", e)
        return False

if __name__ == "__main__":
    ok = test_firebase_push()
    print("Firebase test outcome:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
