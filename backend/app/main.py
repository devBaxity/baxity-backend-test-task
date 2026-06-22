from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import gift_cards, products, webhooks

app = FastAPI(
    title="Baxity Payments API",
    description="API платёжной части: гифт-карты, вебхуки провайдера, реконсиляция",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products.router)
app.include_router(gift_cards.router)
app.include_router(webhooks.router)
