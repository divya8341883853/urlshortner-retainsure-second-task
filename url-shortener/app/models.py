import time
from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class URLMapping:
    """Data class to store URL mapping information"""
    original_url: str
    short_code: str
    created_at: datetime
    clicks: int = 0

class URLShortener:
    """In-memory storage for URL mappings"""
    
    def __init__(self):
        self.mappings: Dict[str, URLMapping] = {}
    
    def create_mapping(self, original_url: str, short_code: str) -> URLMapping:
        """Create a new URL mapping"""
        mapping = URLMapping(
            original_url=original_url,
            short_code=short_code,
            created_at=datetime.now()
        )
        self.mappings[short_code] = mapping
        return mapping
    
    def get_mapping(self, short_code: str) -> Optional[URLMapping]:
        """Get URL mapping by short code"""
        return self.mappings.get(short_code)
    
    def increment_clicks(self, short_code: str) -> bool:
        """Increment click count for a short code"""
        mapping = self.mappings.get(short_code)
        if mapping:
            mapping.clicks += 1
            return True
        return False
    
    def get_all_mappings(self) -> Dict[str, URLMapping]:
        """Get all URL mappings (for testing/debugging)"""
        return self.mappings.copy()

# Global instance
url_shortener = URLShortener()