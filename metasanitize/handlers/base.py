"""
Base handler class for format-specific metadata operations.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, List, Optional

from ..core.models import MetadataRecord, MetadataField


class BaseHandler(ABC):
    """
    Abstract base class for format-specific metadata handlers.
    Each file format (JPG, PDF, MP3, etc.) implements this interface.
    """
    
    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """Return list of supported file extensions (e.g., ['.jpg', '.jpeg'])."""
        pass
    
    @property
    @abstractmethod
    def format_name(self) -> str:
        """Return human-readable format name (e.g., 'JPEG Image')."""
        pass
    
    @abstractmethod
    def extract_metadata(self, file_path: Path) -> MetadataRecord:
        """
        Extract all metadata from file.
        
        Args:
            file_path: Path to file
            
        Returns:
            MetadataRecord containing all extracted metadata
        """
        pass
    
    @abstractmethod
    def modify_metadata(
        self,
        file_path: Path,
        fields_to_remove: List[str],
        fields_to_modify: Dict[str, Any],
    ) -> int:
        """
        Modify metadata in file.
        
        Args:
            file_path: Path to file
            fields_to_remove: List of field keys to remove
            fields_to_modify: Dict of {field_key: new_value}
            
        Returns:
            Number of changes made
        """
        pass
    
    @abstractmethod
    def clean_metadata(
        self,
        file_path: Path,
        profile: Optional[str] = None,
    ) -> int:
        """
        Clean/strip metadata according to profile.
        
        Args:
            file_path: Path to file
            profile: Cleaning profile ('safe', 'minimal', 'complete')
            
        Returns:
            Number of fields removed
        """
        pass
    
    def supports_file(self, file_path: Path) -> bool:
        """Check if handler supports this file."""
        return file_path.suffix.lower() in self.supported_extensions
    
    def _categorize_field(self, key: str, value: Any) -> tuple:
        """
        Categorize field and assess privacy risk.
        Returns (category, risk_level, risk_score, is_sensitive)
        """
        from ..core.models import MetadataCategory, PrivacyRiskLevel
        
        key_lower = key.lower()
        
        # Location data
        if any(term in key_lower for term in ['gps', 'location', 'latitude', 'longitude', 'altitude', 'coordinates']):
            return (MetadataCategory.LOCATION, PrivacyRiskLevel.CRITICAL, 95, True)
        
        # Identity
        if any(term in key_lower for term in ['author', 'creator', 'artist', 'owner', 'copyright', 'by-line', 'writer', 'user']):
            return (MetadataCategory.IDENTITY, PrivacyRiskLevel.CRITICAL, 90, True)
        
        # Device identification
        if any(term in key_lower for term in ['device', 'serial', 'camera', 'lens', 'model', 'make', 'uuid', 'id', 'imei']):
            return (MetadataCategory.DEVICE, PrivacyRiskLevel.HIGH, 75, True)
        
        # Software/history
        if any(term in key_lower for term in ['software', 'version', 'application', 'program', 'tool', 'history', 'edited', 'modified']):
            return (MetadataCategory.SOFTWARE, PrivacyRiskLevel.HIGH, 65, False)
        
        # Timestamps
        if any(term in key_lower for term in ['date', 'time', 'created', 'modified', 'timestamp']):
            return (MetadataCategory.TEMPORAL, PrivacyRiskLevel.MEDIUM, 50, False)
        
        # Thumbnails
        if any(term in key_lower for term in ['thumbnail', 'preview', 'thumb']):
            return (MetadataCategory.THUMBNAIL, PrivacyRiskLevel.HIGH, 70, False)
        
        # Default: technical metadata
        return (MetadataCategory.TECHNICAL, PrivacyRiskLevel.LOW, 20, False)
