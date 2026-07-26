import uuid

def generate_id() -> str:
    """Generate a canonical UUID4 string for all aggregate roots."""
    return str(uuid.uuid4())
