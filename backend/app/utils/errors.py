from typing import Optional, Dict, Any

class AppException(Exception):
    """Base application exception"""

    def __init__(self, message: str, code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)

class NotFoundError(AppException):
    """Resource not found error"""

    def __init__(self, resource: str, identifier: str):
        super().__init__(
            message=f"{resource} with id '{identifier}' not found",
            code="NOT_FOUND",
            details={"resource": resource, "identifier": identifier}
        )

class ValidationError(AppException):
    """Data validation error"""

    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            details={"field": field} if field else {}
        )

class EnrichmentError(AppException):
    """Lead enrichment error"""

    def __init__(self, message: str, lead_id: str):
        super().__init__(
            message=f"Enrichment failed for lead {lead_id}: {message}",
            code="ENRICHMENT_ERROR",
            details={"lead_id": lead_id}
        )

class OutreachError(AppException):
    """Outreach operation error"""

    def __init__(self, message: str, lead_id: Optional[str] = None):
        super().__init__(
            message=f"Outreach failed: {message}",
            code="OUTREACH_ERROR",
            details={"lead_id": lead_id} if lead_id else {}
        )

class ExternalServiceError(AppException):
    """External service integration error"""

    def __init__(self, service: str, message: str):
        super().__init__(
            message=f"{service} service error: {message}",
            code="EXTERNAL_SERVICE_ERROR",
            details={"service": service}
        )