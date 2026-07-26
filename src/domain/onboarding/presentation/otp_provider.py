import abc
import logging

logger = logging.getLogger(__name__)

class IOTPProvider(abc.ABC):
    @abc.abstractmethod
    async def send_otp(self, phone: str, code: str) -> bool:
        """Send OTP code to a phone number. Returns True if successful."""
        pass

class ConsoleOTPProvider(IOTPProvider):
    async def send_otp(self, phone: str, code: str) -> bool:
        logger.info(f"[OTP SERVICE] Sending OTP {code} to phone {phone}")
        print(f"[OTP SERVICE] Sending OTP {code} to phone {phone}")
        return True
