"""
Core data models for metadata representation and privacy assessment.
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class PrivacyRiskLevel(str, Enum):
    """Privacy risk classification levels."""
    CRITICAL = "critical"  # 80-100: GPS, names, device IDs
    HIGH = "high"          # 60-79: Software versions, edit history
    MEDIUM = "medium"      # 40-59: Timestamps, camera settings
    LOW = "low"            # 0-39: Generic technical metadata
    NONE = "none"          # 0: No privacy concern


class MetadataCategory(str, Enum):
    """Metadata field categories for organization."""
    LOCATION = "location"
    IDENTITY = "identity"
    DEVICE = "device"
    SOFTWARE = "software"
    TEMPORAL = "temporal"
    TECHNICAL = "technical"
    CONTENT = "content"
    HISTORY = "history"
    THUMBNAIL = "thumbnail"
    CUSTOM = "custom"


class MetadataField(BaseModel):
    """Individual metadata field with privacy assessment."""
    key: str = Field(description="Metadata field name/tag")
    value: Any = Field(description="Field value")
    namespace: Optional[str] = Field(default=None, description="Namespace (EXIF, XMP, IPTC, etc.)")
    category: MetadataCategory = Field(default=MetadataCategory.CUSTOM)
    risk_level: PrivacyRiskLevel = Field(default=PrivacyRiskLevel.NONE)
    risk_score: int = Field(default=0, ge=0, le=100, description="0-100 privacy risk score")
    description: Optional[str] = Field(default=None, description="Human-readable explanation")
    sensitive: bool = Field(default=False, description="Contains PII or sensitive data")
    
    class Config:
        use_enum_values = True


class MetadataRecord(BaseModel):
    """Complete metadata record for a file."""
    file_path: str
    file_type: str
    file_size: int
    fields: List[MetadataField] = Field(default_factory=list)
    has_thumbnail: bool = Field(default=False)
    thumbnail_count: int = Field(default=0)
    overall_risk_score: int = Field(default=0, ge=0, le=100)
    overall_risk_level: PrivacyRiskLevel = Field(default=PrivacyRiskLevel.NONE)
    extraction_timestamp: datetime = Field(default_factory=datetime.now)
    warnings: List[str] = Field(default_factory=list)
    
    def get_fields_by_category(self, category: MetadataCategory) -> List[MetadataField]:
        """Get all fields in a specific category."""
        return [f for f in self.fields if f.category == category]
    
    def get_sensitive_fields(self) -> List[MetadataField]:
        """Get all fields marked as sensitive."""
        return [f for f in self.fields if f.sensitive]
    
    def get_high_risk_fields(self) -> List[MetadataField]:
        """Get all critical and high risk fields."""
        return [f for f in self.fields if f.risk_level in [PrivacyRiskLevel.CRITICAL, PrivacyRiskLevel.HIGH]]


class PrivacyRisk(BaseModel):
    """Detailed privacy risk assessment."""
    score: int = Field(ge=0, le=100)
    level: PrivacyRiskLevel
    critical_fields: List[str] = Field(default_factory=list)
    high_fields: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    pii_detected: bool = Field(default=False)
    location_exposed: bool = Field(default=False)
    identity_exposed: bool = Field(default=False)
    device_fingerprint: bool = Field(default=False)


class MetadataDiff(BaseModel):
    """Comparison between original and modified metadata."""
    file_path: str
    removed_fields: List[MetadataField] = Field(default_factory=list)
    modified_fields: List[tuple[MetadataField, MetadataField]] = Field(default_factory=list)  # (old, new)
    added_fields: List[MetadataField] = Field(default_factory=list)
    risk_reduction: int = Field(description="Risk score reduction (positive = improvement)")
    timestamp: datetime = Field(default_factory=datetime.now)


class BackupRecord(BaseModel):
    """Record of backed up file for restoration."""
    original_path: str
    backup_path: str
    backup_timestamp: datetime = Field(default_factory=datetime.now)
    original_hash: str = Field(description="SHA256 hash of original file")
    file_size: int
    metadata_snapshot: Dict[str, Any] = Field(default_factory=dict)


class ProcessingResult(BaseModel):
    """Result of a metadata processing operation."""
    file_path: str
    success: bool
    operation: str  # scan, clean, modify, restore
    changes_made: int = Field(default=0)
    backup_created: bool = Field(default=False)
    backup_path: Optional[str] = Field(default=None)
    risk_before: int = Field(default=0)
    risk_after: int = Field(default=0)
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    processing_time_ms: float = Field(default=0.0)
