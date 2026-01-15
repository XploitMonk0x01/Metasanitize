"""
MetaSanitize - Privacy-Focused Metadata Extraction and Sanitization Tool

A comprehensive tool for extracting, analyzing, and safely modifying file metadata
across images, documents, audio, and video formats.
"""

__version__ = "0.1.0"
__author__ = "Security Engineering Team"

from .core.engine import MetadataEngine
from .core.models import MetadataField, MetadataRecord, PrivacyRisk
from .privacy.analyzer import PrivacyAnalyzer
from .profiles.generator import DummyMetadataGenerator

__all__ = [
    "MetadataEngine",
    "MetadataField",
    "MetadataRecord",
    "PrivacyRisk",
    "PrivacyAnalyzer",
    "DummyMetadataGenerator",
]
