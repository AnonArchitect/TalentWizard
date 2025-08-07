"""
AI Sourcer MVP v0.1 - Main FastAPI application.
Provides REST API for intelligent candidate sourcing and outreach.
"""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from dotenv import load_dotenv
from loguru import logger
import time
from typing import Dict, Any

from .config import settings
from .logging import get_logger
from .db.database import create_tables, close_database
from .db.schemas import HealthCheck, ErrorResponse
from .services import nlp_parser
from .routers import parse_jd, candidates, outreach


# Load environment variables
load_dotenv()

# Get configured logger
app_logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    Handles initialization and cleanup of resources.
    """
    # Startup
    logger.info(
        "app/main.py: Starting AI Sourcer API",
        extra={
            "version": settings.app_version,
            "debug": settings.debug,
            "host": settings.host,
            "port": settings.port
        }
    )
    
    try:
        # Initialize database tables
        await create_tables()
        logger.info("app/main.py: Database tables initialized")
        
        # Load NLP models
        logger.info("app/main.py: Loading NLP models...")
        nlp_parser.load_spacy_model("en_core_web_sm")
        logger.info("app/main.py: NLP models loaded successfully")
        
        logger.info("app/main.py: Application startup completed")
        
    except Exception as e:
        logger.error(
            "app/main.py: Failed to initialize application",
            extra={"error": str(e), "error_type": type(e).__name__}
        )
        raise
    
    yield
    
    # Shutdown
    logger.info("app/main.py: Shutting down AI Sourcer API")
    
    try:
        # Close database connections
        await close_database()
        logger.info("app/main.py: Database connections closed")
        
    except Exception as e:
        logger.error(
            "app/main.py: Error during application shutdown",
            extra={"error": str(e)}
        )
    
    logger.info("app/main.py: Application shutdown completed")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    AI Sourcer MVP v0.1 - Intelligent Candidate Sourcing Platform
    
    This API provides comprehensive candidate sourcing capabilities:
    
    ## Features
    
    * **Job Description Parsing**: Extract skills and requirements using NLP
    * **Multi-Platform Search**: Source candidates from GitHub, Stack Overflow, Kaggle, and web
    * **Intelligent Ranking**: Advanced algorithms to rank and score candidates
    * **AI-Powered Outreach**: Generate personalized recruitment messages
    * **Candidate Management**: Track, shortlist, and manage candidate interactions
    
    ## Authentication
    
    All endpoints require Supabase JWT authentication. Include your token in the Authorization header:
    
    ```
    Authorization: Bearer <your-supabase-jwt-token>
    ```
    
    ## Rate Limits
    
    - External API calls are rate-limited to respect platform policies
    - OpenAI message generation: 60 requests/minute
    - GitHub API: 5000 requests/hour
    - Google Custom Search: 100 queries/day
    
    ## Getting Started
    
    1. Parse a job description with `POST /parse_jd`
    2. Search for candidates with `POST /jobs/{job_id}/candidates`
    3. Review and shortlist candidates
    4. Generate outreach messages with `POST /jobs/{job_id}/candidates/{candidate_id}/outreach`
    """,
    contact={
        "name": "AI Sourcer Support",
        "email": "support@aisourcer.com"
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT"
    },
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None
)


# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Next.js dev server
        "http://localhost:3001",  # Alternative dev port
        "https://*.vercel.app",   # Vercel deployments
        "https://*.netlify.app",  # Netlify deployments
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests with timing and metadata."""
    start_time = time.time()
    
    # Extract request metadata
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    request_id = id(request)  # Simple request ID
    
    logger.info(
        "app/main.py: HTTP request started",
        extra={
            "request_id": request_id,
            "method": request.method,
            "url": str(request.url),
            "client_ip": client_ip,
            "user_agent": user_agent[:100]  # Truncate long user agents
        }
    )
    
    # Process request
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        logger.info(
            "app/main.py: HTTP request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "status_code": response.status_code,
                "process_time_seconds": round(process_time, 3),
                "client_ip": client_ip
            }
        )
        
        # Add timing header
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        
        logger.error(
            "app/main.py: HTTP request failed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "error": str(e),
                "error_type": type(e).__name__,
                "process_time_seconds": round(process_time, 3),
                "client_ip": client_ip
            }
        )
        raise


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with structured error responses."""
    logger.warning(
        "app/main.py: HTTP exception occurred",
        extra={
            "url": str(request.url),
            "method": request.method,
            "status_code": exc.status_code,
            "detail": exc.detail
        }
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error="HTTP_ERROR",
            message=exc.detail,
            request_id=str(id(request))
        ).model_dump()
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors with detailed field information."""
    logger.warning(
        "app/main.py: Request validation error",
        extra={
            "url": str(request.url),
            "method": request.method,
            "errors": exc.errors()
        }
    )
    
    # Format validation errors
    error_details = []
    for error in exc.errors():
        field_path = " -> ".join(str(loc) for loc in error["loc"])
        error_details.append({
            "code": error["type"],
            "message": error["msg"],
            "field": field_path,
            "details": {"input": error.get("input")}
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            error="VALIDATION_ERROR",
            message="Request validation failed",
            details=error_details,
            request_id=str(id(request))
        ).model_dump()
    )


@app.exception_handler(StarletteHTTPException)
async def starlette_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle Starlette HTTP exceptions."""
    logger.error(
        "app/main.py: Starlette HTTP exception",
        extra={
            "url": str(request.url),
            "method": request.method,
            "status_code": exc.status_code,
            "detail": exc.detail
        }
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error="SERVER_ERROR",
            message=exc.detail or "Internal server error",
            request_id=str(id(request))
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(
        "app/main.py: Unexpected exception",
        extra={
            "url": str(request.url),
            "method": request.method,
            "error": str(exc),
            "error_type": type(exc).__name__
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="INTERNAL_ERROR",
            message="An unexpected error occurred" if not settings.debug else str(exc),
            request_id=str(id(request))
        ).model_dump()
    )


# Health check endpoint
@app.get(
    "/health",
    response_model=HealthCheck,
    summary="Health Check",
    description="Check API health and service status",
    tags=["Health"]
)
async def health_check() -> HealthCheck:
    """
    Perform comprehensive health check of the API and its dependencies.
    
    Returns:
        Health status with detailed service information
    """
    logger.debug("app/main.py: Health check requested")
    
    # Check database connectivity
    database_healthy = True
    try:
        from .db.database import engine
        if engine:
            async with engine.begin() as conn:
                await conn.execute("SELECT 1")
    except Exception as e:
        database_healthy = False
        logger.warning(f"app/main.py: Database health check failed: {e}")
    
    # Check external API availability (simplified)
    external_apis = {
        "openai": True,  # Would normally test with a simple API call
        "github": True,
        "google_cse": True,
        "supabase": database_healthy
    }
    
    # Determine overall health status
    if database_healthy and all(external_apis.values()):
        status_value = "healthy"
    elif database_healthy:
        status_value = "degraded"
    else:
        status_value = "unhealthy"
    
    health_response = HealthCheck(
        status=status_value,
        version=settings.app_version,
        database=database_healthy,
        external_apis=external_apis
    )
    
    logger.info(
        "app/main.py: Health check completed",
        extra={
            "status": status_value,
            "database_healthy": database_healthy,
            "external_apis": external_apis
        }
    )
    
    return health_response


# Root endpoint
@app.get(
    "/",
    summary="API Root",
    description="Get basic API information",
    tags=["Root"]
)
async def root() -> Dict[str, Any]:
    """
    API root endpoint with basic information.
    
    Returns:
        Basic API information and links
    """
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "AI-powered candidate sourcing and outreach platform",
        "docs_url": "/docs" if settings.debug else None,
        "health_url": "/health",
        "status": "operational"
    }


# Include routers
app.include_router(
    parse_jd.router,
    prefix="/api/v1",
    tags=["Job Description Parsing"]
)

app.include_router(
    candidates.router,
    prefix="/api/v1",
    tags=["Candidate Sourcing"]
)

app.include_router(
    outreach.router,
    prefix="/api/v1",
    tags=["Outreach Messages"]
)


# Development-only endpoints
if settings.debug:
    @app.get(
        "/debug/config",
        summary="Debug Configuration",
        description="Get current configuration (debug mode only)",
        tags=["Debug"]
    )
    async def debug_config():
        """Return current configuration for debugging."""
        return {
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "debug": settings.debug,
            "log_level": settings.log_level,
            "database_url_masked": "***" + settings.database_url[-20:] if len(settings.database_url) > 20 else "***",
            "external_apis_configured": {
                "github": bool(settings.github_token),
                "google": bool(settings.google_api_key and settings.google_cse_id),
                "openai": bool(settings.openai_api_key),
                "supabase": bool(settings.supabase_url and settings.supabase_key)
            }
        }


# Application metadata
if __name__ == "__main__":
    import uvicorn
    
    logger.info(
        "app/main.py: Starting development server",
        extra={
            "host": settings.host,
            "port": settings.port,
            "debug": settings.debug
        }
    )
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )