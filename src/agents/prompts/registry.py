"""
Central registry for all document extraction prompts.
Maps document categories to their respective prompts.
"""

from .base_prompt import BASE_PROMPT
from .claim_form import CLAIM_FORM_PROMPT
from .driving_license import DRIVING_LICENSE_PROMPT
from .estimate_bill import ESTIMATE_BILL_PROMPT
from .rc import RC_PROMPT
from .policy import POLICY_PROMPT
from .final_invoice import FINAL_INVOICE_PROMPT


# Prompt mapping for each document category
DOCUMENT_PROMPTS = {
    'CLAIM_FORM': CLAIM_FORM_PROMPT,
    'DRIVING_LICENSE': DRIVING_LICENSE_PROMPT,
    'ESTIMATE_BILL': ESTIMATE_BILL_PROMPT,
    'RC': RC_PROMPT,
    'POLICY': POLICY_PROMPT,
    'FINAL_INVOICE': FINAL_INVOICE_PROMPT
}


def get_prompt_for_category(category: str) -> str:
    """
    Get the appropriate prompt for a document category.

    Args:
        category: Document category (e.g., 'CLAIM_FORM', 'RC')

    Returns:
        Formatted prompt string
    """
    prompt_template = DOCUMENT_PROMPTS.get(
        category.upper(),
        BASE_PROMPT.format(
            document_type=category,
            specific_instructions="Extract all relevant information as key-value pairs.",
        )
    )

    return prompt_template
