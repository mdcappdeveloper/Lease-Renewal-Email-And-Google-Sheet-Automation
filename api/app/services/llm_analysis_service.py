import logging
import os
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.output_parsers import ResponseSchema, StructuredOutputParser
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class LLMAnalysisService:
    """Service for analyzing text using LLM (Language Model)."""
    
    def __init__(self):
        """Initialize LLM configuration and prompts."""
        # LLM Configuration
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
            
        logger.info("Initializing LLM with API key")
        self.llm = ChatOpenAI(
            temperature=0.1,
            model_name="gpt-4o-mini",
            api_key=self.openai_api_key
        )
        
        # Define response schemas
        self.response_schemas = [
            ResponseSchema(
                name="intent",
                description="The intent of the response: 'renew', 'decline', or 'unclear'"
            ),
            ResponseSchema(
                name="confidence",
                description="Confidence score between 0 and 1"
            ),
            ResponseSchema(
                name="rent_details",
                description="Dictionary containing rent increase amount and new rent"
            ),
            ResponseSchema(
                name="lease_term",
                description="Dictionary containing lease duration in months and if specified"
            ),
            ResponseSchema(
                name="additional_requests",
                description="List of any additional requests or conditions"
            ),
            ResponseSchema(
                name="needs_clarification",
                description="Boolean indicating if response needs clarification"
            ),
            ResponseSchema(
                name="key_phrases",
                description="List of important phrases from the response"
            ),
            ResponseSchema(
                name="sentiment",
                description="Overall sentiment: 'positive', 'negative', or 'neutral'"
            )
        ]
        
        self.output_parser = StructuredOutputParser.from_response_schemas(self.response_schemas)
        self.format_instructions = self.output_parser.get_format_instructions()
        
        # Create prompt template
        self.prompt_template = PromptTemplate(
            template="""
            Analyze the following email response to a lease renewal request.
            
            Email content:
            {email_content}
            
            {format_instructions}
            
            Provide a detailed analysis focusing on:
            1. Whether they want to renew or decline
            2. Any mentioned rent amounts or increases
            3. Specific lease term requests
            4. Additional conditions or requests
            5. Overall sentiment and clarity
            
            Response:""",
            input_variables=["email_content"],
            partial_variables={"format_instructions": self.format_instructions}
        )
        
        logger.info("LLM Analysis Service initialized")

    async def analyze_email(self, body: str) -> Dict[str, Any]:
        """
        Analyze email content using LLM to extract intent and details.
        
        Args:
            body: The email body text to analyze
            
        Returns:
            Dict containing structured analysis of the email response
        """
        try:
            logger.info("Starting LLM analysis of email response")
            
            # Generate prompt
            _input = self.prompt_template.format(email_content=body)
            
            # Get LLM response - using invoke instead of direct call
            response = self.llm.invoke(_input)
            logger.debug(f"Raw LLM response: {response}")
            
            # Extract content from AIMessage object
            response_text = response.content
            
            # Parse structured output
            analysis = self.output_parser.parse(response_text)
            logger.info(f"Parsed analysis: {json.dumps(analysis, indent=2)}")
            
            # Ensure confidence is a float
            confidence = float(analysis['confidence']) if isinstance(analysis['confidence'], str) else analysis['confidence']
            
            return {
                'wants_to_renew': analysis['intent'] == 'renew',
                'is_clear': confidence > 0.7,  # Use the converted confidence value
                'rent_increase': analysis['rent_details'].get('increase_amount'),
                'original_text': body,
                'analysis': analysis,
                'needs_clarification': analysis['needs_clarification']
            }
            
        except Exception as e:
            logger.error(f"Error in LLM analysis: {str(e)}", exc_info=True)
            return {
                'wants_to_renew': False,
                'is_clear': False,
                'rent_increase': None,
                'original_text': body,
                'analysis': {
                    'intent': 'unclear',
                    'confidence': 0.0,
                    'error': str(e)
                },
                'needs_clarification': True
            } 