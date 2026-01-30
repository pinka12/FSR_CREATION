import hmac
import hashlib
import json
from datetime import datetime
from typing import Dict, Any

import razorpay

from app.core.config import settings
from app.db.models import PaymentOrderRequest, PaymentOrderResponse
from app.db.mongo import get_collection


PLAN_CATALOG = {
    "free": {"amount": 0, "currency": "INR", "credits": 2},
    "pro": {"amount": 80000, "currency": "INR", "credits": 10},
    "premium": {"amount": 200000, "currency": "INR", "credits": 30}
}


def _get_client() -> razorpay.Client:
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise ValueError("PAYMENTS_DISABLED")
    return razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))


def _upsert_order(order_id: str, data: Dict[str, Any]) -> None:
    col = get_collection("payment_orders")
    col.update_one({"order_id": order_id}, {"$set": data}, upsert=True)


def _add_credits(user_id: str, credits: int) -> None:
    col = get_collection("user_credits")
    col.update_one({"user_id": user_id}, {"$inc": {"remaining": credits}}, upsert=True)


def create_payment_order(payload: PaymentOrderRequest) -> PaymentOrderResponse:
    plan = PLAN_CATALOG.get(payload.plan_id)
    if not plan:
        raise ValueError("Invalid plan")

    client = _get_client()

    if plan["amount"] == 0:
        # Free plan doesn't create Razorpay order
        _add_credits(payload.user_id, plan["credits"])
        return PaymentOrderResponse(
            order_id="FREE_PLAN",
            amount=0,
            currency=plan["currency"],
            key_id=settings.razorpay_key_id,
            plan_id=payload.plan_id
        )

    order = client.order.create(
        {
            "amount": plan["amount"],
            "currency": plan["currency"],
            "payment_capture": 1,
            "notes": {"plan_id": payload.plan_id, "user_id": payload.user_id}
        }
    )

    _upsert_order(order["id"], {
        "order_id": order["id"],
        "user_id": payload.user_id,
        "plan_id": payload.plan_id,
        "amount": plan["amount"],
        "currency": plan["currency"],
        "status": order.get("status"),
        "created_at": datetime.utcnow()
    })

    return PaymentOrderResponse(
        order_id=order["id"],
        amount=plan["amount"],
        currency=plan["currency"],
        key_id=settings.razorpay_key_id,
        plan_id=payload.plan_id
    )


def _verify_webhook(body: bytes, signature: str) -> bool:
    if not settings.razorpay_webhook_secret:
        raise ValueError("RAZORPAY_WEBHOOK_SECRET not configured")
    expected = hmac.new(
        settings.razorpay_webhook_secret.encode("utf-8"),
        body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def _is_already_processed(payment_id: str) -> bool:
    col = get_collection("payments")
    return col.count_documents({"payment_id": payment_id}) > 0


def handle_webhook(body: bytes, signature: str) -> Dict[str, Any]:
    if not _verify_webhook(body, signature):
        raise ValueError("Invalid webhook signature")

    event = json.loads(body.decode("utf-8"))
    event_type = event.get("event")
    payload = event.get("payload", {})

    if event_type != "payment.captured":
        return {"ok": True}

    payment_entity = payload.get("payment", {}).get("entity", {})
    payment_id = payment_entity.get("id")
    order_id = payment_entity.get("order_id")
    notes = payment_entity.get("notes", {})
    user_id = notes.get("user_id")
    plan_id = notes.get("plan_id")

    if not payment_id or not order_id or not user_id or not plan_id:
        raise ValueError("Invalid payment payload")

    if _is_already_processed(payment_id):
        return {"ok": True, "duplicate": True}

    plan = PLAN_CATALOG.get(plan_id)
    if not plan:
        raise ValueError("Unknown plan")

    # Record payment
    get_collection("payments").insert_one({
        "payment_id": payment_id,
        "order_id": order_id,
        "user_id": user_id,
        "plan_id": plan_id,
        "amount": payment_entity.get("amount"),
        "currency": payment_entity.get("currency"),
        "status": payment_entity.get("status"),
        "created_at": datetime.utcnow()
    })

    # Credit user immediately
    _add_credits(user_id, plan["credits"])

    return {"ok": True}
