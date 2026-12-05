from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

from app.api import players 

from app.api import players, rooms

from app.ws import routes as ws_routes 

app= FastAPI(title= "CodeDuel API")

app= FastAPI(title= settings.app_name, debug= settings.debug)

app.add_middleware(
    CORSMiddleware, 
    allow_origins= settings.origins_list,
    allow_credentials= True,
    allow_methods= ["*"],
    allow_headers= ["*"],
)

app.include_router(players.router)

app.include_router(players.router)
app.include_router(rooms.router)

app.include_router(ws_routes.router)
@app.get("/")
def root():
    return {"name": "CodeDuel API", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "status is ok, everything's fine"}

