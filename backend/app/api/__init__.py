"""
API package initialiser.

Re-exports the top-level ``api_router`` for inclusion in the FastAPI
application factory.
"""

from app.api.routers import api_router

__all__ = ["api_router"]
