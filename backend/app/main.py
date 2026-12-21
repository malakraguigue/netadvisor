"""Point d'entrée de l'API NetAdvisor. Lancement, depuis backend/ : uvicorn app.main:app --reload"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.anomalies.routes import router as router_anomalies
from app.auth.routes import router as router_auth
from app.base_de_donnees import verifier_base
from app.core.config import get_settings
from app.etl.routes import router as router_etl
from app.exports.routes import router as router_exports
from app.imports.routes import router as router_imports
from app.imports.routes_envoi import router as router_envoi_imports
from app.kpi.routes import router as router_kpi
from app.recommandations.routes import router as router_recommandations
from app.seuils.routes import router as router_seuils
from app.utilisateurs.routes import router as router_utilisateurs
from app.utilisateurs.routes_modification import router as router_modification_comptes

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
    router_auth,
    router_utilisateurs,
    router_modification_comptes,
    router_imports,
    router_envoi_imports,
    router_exports,
    router_etl,
    router_kpi,
    router_anomalies,
    router_recommandations,
    router_seuils,
):
    app.include_router(router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """État de l'API et de la connexion Oracle."""
    return {"api": "ok", "base": "ok" if verifier_base() else "indisponible"}
