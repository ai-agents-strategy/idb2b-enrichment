import uuid

def generate_id() -> str:
    """Generate a unique ID"""
    return str(uuid.uuid4())

def generate_short_id() -> str:
    """Generate a shorter unique ID"""
    return str(uuid.uuid4()).split('-')[0]

def is_valid_uuid(value: str) -> bool:
    """Check if a string is a valid UUID"""
    try:
        uuid.UUID(value)
        return True
    except (ValueError, TypeError):
        return False