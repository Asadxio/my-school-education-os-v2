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
    print("Loading service account JSON from .env...")
    load_env_manually()
    
    cred_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
    if not cred_json:
        print("Error: FIREBASE_SERVICE_ACCOUNT_JSON not found in .env!")
        return False
        
    print("Initializing Firebase Admin SDK...")
    import firebase_admin
    from firebase_admin import credentials, messaging
    
    try:
        # If already initialized, get app
        try:
            app = firebase_admin.get_app()
        except ValueError:
            # Initialize with service account credentials
            cred_dict = json.loads(cred_json)
            # Verify private key structure
            print("Private Key starts with:", cred_dict["private_key"][:40])
            print("Private Key length:", len(cred_dict["private_key"]))
            
            cred = credentials.Certificate(cred_dict)
            app = firebase_admin.initialize_app(cred)
            
        print("Firebase Admin SDK initialized successfully!")
        
        # Try to send a dry-run message
        message = messaging.Message(
            notification=messaging.Notification(
                title="Test Title",
                body="Test Body"
            ),
            token="test-token-12345" # Dummy token
        )
        try:
            response = messaging.send(message, dry_run=True)
            print("FCM Dry Run Success:", response)
            return True
        except Exception as e:
            err_str = str(e)
            print("FCM Dry Run exception:", err_str)
            # If it fails with invalid token but authentication succeeded, it's a success for auth!
            if "registration-token-not-registered" in err_str or "invalid-argument" in err_str:
                print("Firebase Service Account is VALID! (FCM rejected dummy token as expected)")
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
