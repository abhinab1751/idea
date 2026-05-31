import asyncio
import uvicorn
from fastapi import FastAPI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
from api.routes.vendor_event import router as vendor_event_router
from api.routes.simulation_routes import router as simulation_router
from api.routes.health_routes import router as health_router
from api.websocket.live_alert_socket import router as websocket_router
from kafka_consumers.intelligence_consumer import IntelligenceConsumer

app = FastAPI(title="GARUDA AI Engine", version="1.0.0")

load_dotenv()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(vendor_event_router)
app.include_router(simulation_router)
app.include_router(health_router)
app.include_router(websocket_router)


@app.get("/")
async def root():
    return {
        "service": "GARUDA AI Engine",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }

consumer = IntelligenceConsumer()

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(consumer.start())

@app.on_event("shutdown")
async def shutdown_event():
    await consumer.stop()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)