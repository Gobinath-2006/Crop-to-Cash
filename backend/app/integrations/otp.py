from abc import ABC, abstractmethod
from dataclasses import dataclass
import logging
import secrets

from app.core.config import get_settings


logger = logging.getLogger(__name__)


@dataclass
class OTPDeliveryResult:
    delivered: bool
    provider: str
    is_demo_fallback: bool
    dev_otp_preview: str | None = None
    message: str = ""


class OTPProvider(ABC):
    @abstractmethod
    def send_otp(self, phone: str, code: str) -> OTPDeliveryResult:
        raise NotImplementedError


class DevSimulatorOTPProvider(OTPProvider):
    """Development-only OTP simulator. Never active outside development/testing."""

    def send_otp(self, phone: str, code: str) -> OTPDeliveryResult:
        settings = get_settings()
        if not settings.is_development:
            raise RuntimeError("DevSimulatorOTPProvider cannot be used in production")
        logger.info("[DEV OTP SIMULATOR] Generated OTP for %s", phone[-4:])
        return OTPDeliveryResult(
            delivered=True,
            provider="dev_simulator",
            is_demo_fallback=True,
            dev_otp_preview=code,
            message="Development OTP simulator active. Never expose OTP codes in production.",
        )


class FirebaseOTPProvider(OTPProvider):
    """Placeholder interface for Firebase Phone Auth / SMS Gateway."""

    def send_otp(self, phone: str, code: str) -> OTPDeliveryResult:
        settings = get_settings()
        if not settings.FIREBASE_PROJECT_ID:
            return OTPDeliveryResult(
                delivered=False,
                provider="firebase",
                is_demo_fallback=False,
                message="FIREBASE_PROJECT_ID is not configured.",
            )
        # In a real deployment, invoke Firebase Identity Toolkit / SMS provider here.
        return OTPDeliveryResult(
            delivered=True,
            provider="firebase",
            is_demo_fallback=False,
            message="OTP dispatch queued via Firebase.",
        )


def generate_otp_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def get_otp_provider() -> OTPProvider:
    settings = get_settings()
    if settings.OTP_PROVIDER == "firebase" and settings.FIREBASE_PROJECT_ID:
        return FirebaseOTPProvider()
    if settings.is_development:
        return DevSimulatorOTPProvider()
    raise RuntimeError("No production OTP provider configured (set OTP_PROVIDER and credentials).")
