import openai
from typing import Dict, Any, Optional
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class LLMService:
    """
    Large Language Model service for AI-powered decisions
    """

    def __init__(self):
        if settings.openai_api_key:
            openai.api_key = settings.openai_api_key
        else:
            logger.warning("OpenAI API key not configured")

    async def evaluate_lead_qualification(self, enriched_data: Dict[str, Any], score: float) -> Dict[str, Any]:
        """Use AI to evaluate lead qualification for edge cases"""
        try:
            logger.info("Evaluating lead qualification with AI")

            if not settings.openai_api_key:
                # Fallback to rule-based decision
                return {"qualified": score >= 0.6, "confidence": 0.5, "reasoning": "Fallback rule-based decision"}

            # Prepare context for AI
            context = f"""
            Lead Information:
            - Email: {enriched_data.get('email', 'N/A')}
            - Name: {enriched_data.get('first_name', '')} {enriched_data.get('last_name', '')}
            - Company: {enriched_data.get('company', 'N/A')}
            - Title: {enriched_data.get('title', 'N/A')}
            - Industry: {enriched_data.get('industry', 'N/A')}
            - Company Size: {enriched_data.get('company_size', 'N/A')}
            - Current Score: {score}

            Please evaluate if this lead should be qualified for outreach.
            Consider factors like:
            - Seniority of title
            - Company relevance
            - Email validity
            - Overall fit for B2B outreach

            Respond with JSON format:
            {{"qualified": true/false, "confidence": 0.0-1.0, "reasoning": "explanation"}}
            """

            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert B2B lead qualification specialist."},
                    {"role": "user", "content": context}
                ],
                max_tokens=200,
                temperature=0.1
            )

            # Parse AI response
            ai_result = response.choices[0].message.content.strip()

            # Try to parse JSON response
            try:
                import json
                result = json.loads(ai_result)
                return result
            except json.JSONDecodeError:
                logger.warning("Could not parse AI response as JSON")
                return {"qualified": score >= 0.6, "confidence": 0.5, "reasoning": "AI parsing failed"}

        except Exception as e:
            logger.error(f"Error in AI lead qualification: {str(e)}")
            # Fallback to rule-based
            return {"qualified": score >= 0.6, "confidence": 0.5, "reasoning": f"AI error: {str(e)}"}

    async def generate_personalized_message(self, enriched_data: Dict[str, Any]) -> str:
        """Generate personalized outreach message"""
        try:
            logger.info("Generating personalized message")

            if not settings.openai_api_key:
                return self._get_default_message(enriched_data)

            context = f"""
            Create a personalized cold email for:
            - Name: {enriched_data.get('first_name', 'there')}
            - Company: {enriched_data.get('company', 'your company')}
            - Title: {enriched_data.get('title', 'your role')}
            - Industry: {enriched_data.get('industry', 'your industry')}

            Keep it:
            - Professional but conversational
            - Under 100 words
            - Focused on value proposition
            - Include a clear call-to-action

            Do not use placeholder brackets.
            """

            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert cold email copywriter."},
                    {"role": "user", "content": context}
                ],
                max_tokens=300,
                temperature=0.7
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"Error generating personalized message: {str(e)}")
            return self._get_default_message(enriched_data)

    def _get_default_message(self, enriched_data: Dict[str, Any]) -> str:
        """Fallback default message template"""
        first_name = enriched_data.get('first_name', 'there')
        company = enriched_data.get('company', 'your company')

        return f"""Hi {first_name},

I noticed your work at {company} and thought you might be interested in how we help companies like yours improve their lead generation process.

Would you be open to a quick 15-minute call to discuss?

Best regards,
[Your name]"""