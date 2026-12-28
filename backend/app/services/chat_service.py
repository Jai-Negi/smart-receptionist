"""
Chat Service
Orchestrates all 5 layers to process user queries end-to-end
"""

import asyncio
import logging
from typing import Dict, List, Optional

from pydantic import BaseModel

from app.layers.layer1_validation import InputValidator
from app.layers.layer2_relevance import RelevanceChecker
from app.layers.layer3_retrieval import DocumentRetriever
from app.layers.layer4_generation import LLMGenerator
from app.layers.layer5_verification import ResponseVerifier

logger = logging.getLogger(__name__)

class ChatRequest(BaseModel):
    """User chat request"""
    message: str
    chat_history: List[Dict] = []

class ChatResponse(BaseModel):
    """Chat response with full pipeline info"""
    success: bool
    response: str = None
    confidence: float = None
    verified: bool = None
    hallucination_risk: str = None
    layers_info: Dict = {}
    error: str = None

class ChatService:
    """Main service that orchestrates all 5 layers"""
    
    def __init__(self, retriever: DocumentRetriever, generator: Optional[LLMGenerator] = None):
        self.validator = InputValidator()
        self.relevance_checker = RelevanceChecker()
        self.retriever = retriever
        self.generator = generator or LLMGenerator()
        self.verifier = ResponseVerifier()
    
    def process_chat(self, request: ChatRequest, project_id: str = None) -> ChatResponse:
        """
        Process user message through all 5 layers
        
        Args:
            request: ChatRequest with user message
            
        Returns:
            ChatResponse with final response and layer details
        """
        
        layers_info = {}
        
        # ============ LAYER 1: Input Validation ============
        logger.debug("[Layer 1] Validating input...")
        validation_result = self.validator.validate(request.message)
        
        layers_info['layer1_validation'] = {
            'valid': validation_result.is_valid,
            'error': validation_result.error_message,
            'normalized_text': validation_result.normalized_text
        }
        
        if not validation_result.is_valid:
            return ChatResponse(
                success=False,
                error=f"Validation failed: {validation_result.error_message}",
                layers_info=layers_info
            )
        
        normalized_text = validation_result.normalized_text
        logger.debug("Input validated")
        
        # ============ LAYER 2: Query Relevance ============
        logger.debug("[Layer 2] Checking relevance...")
        relevance_result = self.relevance_checker.check(normalized_text)
        
        layers_info['layer2_relevance'] = {
            'relevant': relevance_result.is_relevant,
            'confidence': relevance_result.confidence,
            'reason': relevance_result.reason
        }
        
        if not relevance_result.is_relevant:
            return ChatResponse(
                success=False,
                error=f"Query not relevant to company topics. {relevance_result.reason}",
                layers_info=layers_info
            )
        
        logger.debug("Query is relevant. Confidence %.2f", relevance_result.confidence)
        
        # ============ LAYER 3: Document Retrieval ============
        logger.debug("[Layer 3] Retrieving documents...")
        retrieval_result = self.retriever.retrieve(normalized_text, project_id)
        
        layers_info['layer3_retrieval'] = {
            'found': retrieval_result.found,
            'chunks_count': len(retrieval_result.chunks),
            'similarities': retrieval_result.similarities,
            'error': retrieval_result.error
        }
        
        if not retrieval_result.found:
            return ChatResponse(
                success=False,
                error=f"No relevant documents found. {retrieval_result.error}",
                layers_info=layers_info
            )
        
        logger.debug("Found %d relevant chunks", len(retrieval_result.chunks))
        for i, sim in enumerate(retrieval_result.similarities, 1):
            logger.debug("Chunk %d similarity %.3f", i, sim)
        
        # ============ LAYER 4: LLM Generation ============
        logger.debug("[Layer 4] Generating response...")
        generation_result = self.generator.generate(
            normalized_text,
            retrieval_result.chunks
        )
        
        layers_info['layer4_generation'] = {
            'success': generation_result.success,
            'error': generation_result.error,
            'redacted_items': generation_result.redacted_info
        }
        
        if not generation_result.success:
            return ChatResponse(
                success=False,
                error=f"Failed to generate response. {generation_result.error}",
                layers_info=layers_info
            )
        
        logger.debug("Response generated")
        if generation_result.redacted_info:
            logger.debug("Redacted %d items", len(generation_result.redacted_info))
        
        # ============ LAYER 5: Verification ============
        logger.debug("[Layer 5] Verifying response...")
        verification_result = self.verifier.verify(
            normalized_text,
            retrieval_result.chunks,
            generation_result.response
        )
        
        layers_info['layer5_verification'] = {
            'verified': verification_result.is_verified,
            'confidence': verification_result.confidence,
            'grounded': verification_result.grounded,
            'hallucination_risk': verification_result.hallucination_risk,
            'issues': verification_result.issues
        }
        
        logger.debug("Response verified")
        logger.debug("Confidence %.2f", verification_result.confidence)
        logger.debug("Hallucination risk %s", verification_result.hallucination_risk)
        
        # ============ FINAL RESPONSE ============
        return ChatResponse(
            success=True,
            response=generation_result.response,
            confidence=verification_result.confidence,
            verified=verification_result.is_verified,
            hallucination_risk=verification_result.hallucination_risk,
            layers_info=layers_info
        )


    async def process_message(self, message: str, chat_history: list = None, project_id: str = None) -> dict:
        """Async entry point used by the API routes. Runs the blocking pipeline in a thread."""
        request = ChatRequest(message=message, chat_history=chat_history or [])
        result = await asyncio.to_thread(self.process_chat, request, project_id)

        if result.success:
            return {
                "response": result.response,
                "confidence": result.confidence or 0.0,
                "grounded": bool(result.verified),
            }
        return {
            "response": result.error or "Sorry, I couldn't answer that.",
            "confidence": 0.0,
            "grounded": False,
        }

