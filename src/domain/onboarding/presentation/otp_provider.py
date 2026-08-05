import abc
import os
import logging

logger = logging.getLogger(__name__)


class IOTPProvider(abc.ABC):
    @abc.abstractmethod
    async def send_otp(self, phone: str, code: str) -> bool:
        """Send OTP code to a phone number. Returns True if successful."""
        pass


class ConsoleOTPProvider(IOTPProvider):
    """Fallback provider — logs OTP to console when Twilio credentials are absent (dev/test)."""

    async def send_otp(self, phone: str, code: str) -> bool:
        logger.info(f"[OTP SERVICE] Sending OTP {code} to phone {phone}")
        return True


class TwilioOTPProvider(IOTPProvider):
    """Production OTP provider — sends real SMS via Twilio Verify or Messaging API."""

    def __init__(self):
        self.account_sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
        self.auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "")
        self.from_number = os.environ.get("TWILIO_FROM_NUMBER", "")
        self.verify_service_sid = os.environ.get("TWILIO_VERIFY_SERVICE_SID", "")

    async def send_otp(self, phone: str, code: str) -> bool:
        if not self.account_sid or not self.auth_token:
            logger.warning("[TwilioOTP] Credentials not configured — falling back to console log.")
            logger.info(f"[OTP SERVICE] Sending OTP {code} to phone {phone}")
            return True

        try:
            from twilio.rest import Client  # type: ignore

            client = Client(self.account_sid, self.auth_token)

            if self.verify_service_sid:
                # Use Twilio Verify API (preferred — handles retry & throttling)
                verification = client.verify \
                    .v2 \
                    .services(self.verify_service_sid) \
                    .verifications \
                    .create(to=phone, channel="sms")
                logger.info(f"[TwilioOTP] Verify API status: {verification.status} for {phone}")
                return verification.status in ("pending", "approved")
            else:
                # Fallback: send OTP via plain SMS
                message = client.messages.create(
                    body=f"Your verification code is: {code}. Valid for 10 minutes.",
                    from_=self.from_number,
                    to=phone,
                )
                logger.info(f"[TwilioOTP] SMS sent SID={message.sid} to {phone}")
                return message.status not in ("failed", "undelivered")

        except Exception as exc:
            logger.error(f"[TwilioOTP] Failed to send OTP to {phone}: {exc}")
            return False


def get_otp_provider() -> IOTPProvider:
    """Factory — returns TwilioOTPProvider in production, ConsoleOTPProvider in test/dev."""
    if os.environ.get("TESTING") == "1":
        return ConsoleOTPProvider()
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
    if account_sid and not account_sid.startswith("AC_placeholder"):
        return TwilioOTPProvider()
    return ConsoleOTPProvider()
