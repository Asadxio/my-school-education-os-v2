import os
import sys
import logging

logging.basicConfig(level=logging.INFO)

def load_env_manually():
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line and not line.strip().startswith("#"):
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

from src.domain.integrations.infrastructure.adapters import TwilioWhatsAppAdapter
from src.domain.integrations.application.services import CircuitBreaker

def test_whatsapp():
    load_env_manually()
    
    print("Testing Live Twilio WhatsApp Sandbox Dispatch...")
    cb = CircuitBreaker(failure_threshold=3, cooldown_seconds=60)
    adapter = TwilioWhatsAppAdapter(config={}, breaker=cb)
    
    recipient = "+919206786768"
    try:
        res = adapter.send_whatsapp(recipient, "Your My School OS WhatsApp Sandbox integration is working perfectly!")
        print(f"WhatsApp send result: {res}")
        return res
    except Exception as e:
        print(f"WhatsApp send failed: {e}")
        return False

if __name__ == "__main__":
    ok = test_whatsapp()
    print("WhatsApp verification outcome:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
