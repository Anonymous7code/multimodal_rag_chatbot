"""
API v1 router initialization
"""
from fastapi import APIRouter

from .endpoints import chat, documents, health

router = APIRouter(prefix="/api/v1")

# Include all endpoint routers
router.include_router(health.router)
router.include_router(chat.router)
router.include_router(documents.router)
