import openai
from typing import Dict, Any
from app.core.config import settings
import logging
import re

logger = logging.getLogger(__name__)

class ReplyClassifier:
    """
    AI-powered email reply classifier
    """

    def __init__(self):
        if settings.openai_api_key:
            openai.api_key = settings.openai_api_key
        else:
            logger.warning("OpenAI API key not configured")

    async def classify_reply(self, reply_content: str) -> Dict[str, Any]:
        """Classify email reply type and sentiment"""
        try:
            logger.info("Classifying reply with AI")

            if not settings.openai_api_key:
                return self._rule_based_classification(reply_content)

            # Clean and prepare reply content
            cleaned_content = self._clean_reply_content(reply_content)

            context = f"""
            Classify this email reply:

            "{cleaned_content}"

            Classify into one of these categories:
            - positive: Shows interest, wants to learn more, asks questions
            - negative: Not interested, says no, rejects offer
            - neutral: Acknowledges but non-committal, asks to contact later
            - unsubscribe: Wants to be removed, stop contact

            Also provide confidence score (0.0-1.0) and brief reasoning.

            Respond with JSON:
            {{"type": "positive/negative/neutral/unsubscribe", "confidence": 0.0-1.0, "reasoning": "brief explanation"}}
            """

            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert email reply classifier for cold outreach."},
                    {"role": "user", "content": context}
                ],
                max_tokens=150,
                temperature=0.1
            )

            # Parse AI response
            ai_result = response.choices[0].message.content.strip()

            try:
                import json
                result = json.loads(ai_result)
                return result
            except json.JSONDecodeError:
                logger.warning("Could not parse AI classification as JSON")
                return self._rule_based_classification(reply_content)

        except Exception as e:
            logger.error(f"Error in AI reply classification: {str(e)}")
            return self._rule_based_classification(reply_content)

    def _rule_based_classification(self, reply_content: str) -> Dict[str, Any]:
        """Fallback rule-based classification"""
        content_lower = reply_content.lower()

        # Unsubscribe patterns
        unsubscribe_patterns = [
            r'\bunsubscribe\b', r'\bremove\b', r'\bstop\b', r'\bopt.out\b',
            r'\bno.longer.interested\b', r'\btake.me.off\b'
        ]

        # Positive patterns
        positive_patterns = [
            r'\binterested\b', r'\btell.me.more\b', r'\byes\b', r'\bsure\b',
            r'\bwould.like\b', r'\bschedule\b', r'\bcall\b', r'\bmeeting\b'
        ]

        # Negative patterns
        negative_patterns = [
            r'\bnot.interested\b', r'\bno.thank\b', r'\bno.thanks\b', r'\bpass\b',
            r'\bnot.looking\b', r'\bnot.right.now\b'
        ]

        for pattern in unsubscribe_patterns:
            if re.search(pattern, content_lower):
                return {"type": "unsubscribe", "confidence": 0.9, "reasoning": "Contains unsubscribe keywords"}

        for pattern in positive_patterns:
            if re.search(pattern, content_lower):
                return {"type": "positive", "confidence": 0.8, "reasoning": "Contains positive keywords"}

        for pattern in negative_patterns:
            if re.search(pattern, content_lower):
                return {"type": "negative", "confidence": 0.8, "reasoning": "Contains negative keywords"}

        # Default to neutral
        return {"type": "neutral", "confidence": 0.5, "reasoning": "No clear indicators, defaulting to neutral"}

    def _clean_reply_content(self, content: str) -> str:
        """Clean reply content for classification"""
        # Remove email signatures
        lines = content.split('\n')
        cleaned_lines = []

        for line in lines:
            line = line.strip()
            # Skip common signature indicators
            if any(indicator in line.lower() for indicator in [
                'sent from', 'this email', 'confidential', 'virus-free',
                'sent with', 'get outlook', 'regards', 'best,'
            ]):
                break
            if line:
                cleaned_lines.append(line)

        cleaned_content = ' '.join(cleaned_lines)

        # Limit length
        if len(cleaned_content) > 500:
            cleaned_content = cleaned_content[:500] + "..."

        return cleaned_content