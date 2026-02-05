from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
from app.graph.state import LeadGraphState, ProcessingPath

logger = logging.getLogger(__name__)

class OutreachPayloadBuilder:
    """
    Service for building comprehensive outreach payloads for Smartlead integration.
    Handles data transformation, validation, and enrichment of lead data for campaigns.
    """

    def __init__(self):
        self.required_fields = ["email", "lead_id"]
        self.optional_fields = ["first_name", "last_name", "company", "phone", "title", "website"]

    def build_payload(
        self,
        state: LeadGraphState,
        campaign_id: Optional[str] = None,
        custom_variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Build complete outreach payload from lead state

        Args:
            state: Lead graph state with enriched data
            campaign_id: Target Smartlead campaign ID
            custom_variables: Additional custom variables to include

        Returns:
            Complete payload ready for Smartlead API
        """
        try:
            logger.info(f"Building outreach payload for lead {state.lead_id}")

            # Validate state
            if not state.qualified:
                raise ValueError(f"Lead {state.lead_id} is not qualified for outreach")

            if not state.enriched_data:
                raise ValueError(f"Lead {state.lead_id} has no enriched data")

            # Extract lead data
            lead_data = self._extract_lead_data(state)

            # Validate required fields
            self._validate_required_fields(lead_data)

            # Build custom variables
            custom_vars = self._build_custom_variables(state, custom_variables)

            # Create payload
            payload = {
                "lead_id": state.lead_id,
                "project_id": state.project_id,
                "campaign_id": campaign_id,
                "email": lead_data["email"],
                "first_name": lead_data.get("first_name", ""),
                "last_name": lead_data.get("last_name", ""),
                "company": lead_data.get("company", ""),
                "phone": lead_data.get("phone", ""),
                "title": lead_data.get("title", ""),
                "website": lead_data.get("website", ""),
                "score": state.score or 0.0,
                "qualification_reason": state.qualification_reason,
                "processing_path": state.processing_path.value,
                "custom_variables": custom_vars
            }

            logger.info(f"Successfully built outreach payload for lead {state.lead_id}")
            return payload

        except Exception as e:
            logger.error(f"Error building outreach payload for lead {state.lead_id}: {str(e)}")
            raise

    def _extract_lead_data(self, state: LeadGraphState) -> Dict[str, Any]:
        """Extract and normalize lead data from enriched state"""
        enriched_data = state.enriched_data or {}

        # Extract email (required)
        email = enriched_data.get("email")
        if not email:
            raise ValueError("Email is required for outreach")

        # Extract and normalize name fields
        first_name = enriched_data.get("first_name", "")
        last_name = enriched_data.get("last_name", "")

        # Try to parse full name if individual names not available
        if not first_name and not last_name:
            full_name = enriched_data.get("name", "")
            if full_name:
                name_parts = full_name.strip().split()
                if len(name_parts) >= 1:
                    first_name = name_parts[0]
                if len(name_parts) >= 2:
                    last_name = " ".join(name_parts[1:])

        # Extract company information
        company = enriched_data.get("company", "")
        if not company:
            company = enriched_data.get("company_name", "")

        # Extract other fields
        phone = enriched_data.get("phone", "")
        title = enriched_data.get("title", "")
        if not title:
            title = enriched_data.get("job_title", "")

        website = enriched_data.get("website", "")
        if not website:
            website = enriched_data.get("company_website", "")

        return {
            "email": email.lower().strip(),
            "first_name": first_name.strip(),
            "last_name": last_name.strip(),
            "company": company.strip(),
            "phone": phone.strip(),
            "title": title.strip(),
            "website": website.strip()
        }

    def _validate_required_fields(self, lead_data: Dict[str, Any]) -> None:
        """Validate that all required fields are present"""
        missing_fields = []

        for field in self.required_fields:
            if not lead_data.get(field):
                missing_fields.append(field)

        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")

    def _build_custom_variables(
        self,
        state: LeadGraphState,
        custom_variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Build comprehensive custom variables for Smartlead"""
        enriched_data = state.enriched_data or {}

        # Core custom variables
        custom_vars = {
            # Lead identification
            "lead_id": state.lead_id,
            "project_id": state.project_id,

            # Qualification metrics
            "score": str(state.score or 0.0),
            "qualification_reason": state.qualification_reason or "",
            "processing_path": state.processing_path.value,
            "qualified_at": datetime.utcnow().isoformat(),

            # Company intelligence
            "company_size": enriched_data.get("company_size", ""),
            "company_industry": enriched_data.get("industry", ""),
            "company_revenue": enriched_data.get("revenue", ""),
            "company_location": enriched_data.get("location", ""),

            # Lead intelligence
            "seniority_level": enriched_data.get("seniority", ""),
            "department": enriched_data.get("department", ""),
            "linkedin_url": enriched_data.get("linkedin", ""),

            # Technical details
            "email_deliverability": str(enriched_data.get("deliverability_score", "")),
            "email_valid": str(enriched_data.get("email_valid", "")),
            "data_source": enriched_data.get("source", "enrichment"),

            # Workflow metadata
            "enriched_at": enriched_data.get("enriched_at", ""),
            "total_processing_time": str(state.total_processing_time or 0),
            "retry_count": str(state.retry_count)
        }

        # Add score breakdown if available
        if state.score_breakdown:
            for key, value in state.score_breakdown.items():
                custom_vars[f"score_{key}"] = str(value)

        # Add processing path specific variables
        if state.processing_path == ProcessingPath.FAST_TRACK:
            custom_vars["fast_track"] = "true"
            custom_vars["priority"] = "high"
        elif state.processing_path == ProcessingPath.AI_REVIEW:
            custom_vars["ai_reviewed"] = "true"
            custom_vars["edge_case"] = "true"

        # Merge with provided custom variables
        if custom_variables:
            custom_vars.update(custom_variables)

        # Clean up empty values
        custom_vars = {k: v for k, v in custom_vars.items() if v}

        return custom_vars

    def build_batch_payload(
        self,
        states: List[LeadGraphState],
        campaign_id: Optional[str] = None,
        custom_variables: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Build outreach payloads for multiple leads

        Args:
            states: List of lead graph states
            campaign_id: Target Smartlead campaign ID
            custom_variables: Additional custom variables for all leads

        Returns:
            List of payloads ready for batch processing
        """
        try:
            logger.info(f"Building batch outreach payload for {len(states)} leads")

            payloads = []
            failed_leads = []

            for state in states:
                try:
                    # Only process qualified leads
                    if not state.qualified:
                        logger.warning(f"Skipping unqualified lead {state.lead_id}")
                        continue

                    payload = self.build_payload(state, campaign_id, custom_variables)
                    payloads.append(payload)

                except Exception as e:
                    logger.error(f"Failed to build payload for lead {state.lead_id}: {str(e)}")
                    failed_leads.append({
                        "lead_id": state.lead_id,
                        "error": str(e)
                    })

            logger.info(f"Built {len(payloads)} payloads, {len(failed_leads)} failed")

            if failed_leads:
                logger.warning(f"Failed to build payloads for leads: {failed_leads}")

            return payloads

        except Exception as e:
            logger.error(f"Error building batch outreach payload: {str(e)}")
            raise

    def validate_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate outreach payload before sending to Smartlead

        Returns:
            Validation result with success status and any errors
        """
        try:
            errors = []
            warnings = []

            # Check required fields
            if not payload.get("email"):
                errors.append("Email is required")
            elif not self._is_valid_email(payload["email"]):
                errors.append("Invalid email format")

            if not payload.get("lead_id"):
                errors.append("Lead ID is required")

            # Check optional but recommended fields
            if not payload.get("first_name") and not payload.get("last_name"):
                warnings.append("No name information available")

            if not payload.get("company"):
                warnings.append("No company information available")

            if not payload.get("score") or payload["score"] == 0:
                warnings.append("No qualification score available")

            # Check custom variables
            custom_vars = payload.get("custom_variables", {})
            if not custom_vars:
                warnings.append("No custom variables available")

            return {
                "valid": len(errors) == 0,
                "errors": errors,
                "warnings": warnings,
                "lead_id": payload.get("lead_id"),
                "email": payload.get("email")
            }

        except Exception as e:
            return {
                "valid": False,
                "errors": [f"Validation error: {str(e)}"],
                "warnings": [],
                "lead_id": payload.get("lead_id", "unknown"),
                "email": payload.get("email", "unknown")
            }

    def _is_valid_email(self, email: str) -> bool:
        """Basic email validation"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email.strip().lower()))

    def get_payload_summary(self, payloads: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get summary statistics for a batch of payloads"""
        try:
            if not payloads:
                return {
                    "total_payloads": 0,
                    "valid_emails": 0,
                    "companies": 0,
                    "processing_paths": {},
                    "avg_score": 0.0
                }

            total = len(payloads)
            valid_emails = len([p for p in payloads if p.get("email")])
            companies = len(set([p.get("company", "").lower() for p in payloads if p.get("company")]))

            # Processing path distribution
            paths = {}
            scores = []

            for payload in payloads:
                path = payload.get("processing_path", "unknown")
                paths[path] = paths.get(path, 0) + 1

                score = payload.get("score", 0)
                if isinstance(score, (int, float)) and score > 0:
                    scores.append(score)

            avg_score = sum(scores) / len(scores) if scores else 0.0

            return {
                "total_payloads": total,
                "valid_emails": valid_emails,
                "companies": companies,
                "processing_paths": paths,
                "avg_score": round(avg_score, 2),
                "score_range": {
                    "min": min(scores) if scores else 0,
                    "max": max(scores) if scores else 0
                }
            }

        except Exception as e:
            logger.error(f"Error generating payload summary: {str(e)}")
            return {"error": str(e)}