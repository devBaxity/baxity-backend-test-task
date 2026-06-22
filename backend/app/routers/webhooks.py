from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


# TODO (Задача 2): POST /api/webhooks/payments — приём события о пополнении.
#
# Заголовок X-Signature: HMAC-SHA256, ключ — WEBHOOK_SECRET.
# Тело: { "event_id", "card_code", "amount", "status" } — см. PaymentWebhookEvent
# в app/schemas.py. Постановка, требования и критерии — в README, «Задача 2».
@router.post("/payments")
async def payments_webhook(request: Request):
    raise NotImplementedError("Реализуйте обработку вебхука — см. README, Задача 2")
