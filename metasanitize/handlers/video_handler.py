"""
Video file handler (MP4, MOV, AVI).
Extracts and modifies video metadata and container properties.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    from pymediainfo import MediaInfo
    MEDIAINFO_AVAILABLE = True
except ImportError:
    MEDIAINFO_AVAILABLE = False

from .base import BaseHandler
from ..core.models import MetadataRecord, MetadataField, MetadataCategory, PrivacyRiskLevel


class VideoHandler(BaseHandler):
    """Handler for video files (MP4, MOV, AVI)."""
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.mp4', '.mov', '.avi', '.mkv', '.m4v', '.webm']
    
    @property
    def format_name(self) -> str:
        return "Video File"
    
    def extract_metadata(self, file_path: Path) -> MetadataRecord:
        """Extract video metadata."""
        if not MEDIAINFO_AVAILABLE:
            raise ImportError("pymediainfo required for video handling")
        
        record = MetadataRecord(
            file_path=str(file_path),
            file_type=self.format_name,
            file_size=file_path.stat().st_size,
        )
        
        try:
            media_info = MediaInfo.parse(file_path)
            
            for track in media_info.tracks:
                # Extract track metadata
                track_data = track.to_data()
                
                for key, value in track_data.items():
                    if value and key not in ['track_type', 'count', 'stream_identifier']:
                        category, risk_level, risk_score, is_sensitive = self._categorize_field(key, value)
                        
                        field = MetadataField(
                            key=key,
                            value=str(value),
                            namespace=f"Video_{track.track_type}",
                            category=category,
                            risk_level=risk_level,
                            risk_score=risk_score,
                            sensitive=is_sensitive,
                            description=self._get_field_description(key),
                        )
                        record.fields.append(field)
        
        except Exception as e:
            record.warnings.append(f"Error extracting video metadata: {str(e)}")
        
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
        """Modify video metadata."""
        # Video metadata modification is complex and format-dependent
        # This would require format-specific tools (ffmpeg, MP4Box, etc.)
        raise NotImplementedError(
            "Video metadata modification requires external tools like ffmpeg. "
            "Use clean_metadata() instead or process with ffmpeg directly."
        )
    
    def clean_metadata(
        self,
        file_path: Path,
        profile: Optional[str] = None,
    ) -> int:
        """Clean video metadata (requires ffmpeg)."""
        # This would typically require ffmpeg
        # Example command: ffmpeg -i input.mp4 -map_metadata -1 -c copy output.mp4
        raise NotImplementedError(
            "Video metadata cleaning requires ffmpeg. "
            "Install ffmpeg and run: ffmpeg -i input.mp4 -map_metadata -1 -c copy output.mp4"
        )
    
    def _get_field_description(self, field_name: str) -> str:
        """Get human-readable description for video metadata fields."""
        descriptions = {
            'duration': 'Video duration',
            'width': 'Video width in pixels',
            'height': 'Video height in pixels',
            'format': 'Video format/codec',
            'frame_rate': 'Frames per second',
            'bit_rate': 'Video bitrate',
            'encoded_date': 'Date video was encoded',
            'tagged_date': 'Date metadata was tagged',
            'writing_application': 'Software used to create video',
            'writing_library': 'Library used for encoding',
        }
        return descriptions.get(field_name, '')
