from .bridge import router as bridge_router
from .admin import router as admin_router

__all__ = [
    "bridge_router",
    "admin_router",
]