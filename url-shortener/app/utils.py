import re
import random
import string
from urllib.parse import urlparse
from typing import Optional

def validate_url(url: str) -> bool:
    """
    Validate if the provided string is a valid URL.
    
    Args:
        url: The URL string to validate
        
    Returns:
        bool: True if valid URL, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    # Basic URL pattern validation
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    if not url_pattern.match(url):
        return False
    
    # Additional validation using urlparse
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False

def generate_short_code(length: int = 6) -> str:
    """
    Generate a random alphanumeric short code.
    
    Args:
        length: Length of the short code (default: 6)
        
    Returns:
        str: Random alphanumeric string
    """
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def generate_unique_short_code(existing_codes: set, length: int = 6) -> str:
    """
    Generate a unique short code that doesn't exist in the provided set.
    
    Args:
        existing_codes: Set of existing short codes to avoid
        length: Length of the short code (default: 6)
        
    Returns:
        str: Unique short code
    """
    max_attempts = 100  # Prevent infinite loops
    attempts = 0
    
    while attempts < max_attempts:
        short_code = generate_short_code(length)
        if short_code not in existing_codes:
            return short_code
        attempts += 1
    
    # If we can't find a unique code after max attempts, 
    # increase length and try again
    return generate_short_code(length + 1)