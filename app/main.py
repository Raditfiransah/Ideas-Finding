from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logging import setup_logging
from app.api.routers import health, sessions, agents, ideas, history
from app.api.websocket.handler import ws_router
from loguru import logger

# Initialize Logger
setup_logging()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG,
    openapi_url=f"{settings.API_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(health.router, prefix=settings.API_PREFIX)
app.include_router(sessions.router, prefix=settings.API_PREFIX)
app.include_router(agents.router, prefix=settings.API_PREFIX)
app.include_router(ideas.router, prefix=settings.API_PREFIX)
app.include_router(history.router, prefix=settings.API_PREFIX)
app.include_router(ws_router)

@app.on_event("startup")
async def startup_event():
    logger.info("Starting AI Deliberation Engine backend services...")
    from app.db.base import Base
    from app.db.session import engine
    import app.db.models.session  # Register models on Base
    
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables verified and created successfully.")
    except Exception as e:
        logger.error(f"Error creating database tables on startup: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Stopping AI Deliberation Engine backend services...")
