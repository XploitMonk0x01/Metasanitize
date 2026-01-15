"""
Audio file handler (MP3, WAV, FLAC).
Handles ID3, Vorbis Comments, and other audio metadata.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    from mutagen import File as MutagenFile
    from mutagen.id3 import ID3
    from mutagen.mp3 import MP3
    from mutagen.flac import FLAC
    from mutagen.wave import WAVE
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False

from .base import BaseHandler
from ..core.models import MetadataRecord, MetadataField, MetadataCategory, PrivacyRiskLevel


class AudioHandler(BaseHandler):
    """Handler for audio files (MP3, WAV, FLAC)."""
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.mp3', '.wav', '.flac', '.m4a', '.ogg', '.opus']
    
    @property
    def format_name(self) -> str:
        return "Audio File"
    
    def extract_metadata(self, file_path: Path) -> MetadataRecord:
        """Extract audio metadata (ID3, Vorbis Comments, etc.)."""
        if not MUTAGEN_AVAILABLE:
            raise ImportError("mutagen required for audio handling")
        
        record = MetadataRecord(
            file_path=str(file_path),
            file_type=self.format_name,
            file_size=file_path.stat().st_size,
        )
        
        try:
            audio = MutagenFile(file_path)
            
            if audio is None:
                record.warnings.append("Could not parse audio file")
                return record
            
            # Extract tags
            if audio.tags:
                for key, value in audio.tags.items():
                    # Convert value to string
                    if isinstance(value, list):
                        value_str = ', '.join(str(v) for v in value)
                    else:
                        value_str = str(value)
                    
                    # Categorize field
                    category, risk_level, risk_score, is_sensitive = self._categorize_field(key, value_str)
                    
                    field = MetadataField(
                        key=key,
                        value=value_str,
                        namespace="Audio",
                        category=category,
                        risk_level=risk_level,
                        risk_score=risk_score,
                        sensitive=is_sensitive,
                        description=self._get_field_description(key),
                    )
                    record.fields.append(field)
            
            # Add technical info
            if hasattr(audio.info, 'length'):
                tech_field = MetadataField(
                    key="Duration",
                    value=f"{audio.info.length:.2f} seconds",
                    namespace="Technical",
                    category=MetadataCategory.TECHNICAL,
                    risk_level=PrivacyRiskLevel.NONE,
                    risk_score=0,
                    description="Audio duration",
                )
                record.fields.append(tech_field)
            
            if hasattr(audio.info, 'bitrate'):
                bitrate_field = MetadataField(
                    key="Bitrate",
                    value=f"{audio.info.bitrate} bps",
                    namespace="Technical",
                    category=MetadataCategory.TECHNICAL,
                    risk_level=PrivacyRiskLevel.NONE,
                    risk_score=0,
                    description="Audio bitrate",
                )
                record.fields.append(bitrate_field)
        
        except Exception as e:
            record.warnings.append(f"Error extracting audio metadata: {str(e)}")
        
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
        """Modify audio metadata."""
        if not MUTAGEN_AVAILABLE:
            raise ImportError("mutagen required for audio handling")
        
        changes = 0
        
        try:
            audio = MutagenFile(file_path)
            
            if audio is None or audio.tags is None:
                return 0
            
            # Remove specified fields
            for field_key in fields_to_remove:
                if field_key in audio.tags:
                    del audio.tags[field_key]
                    changes += 1
            
            # Modify specified fields
            for field_key, new_value in fields_to_modify.items():
                audio.tags[field_key] = new_value
                changes += 1
            
            # Save changes
            audio.save()
        
        except Exception as e:
            raise RuntimeError(f"Failed to modify audio metadata: {str(e)}")
        
        return changes
    
    def clean_metadata(
        self,
        file_path: Path,
        profile: Optional[str] = None,
    ) -> int:
        """Clean audio metadata according to profile."""
        if not MUTAGEN_AVAILABLE:
            raise ImportError("mutagen required for audio handling")
        
        profile = profile or "safe"
        
        try:
            audio = MutagenFile(file_path)
            
            if audio is None:
                return 0
            
            if profile == "complete":
                # Remove all tags
                if audio.tags:
                    audio.delete()
                    return 1
            
            elif profile == "safe":
                # Remove sensitive fields
                if audio.tags:
                    sensitive_tags = ['artist', 'albumartist', 'composer', 'publisher', 
                                    'copyright', 'encodedby', 'comment', 'description',
                                    'TCOM', 'TENC', 'TCOP', 'TPE1', 'TPE2', 'COMM']
                    
                    changes = 0
                    for tag in sensitive_tags:
                        # Try both lowercase and uppercase versions
                        for tag_variant in [tag, tag.upper(), tag.lower()]:
                            if tag_variant in audio.tags:
                                del audio.tags[tag_variant]
                                changes += 1
                    
                    if changes > 0:
                        audio.save()
                    
                    return changes
            
            elif profile == "minimal":
                # Keep only title and basic technical data
                if audio.tags:
                    keep_tags = ['title', 'TIT2']
                    tags_to_remove = [k for k in audio.tags.keys() 
                                    if k.lower() not in [t.lower() for t in keep_tags]]
                    
                    for tag in tags_to_remove:
                        del audio.tags[tag]
                    
                    audio.save()
                    return len(tags_to_remove)
        
        except Exception as e:
            raise RuntimeError(f"Failed to clean audio metadata: {str(e)}")
        
        return 0
    
    def _get_field_description(self, field_name: str) -> str:
        """Get human-readable description for audio metadata fields."""
        descriptions = {
            'artist': 'Artist name',
            'albumartist': 'Album artist',
            'title': 'Track title',
            'album': 'Album name',
            'date': 'Release date',
            'genre': 'Music genre',
            'composer': 'Composer name',
            'copyright': 'Copyright information',
            'encodedby': 'Encoder software/person',
            'comment': 'User comment',
            'publisher': 'Publisher name',
        }
        return descriptions.get(field_name.lower(), '')
