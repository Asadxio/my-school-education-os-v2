import os
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_firebase_push():
    print("Initializing Firebase Admin SDK...")
    import firebase_admin
    from firebase_admin import credentials, messaging
    
    try:
        # If already initialized, get app
        try:
            app = firebase_admin.get_app()
        except ValueError:
            # Try to initialize with default credentials
            app = firebase_admin.initialize_app()
            
        print("Firebase Admin SDK initialized successfully!")
        
        # Try to send a dry-run message to verify credentials and project setup
        message = messaging.Message(
            notification=messaging.Notification(
                title="Test Title",
                body="Test Body"
            ),
            token="test-token-12345" # Dummy token
        )
        # Send dry run to validate the message/credentials with FCM without actually delivering
        try:
            response = messaging.send(message, dry_run=True)
            print("FCM Dry Run Success:", response)
            return True
        except Exception as e:
            # If it fails with invalid token but authentication succeeded, it's a success for auth!
            err_str = str(e)
            print("FCM Dry Run exception:", err_str)
            if "registration-token-not-registered" in err_str or "invalid-argument" in err_str:
                print("Firebase Credentials are VALID! (FCM rejected dummy token as expected)")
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
