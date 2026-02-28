from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.api.v1 import endpoints as v1_endpoints
from app.api.v2 import endpoints as v2_endpoints
from app.core.config import settings
from app.core.rate_limit import limiter, rate_limit_middleware

app = FastAPI(
    title="Task Manager API",
    description="API для управления задачами с поддержкой версионирования и rate limiting",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Настройка rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.middleware("http")(rate_limit_middleware)

# Подключение роутеров версий API
app.include_router(
    v1_endpoints.router,
    prefix=settings.API_V1_STR,
    tags=["v1"]
)

app.include_router(
    v2_endpoints.router,
    prefix=settings.API_V2_STR,
    tags=["v2"]
)

@app.get("/")
async def root():
    return {
        "message": "Добро пожаловать в Task Manager API",
        "versions": {
            "v1": "/api/v1",
            "v2": "/api/v2"
        },
        "documentation": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}