"""
Agent module for document processing.
Uses OpenAI-based agents for parallel document extraction.

Architecture:
------------
1. OpenAIExtractionAgent: Extracts structured data from images using OpenAI Vision
2. DocumentAgent: Handles document-specific extraction with schemas
3. AgentInvoker: High-level interface for parallel document processing

Usage:
------
from src.agents.agent_invoker import extract_all_documents

documents = [
    {'file_path': 'doc.jpg', 'document_id': 'DOC_001', 'category': 'CLAIM_FORM'}
]

results = await extract_all_documents(documents, openai_api_key)
"""

from .document_agent import DocumentAgent
from .openai_extraction_agent import OpenAIExtractionAgent
from .agent_invoker import extract_all_documents

__all__ = ['DocumentAgent', 'OpenAIExtractionAgent', 'extract_all_documents']
