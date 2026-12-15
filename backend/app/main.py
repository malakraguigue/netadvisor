"""Point d'entrée de l'API NetAdvisor."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.admin.router import router as admin_router
from app.anomalies.router import router as anomalies_router
from app.auth.router import router as auth_router
from app.core.config import get_settings
from app.core.database import verifier_base
from app.etl.router import router as etl_router
from app.imports.router import router as imports_router
from app.kpi.router import router as kpi_router
from app.recommandations.router import router as recommandations_router

settings = get_settings()

app = FastAPI(title="NetAdvisor API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth_router,
    imports_router,
    etl_router,
    kpi_router,
    anomalies_router,
    recommandations_router,
    admin_router,
):
    app.include_router(router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """État de l'API et de la connexion Oracle."""
    return {"api": "ok", "base": "ok" if verifier_base() else "indisponible"}
