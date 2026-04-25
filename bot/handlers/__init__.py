from aiogram import Router

from .start import router as start_router
from .onboarding import router as onboarding_router
from .main_menu import router as main_menu_router
from .scanner import router as scanner_router
from .features import router as features_router
from .settings_handler import router as settings_router
from .admin import router as admin_router
from .errors import router as errors_router


def get_all_routers() -> list[Router]:
    return [
        errors_router,      # Must be first — catches exceptions from all other routers
        start_router,
        onboarding_router,
        main_menu_router,
        scanner_router,
        features_router,
        settings_router,
        admin_router,
    ]

__all__ = ["get_all_routers"]
