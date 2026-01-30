from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class FSRGenerateRequest(BaseModel):
    user_id: str = Field(..., description="Authenticated user id")
    claim_id: Optional[str] = Field(default=None, description="Optional claim id")
    output_filename: Optional[str] = Field(default=None, description="Optional output filename")


class FSRGenerateResponse(BaseModel):
    record_count: int
    excel_id: Optional[str] = None
    excel_blob_url: Optional[str] = None
    claim_id: Optional[str] = None
    gst_summary: Optional[Dict[str, Any]] = None


class CreditState(BaseModel):
    user_id: str
    remaining: int


class FSRHistoryItem(BaseModel):
    fsr_id: str
    policy_no: Optional[str] = None
    claim_no: Optional[str] = None
    vehicle_no: Optional[str] = None
    status: Optional[str] = None
    excel_blob_url: Optional[str] = None


class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    contact: Optional[str] = None
    official_email: Optional[str] = None
    seal_url: Optional[str] = None
    signature_url: Optional[str] = None


class PaymentOrderRequest(BaseModel):
    user_id: str
    plan_id: str


class PaymentOrderResponse(BaseModel):
    order_id: str
    amount: int
    currency: str
    key_id: str
    plan_id: str


class PaymentVerifyRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str