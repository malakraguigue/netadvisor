"""Point d'entrée de l'API NetAdvisor. Lancement, depuis backend/ : uvicorn app.main:app --reload"""
from fastapi import FastAPI

from app.imports.routes import router as router_imports
from app.utilisateurs.routes import router as router_utilisateurs

app = FastAPI(title="NetAdvisor API")
app.include_router(router_utilisateurs)
app.include_router(router_imports)
