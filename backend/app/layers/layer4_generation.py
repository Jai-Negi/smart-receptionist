"""
Layer 4: LLM Generation + Redaction
- Creates prompt with context from retrieved documents
- Sends to LLM (Groq API)
- Redacts sensitive information
- Returns clean response
"""

import logging
import re
from typing import Callable, List, Optional

from pydantic import BaseModel

from app.core.settings import get_settings

logger = logging.getLogger(__name__)

LLMCall = Callable[[str], str]


class LLMCallError(RuntimeError):
    """The LLM could not be called or returned nothing usable."""


class GenerationResult(BaseModel):
    """Result of LLM generation"""
    success: bool
    response: str = None
    original_response: str = None
    redacted_info: List[str] = []
    error: str = None

class LLMGenerator:
    """Generates responses using LLM with context from documents"""
    
    # Sensitive patterns to redact
    SENSITIVE_PATTERNS = {
        'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
        'credit_card': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
    }
    
    def __init__(self, llm_call: Optional[LLMCall] = None):
        """
        Args:
            llm_call: sends a prompt and returns the reply text, raising on
                failure. Defaults to Groq. Tests pass a fake.
        """
        self._llm_call = llm_call or _call_groq

    def generate(self, query: str, chunks: List[str]) -> GenerationResult:
        """
        Generate a response from the query and the retrieved chunk texts.

        An LLM failure gives success=False. Its error text is never
        returned as an answer.
        """
        prompt = self._build_prompt(query, chunks)

        try:
            response = self._llm_call(prompt)
        except Exception as e:
            logger.error("LLM call failed: %s", type(e).__name__)
            return GenerationResult(success=False, error="The language model call failed")

        if not isinstance(response, str) or not response.strip():
            return GenerationResult(success=False, error="The language model returned an empty response")

        redacted_response, redacted_items = self._redact_sensitive_info(response)
        return GenerationResult(
            success=True,
            response=redacted_response,
            original_response=response,
            redacted_info=redacted_items,
        )

    @staticmethod
    def _build_prompt(query: str, chunks: List[str]) -> str:
        """Build prompt with context from documents"""
        
        # System instruction
        system = """You are a helpful company receptionist. Answer questions based ONLY on the provided company documents.
If you cannot find the answer in the documents, say "I don't have that information in our company documents."
Be concise and helpful."""
        
        # Context from documents
        context = "Company Documents:\n"
        for i, chunk in enumerate(chunks, 1):
            context += f"\n[Document {i}]\n{chunk}\n"
        
        # User question
        user_question = f"\nQuestion: {query}\n\nAnswer:"
        
        full_prompt = f"{system}\n\n{context}{user_question}"
        return full_prompt
    
    @staticmethod
    def _redact_sensitive_info(text: str) -> tuple:
        """
        Redact sensitive information from response
        
        Returns:
            Tuple of (redacted_text, list_of_redacted_items)
        """
        redacted_items = []
        redacted_text = text
        
        for pattern_name, pattern in LLMGenerator.SENSITIVE_PATTERNS.items():
            matches = re.findall(pattern, redacted_text)
            if matches:
                redacted_items.extend(matches)
                # Replace with redaction marker
                redacted_text = re.sub(pattern, f"[REDACTED {pattern_name.upper()}]", redacted_text)
        
        return redacted_text, redacted_items



def _call_groq(prompt: str) -> str:
    """Send the prompt to Groq and return the reply text. Raises on any failure."""
    from langchain_groq import ChatGroq

    api_key = get_settings().groq_api_key
    if api_key is None:
        raise LLMCallError("GROQ_API_KEY is not set")

    # llama-3.1-8b-instant and llama-3.3-70b-versatile returned 404
    # model_not_found for this account. openai/gpt-oss-20b is available.
    llm = ChatGroq(
        temperature=0.7,
        model_name="openai/gpt-oss-20b",
        api_key=api_key.get_secret_value(),
    )
    content = llm.invoke(prompt).content
    if not isinstance(content, str):
        raise LLMCallError("Groq returned a reply that is not text")
    return content
