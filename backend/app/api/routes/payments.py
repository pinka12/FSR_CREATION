from fastapi import APIRouter, HTTPException, Request
from app.db.models import PaymentOrderRequest, PaymentOrderResponse
from app.api.deps import get_current_user_id, rate_limit_user
from fastapi import Depends
from app.services.payment_service import create_payment_order, handle_webhook

router = APIRouter()


@router.post("/order", response_model=PaymentOrderResponse)
def create_order(payload: PaymentOrderRequest, current_user_id: str = Depends(get_current_user_id), _: bool = Depends(rate_limit_user)):
    try:
        if payload.user_id != current_user_id:
            raise HTTPException(status_code=403, detail="FORBIDDEN")
        return create_payment_order(payload)
    except Exception as exc:
        if str(exc) == "PAYMENTS_DISABLED":
            raise HTTPException(status_code=503, detail="PAYMENTS_DISABLED")
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/webhook")
async def webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    try:
        return handle_webhook(body=body, signature=signature)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
