"""
Document handler for Office formats (DOCX, PPTX, XLSX).
Extracts and modifies core properties and custom properties.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import zipfile

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

from .base import BaseHandler
from ..core.models import MetadataRecord, MetadataField, MetadataCategory, PrivacyRiskLevel


class DocumentHandler(BaseHandler):
    """Handler for Office documents (DOCX, PPTX, XLSX)."""
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.docx', '.pptx', '.xlsx', '.doc', '.ppt', '.xls']
    
    @property
    def format_name(self) -> str:
        return "Office Document"
    
    def extract_metadata(self, file_path: Path) -> MetadataRecord:
        """Extract metadata from Office documents."""
        record = MetadataRecord(
            file_path=str(file_path),
            file_type=self.format_name,
            file_size=file_path.stat().st_size,
        )
        
        # Try DOCX-specific extraction
        if file_path.suffix.lower() == '.docx' and DOCX_AVAILABLE:
            self._extract_docx_metadata(file_path, record)
        else:
            # Fallback to ZIP-based extraction for all Office formats
            self._extract_office_metadata_zip(file_path, record)
        
        # Calculate overall risk
        if record.fields:
            record.overall_risk_score = int(sum(f.risk_score for f in record.fields) / len(record.fields))
            
            if record.overall_risk_score >= 80:
                record.overall_risk_level = PrivacyRiskLevel.CRITICAL
            elif record.overall_risk_score >= 60:
                record.overall_risk_level = PrivacyRiskLevel.HIGH
            elif record.overall_risk_score >= 40:
                record.overall_risk_level = PrivacyRiskLevel.MEDIUM
            else:
                record.overall_risk_level = PrivacyRiskLevel.LOW
        
        return record
    
    def _extract_docx_metadata(self, file_path: Path, record: MetadataRecord):
        """Extract metadata using python-docx."""
        try:
            doc = Document(file_path)
            core_props = doc.core_properties
            
            # Extract core properties
            props = {
                'author': core_props.author,
                'category': core_props.category,
                'comments': core_props.comments,
                'content_status': core_props.content_status,
                'created': core_props.created,
                'identifier': core_props.identifier,
                'keywords': core_props.keywords,
                'language': core_props.language,
                'last_modified_by': core_props.last_modified_by,
                'last_printed': core_props.last_printed,
                'modified': core_props.modified,
                'revision': core_props.revision,
                'subject': core_props.subject,
                'title': core_props.title,
                'version': core_props.version,
            }
            
            for key, value in props.items():
                if value:
                    category, risk_level, risk_score, is_sensitive = self._categorize_field(key, value)
                    
                    field = MetadataField(
                        key=key,
                        value=str(value),
                        namespace="CoreProperties",
                        category=category,
                        risk_level=risk_level,
                        risk_score=risk_score,
                        sensitive=is_sensitive,
                        description=self._get_field_description(key),
                    )
                    record.fields.append(field)
        
        except Exception as e:
            record.warnings.append(f"Error extracting DOCX metadata: {str(e)}")
    
    def _extract_office_metadata_zip(self, file_path: Path, record: MetadataRecord):
        """Extract metadata by reading Office XML structure."""
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                # Check for core.xml (document properties)
                if 'docProps/core.xml' in zf.namelist():
                    core_xml = zf.read('docProps/core.xml').decode('utf-8')
                    
                    # Simple extraction (could use XML parser for better results)
                    if 'creator' in core_xml.lower():
                        field = MetadataField(
                            key="Creator",
                            value="<Present>",
                            namespace="CoreProperties",
                            category=MetadataCategory.IDENTITY,
                            risk_level=PrivacyRiskLevel.CRITICAL,
                            risk_score=90,
                            sensitive=True,
                            description="Document creator information",
                        )
                        record.fields.append(field)
                    
                    if 'lastmodifiedby' in core_xml.lower():
                        field = MetadataField(
                            key="LastModifiedBy",
                            value="<Present>",
                            namespace="CoreProperties",
                            category=MetadataCategory.IDENTITY,
                            risk_level=PrivacyRiskLevel.CRITICAL,
                            risk_score=90,
                            sensitive=True,
                            description="Last editor information",
                        )
                        record.fields.append(field)
                
                # Check for app.xml (application properties)
                if 'docProps/app.xml' in zf.namelist():
                    app_field = MetadataField(
                        key="Application",
                        value="<Present>",
                        namespace="AppProperties",
                        category=MetadataCategory.SOFTWARE,
                        risk_level=PrivacyRiskLevel.HIGH,
                        risk_score=65,
                        sensitive=False,
                        description="Application information",
                    )
                    record.fields.append(app_field)
                
                # Check for custom properties
                if 'docProps/custom.xml' in zf.namelist():
                    custom_field = MetadataField(
                        key="CustomProperties",
                        value="<Present>",
                        namespace="CustomProperties",
                        category=MetadataCategory.CUSTOM,
                        risk_level=PrivacyRiskLevel.MEDIUM,
                        risk_score=50,
                        sensitive=False,
                        description="Custom document properties",
                    )
                    record.fields.append(custom_field)
        
        except Exception as e:
            record.warnings.append(f"Error extracting Office metadata: {str(e)}")
    
    def modify_metadata(
        self,
        file_path: Path,
        fields_to_remove: List[str],
        fields_to_modify: Dict[str, Any],
    ) -> int:
        """Modify document metadata."""
        if file_path.suffix.lower() == '.docx' and DOCX_AVAILABLE:
            return self._modify_docx_metadata(file_path, fields_to_remove, fields_to_modify)
        else:
            raise NotImplementedError("Direct modification only supported for DOCX")
    
    def _modify_docx_metadata(
        self,
        file_path: Path,
        fields_to_remove: List[str],
        fields_to_modify: Dict[str, Any],
    ) -> int:
        """Modify DOCX metadata."""
        changes = 0
        
        try:
            doc = Document(file_path)
            core_props = doc.core_properties
            
            # Remove/clear specified fields
            for field_key in fields_to_remove:
                if hasattr(core_props, field_key):
                    setattr(core_props, field_key, None)
                    changes += 1
            
            # Modify specified fields
            for field_key, new_value in fields_to_modify.items():
                if hasattr(core_props, field_key):
                    setattr(core_props, field_key, new_value)
                    changes += 1
            
            # Save document
            doc.save(file_path)
        
        except Exception as e:
            raise RuntimeError(f"Failed to modify document metadata: {str(e)}")
        
        return changes
    
    def clean_metadata(
        self,
        file_path: Path,
        profile: Optional[str] = None,
    ) -> int:
        """Clean document metadata according to profile."""
        if file_path.suffix.lower() == '.docx' and DOCX_AVAILABLE:
            return self._clean_docx_metadata(file_path, profile)
        else:
            raise NotImplementedError("Cleaning only supported for DOCX")
    
    def _clean_docx_metadata(self, file_path: Path, profile: Optional[str]) -> int:
        """Clean DOCX metadata."""
        profile = profile or "safe"
        
        try:
            doc = Document(file_path)
            core_props = doc.core_properties
            
            changes = 0
            
            if profile in ["complete", "safe"]:
                # Clear sensitive properties
                sensitive_props = ['author', 'last_modified_by', 'comments', 
                                 'keywords', 'category', 'subject']
                
                for prop in sensitive_props:
                    if hasattr(core_props, prop) and getattr(core_props, prop):
                        setattr(core_props, prop, None)
                        changes += 1
            
            if profile == "complete":
                # Clear additional properties
                additional_props = ['title', 'revision', 'created', 'modified']
                
                for prop in additional_props:
                    if hasattr(core_props, prop) and getattr(core_props, prop):
                        setattr(core_props, prop, None)
                        changes += 1
            
            if changes > 0:
                doc.save(file_path)
            
            return changes
        
        except Exception as e:
            raise RuntimeError(f"Failed to clean document metadata: {str(e)}")
    
    def _get_field_description(self, field_name: str) -> str:
        """Get human-readable description for document metadata fields."""
        descriptions = {
            'author': 'Document author',
            'last_modified_by': 'Last person to edit document',
            'created': 'Document creation date',
            'modified': 'Last modification date',
            'title': 'Document title',
            'subject': 'Document subject',
            'keywords': 'Document keywords',
            'comments': 'Document comments',
            'category': 'Document category',
            'revision': 'Revision number',
            'last_printed': 'Last print date',
        }
        return descriptions.get(field_name, '')
