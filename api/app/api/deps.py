# Dependency injection functions 
from typing import Generator
from app.services.email_service import EmailService
from app.services.clickup_service import ClickUpService
from app.services.llm_analysis_service import LLMAnalysisService

def get_email_service() -> EmailService:
    """
    Dependency injection for EmailService.
    
    Returns:
        EmailService: An instance of the email service
    """
    return EmailService()

def get_clickup_service() -> ClickUpService:
    """
    Dependency injection for ClickUpService.
    
    Returns:
        ClickUpService: An instance of the ClickUp service
    """
    return ClickUpService()

def get_llm_service() -> LLMAnalysisService:
    """Dependency injection for LLM Analysis Service."""
    return LLMAnalysisService() 