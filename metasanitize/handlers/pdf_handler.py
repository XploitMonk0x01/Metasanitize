"""
PDF document handler.
Extracts and modifies PDF metadata, XMP, and document properties.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    import PyPDF2
    from PyPDF2 import PdfReader, PdfWriter
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

try:
    import pikepdf
    PIKEPDF_AVAILABLE = True
except ImportError:
    PIKEPDF_AVAILABLE = False

from .base import BaseHandler
from ..core.models import MetadataRecord, MetadataField, MetadataCategory, PrivacyRiskLevel


class PDFHandler(BaseHandler):
    """Handler for PDF documents."""
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.pdf']
    
    @property
    def format_name(self) -> str:
        return "PDF Document"
    
    def extract_metadata(self, file_path: Path) -> MetadataRecord:
        """Extract PDF metadata including document info and XMP."""
        if not PYPDF2_AVAILABLE:
            raise ImportError("PyPDF2 required for PDF handling")
        
        record = MetadataRecord(
            file_path=str(file_path),
            file_type=self.format_name,
            file_size=file_path.stat().st_size,
        )
        
        try:
            with open(file_path, 'rb') as f:
                reader = PdfReader(f)
                
                # Extract document information
                if reader.metadata:
                    for key, value in reader.metadata.items():
                        # Clean key name (remove leading /)
                        clean_key = key.lstrip('/')
                        
                        # Categorize field
                        category, risk_level, risk_score, is_sensitive = self._categorize_field(clean_key, value)
                        
                        field = MetadataField(
                            key=clean_key,
                            value=str(value),
                            namespace="PDF",
                            category=category,
                            risk_level=risk_level,
                            risk_score=risk_score,
                            sensitive=is_sensitive,
                            description=self._get_field_description(clean_key),
                        )
                        record.fields.append(field)
                
                # Check for XMP metadata
                if hasattr(reader, 'xmp_metadata') and reader.xmp_metadata:
                    xmp_field = MetadataField(
                        key="XMP_Metadata",
                        value="Present",
                        namespace="XMP",
                        category=MetadataCategory.CUSTOM,
                        risk_level=PrivacyRiskLevel.MEDIUM,
                        risk_score=55,
                        description="Extended metadata present in XMP format",
                    )
                    record.fields.append(xmp_field)
                
                # Document statistics
                stats_field = MetadataField(
                    key="PageCount",
                    value=len(reader.pages),
                    namespace="PDF",
                    category=MetadataCategory.TECHNICAL,
                    risk_level=PrivacyRiskLevel.NONE,
                    risk_score=0,
                    description="Number of pages in document",
                )
                record.fields.append(stats_field)
        
        except Exception as e:
            record.warnings.append(f"Error extracting PDF metadata: {str(e)}")
        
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
    
    def modify_metadata(
        self,
        file_path: Path,
        fields_to_remove: List[str],
        fields_to_modify: Dict[str, Any],
    ) -> int:
        """Modify PDF metadata."""
        if not PYPDF2_AVAILABLE:
            raise ImportError("PyPDF2 required for PDF handling")
        
        changes = 0
        
        try:
            reader = PdfReader(file_path)
            writer = PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
            
            # Get existing metadata
            metadata = {}
            if reader.metadata:
                metadata = {k.lstrip('/'): v for k, v in reader.metadata.items()}
            
            # Remove specified fields
            for field_key in fields_to_remove:
                if field_key in metadata:
                    del metadata[field_key]
                    changes += 1
            
            # Modify specified fields
            for field_key, new_value in fields_to_modify.items():
                metadata[field_key] = new_value
                changes += 1
            
            # Add metadata back (with / prefix)
            metadata_dict = {f'/{k}': v for k, v in metadata.items()}
            writer.add_metadata(metadata_dict)
            
            # Write to file
            with open(file_path, 'wb') as f:
                writer.write(f)
        
        except Exception as e:
            raise RuntimeError(f"Failed to modify PDF metadata: {str(e)}")
        
        return changes
    
    def clean_metadata(
        self,
        file_path: Path,
        profile: Optional[str] = None,
    ) -> int:
        """Clean PDF metadata according to profile."""
        if PIKEPDF_AVAILABLE:
            return self._clean_with_pikepdf(file_path, profile)
        elif PYPDF2_AVAILABLE:
            return self._clean_with_pypdf2(file_path, profile)
        else:
            raise ImportError("pikepdf or PyPDF2 required for PDF handling")
    
    def _clean_with_pypdf2(self, file_path: Path, profile: Optional[str]) -> int:
        """Clean PDF metadata using PyPDF2."""
        profile = profile or "safe"
        
        try:
            reader = PdfReader(file_path)
            writer = PdfWriter()
            
            # Copy all pages
            for page in reader.pages:
                writer.add_page(page)
            
            if profile == "complete":
                # Don't add any metadata
                pass
            
            elif profile in ["safe", "minimal"]:
                # Add minimal metadata
                writer.add_metadata({
                    '/Producer': 'MetaSanitize',
                })
            
            # Write cleaned PDF
            with open(file_path, 'wb') as f:
                writer.write(f)
            
            return 1
        
        except Exception as e:
            raise RuntimeError(f"Failed to clean PDF metadata: {str(e)}")
    
    def _clean_with_pikepdf(self, file_path: Path, profile: Optional[str]) -> int:
        """Clean PDF metadata using pikepdf (more thorough)."""
        profile = profile or "safe"
        
        try:
            with pikepdf.open(file_path, allow_overwriting_input=True) as pdf:
                # Remove document info
                if profile == "complete":
                    with pdf.open_metadata() as meta:
                        meta.clear()
                    pdf.save(file_path)
                    return 1
                
                elif profile == "safe":
                    # Remove sensitive fields
                    with pdf.open_metadata() as meta:
                        sensitive_keys = ['dc:creator', 'dc:publisher', 'pdf:Producer', 
                                        'xmp:CreatorTool', 'xmp:MetadataDate', 
                                        'xmp:ModifyDate', 'xmp:CreateDate']
                        
                        changes = 0
                        for key in sensitive_keys:
                            try:
                                if key in meta:
                                    del meta[key]
                                    changes += 1
                            except Exception:
                                pass
                    
                    pdf.save(file_path)
                    return changes
        
        except Exception as e:
            raise RuntimeError(f"Failed to clean PDF metadata: {str(e)}")
        
        return 0
    
    def _get_field_description(self, field_name: str) -> str:
        """Get human-readable description for PDF metadata fields."""
        descriptions = {
            'Title': 'Document title',
            'Author': 'Document author',
            'Subject': 'Document subject',
            'Creator': 'Application that created the document',
            'Producer': 'Application that produced the PDF',
            'CreationDate': 'Date document was created',
            'ModDate': 'Date document was last modified',
            'Keywords': 'Document keywords',
            'Company': 'Company name',
            'SourceModified': 'Source modification date',
        }
        return descriptions.get(field_name, '')
