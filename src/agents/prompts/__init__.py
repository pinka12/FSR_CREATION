"""
Prompts module for document extraction agents.
"""

from .registry import (
    BASE_PROMPT,
    CLAIM_FORM_PROMPT,
    DRIVING_LICENSE_PROMPT,
    ESTIMATE_BILL_PROMPT,
    RC_PROMPT,
    POLICY_PROMPT,
    FINAL_INVOICE_PROMPT,
    DOCUMENT_PROMPTS,
    get_prompt_for_category
)

__all__ = [
    'BASE_PROMPT',
    'CLAIM_FORM_PROMPT',
    'DRIVING_LICENSE_PROMPT',
    'ESTIMATE_BILL_PROMPT',
    'RC_PROMPT',
    'POLICY_PROMPT',
    'FINAL_INVOICE_PROMPT',
    'DOCUMENT_PROMPTS',
    'get_prompt_for_category'
]
