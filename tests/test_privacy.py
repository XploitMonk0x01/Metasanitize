"""
Tests for privacy analyzer.
"""

import pytest
from metasanitize.privacy.analyzer import PrivacyAnalyzer
from metasanitize.core.models import (
    MetadataRecord,
    MetadataField,
    MetadataCategory,
    PrivacyRiskLevel,
)


class TestPrivacyAnalyzer:
    """Test cases for PrivacyAnalyzer."""
    
    def test_analyzer_initialization(self):
        """Test analyzer initializes correctly."""
        analyzer = PrivacyAnalyzer()
        assert analyzer is not None
        assert analyzer.CATEGORY_WEIGHTS is not None
    
    def test_empty_record_analysis(self):
        """Test analysis of record with no metadata."""
        analyzer = PrivacyAnalyzer()
        record = MetadataRecord(
            file_path="test.jpg",
            file_type="Image",
            file_size=1000,
            fields=[],
        )
        
        risk = analyzer.analyze(record)
        
        assert risk.score == 0
        assert risk.level == PrivacyRiskLevel.NONE
        assert len(risk.recommendations) >= 0
    
    def test_critical_risk_detection(self):
        """Test detection of critical privacy risks."""
        analyzer = PrivacyAnalyzer()
        
        # Create record with GPS data
        record = MetadataRecord(
            file_path="test.jpg",
            file_type="Image",
            file_size=1000,
            fields=[
                MetadataField(
                    key="GPSLatitude",
                    value="40.7128",
                    namespace="GPS",
                    category=MetadataCategory.LOCATION,
                    risk_level=PrivacyRiskLevel.CRITICAL,
                    risk_score=95,
                    sensitive=True,
                ),
                MetadataField(
                    key="GPSLongitude",
                    value="-74.0060",
                    namespace="GPS",
                    category=MetadataCategory.LOCATION,
                    risk_level=PrivacyRiskLevel.CRITICAL,
                    risk_score=95,
                    sensitive=True,
                ),
            ],
        )
        
        risk = analyzer.analyze(record)
        
        assert risk.score >= 80
        assert risk.level == PrivacyRiskLevel.CRITICAL
        assert risk.location_exposed is True
        assert "GPSLatitude" in risk.critical_fields
        assert "GPSLongitude" in risk.critical_fields
    
    def test_identity_exposure_detection(self):
        """Test detection of identity information."""
        analyzer = PrivacyAnalyzer()
        
        record = MetadataRecord(
            file_path="test.pdf",
            file_type="PDF",
            file_size=5000,
            fields=[
                MetadataField(
                    key="Author",
                    value="John Doe",
                    namespace="PDF",
                    category=MetadataCategory.IDENTITY,
                    risk_level=PrivacyRiskLevel.CRITICAL,
                    risk_score=90,
                    sensitive=True,
                ),
            ],
        )
        
        risk = analyzer.analyze(record)
        
        assert risk.identity_exposed is True
        assert risk.pii_detected is True
    
    def test_low_risk_technical_metadata(self):
        """Test that technical metadata is low risk."""
        analyzer = PrivacyAnalyzer()
        
        record = MetadataRecord(
            file_path="test.jpg",
            file_type="Image",
            file_size=1000,
            fields=[
                MetadataField(
                    key="ImageWidth",
                    value="1920",
                    namespace="EXIF",
                    category=MetadataCategory.TECHNICAL,
                    risk_level=PrivacyRiskLevel.LOW,
                    risk_score=10,
                    sensitive=False,
                ),
                MetadataField(
                    key="ImageHeight",
                    value="1080",
                    namespace="EXIF",
                    category=MetadataCategory.TECHNICAL,
                    risk_level=PrivacyRiskLevel.LOW,
                    risk_score=10,
                    sensitive=False,
                ),
            ],
        )
        
        risk = analyzer.analyze(record)
        
        assert risk.score < 40
        assert risk.level in [PrivacyRiskLevel.LOW, PrivacyRiskLevel.NONE]
    
    def test_diff_generation(self):
        """Test metadata diff generation."""
        analyzer = PrivacyAnalyzer()
        
        # Before: with GPS
        before = MetadataRecord(
            file_path="test.jpg",
            file_type="Image",
            file_size=1000,
            fields=[
                MetadataField(
                    key="GPSLatitude",
                    value="40.7128",
                    namespace="GPS",
                    category=MetadataCategory.LOCATION,
                    risk_level=PrivacyRiskLevel.CRITICAL,
                    risk_score=95,
                ),
            ],
        )
        before.overall_risk_score = 95
        
        # After: GPS removed
        after = MetadataRecord(
            file_path="test.jpg",
            file_type="Image",
            file_size=1000,
            fields=[],
        )
        after.overall_risk_score = 0
        
        diff = analyzer.compare(before, after)
        
        assert len(diff.removed_fields) == 1
        assert diff.removed_fields[0].key == "GPSLatitude"
        assert diff.risk_reduction == 95


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
