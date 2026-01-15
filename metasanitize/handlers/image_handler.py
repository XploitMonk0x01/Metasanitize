"""
Image format handler (JPEG, PNG, HEIC, WebP).
Handles EXIF, XMP, IPTC metadata and thumbnails.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import io

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    import piexif
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from .base import BaseHandler
from ..core.models import MetadataRecord, MetadataField, MetadataCategory, PrivacyRiskLevel


class ImageHandler(BaseHandler):
    """Handler for image files (JPEG, PNG, HEIC, WebP)."""
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.jpg', '.jpeg', '.png', '.heic', '.webp', '.tiff', '.tif']
    
    @property
    def format_name(self) -> str:
        return "Image File"
    
    def extract_metadata(self, file_path: Path) -> MetadataRecord:
        """Extract EXIF, XMP, IPTC metadata from image."""
        if not PIL_AVAILABLE:
            raise ImportError("Pillow and piexif required for image handling")
        
        record = MetadataRecord(
            file_path=str(file_path),
            file_type=self.format_name,
            file_size=file_path.stat().st_size,
        )
        
        try:
            with Image.open(file_path) as img:
                # Extract EXIF data
                exif_data = img.getexif()
                if exif_data:
                    self._extract_exif(exif_data, record)
                
                # Check for thumbnail
                if hasattr(img, 'thumbnail'):
                    try:
                        # Try to extract thumbnail
                        exif_dict = piexif.load(str(file_path))
                        if '1st' in exif_dict and exif_dict['1st']:
                            record.has_thumbnail = True
                            record.thumbnail_count = 1
                            
                            # Add thumbnail field
                            thumb_field = MetadataField(
                                key="EmbeddedThumbnail",
                                value="Present",
                                namespace="EXIF",
                                category=MetadataCategory.THUMBNAIL,
                                risk_level=PrivacyRiskLevel.HIGH,
                                risk_score=70,
                                description="Embedded thumbnail may contain original unmodified image data",
                                sensitive=True,
                            )
                            record.fields.append(thumb_field)
                    except Exception:
                        pass
                
                # Extract XMP data if present
                if hasattr(img, 'info') and 'xmp' in img.info:
                    xmp_field = MetadataField(
                        key="XMP",
                        value="Present",
                        namespace="XMP",
                        category=MetadataCategory.CUSTOM,
                        risk_level=PrivacyRiskLevel.MEDIUM,
                        risk_score=50,
                        description="XMP metadata present",
                    )
                    record.fields.append(xmp_field)
        
        except Exception as e:
            record.warnings.append(f"Error extracting metadata: {str(e)}")
        
        # Calculate overall risk
        if record.fields:
            record.overall_risk_score = int(sum(f.risk_score for f in record.fields) / len(record.fields))
            
            # Set risk level based on score
            if record.overall_risk_score >= 80:
                record.overall_risk_level = PrivacyRiskLevel.CRITICAL
            elif record.overall_risk_score >= 60:
                record.overall_risk_level = PrivacyRiskLevel.HIGH
            elif record.overall_risk_score >= 40:
                record.overall_risk_level = PrivacyRiskLevel.MEDIUM
            else:
                record.overall_risk_level = PrivacyRiskLevel.LOW
        
        return record
    
    def _extract_exif(self, exif_data, record: MetadataRecord):
        """Extract and categorize EXIF data."""
        for tag_id, value in exif_data.items():
            tag_name = TAGS.get(tag_id, f"Tag_{tag_id}")
            
            # Skip binary data that's too large
            if isinstance(value, bytes) and len(value) > 1000:
                value = f"<{len(value)} bytes>"
            
            # Categorize and assess risk
            category, risk_level, risk_score, is_sensitive = self._categorize_field(tag_name, value)
            
            # Special handling for GPS data
            if tag_name == "GPSInfo" and isinstance(value, dict):
                self._extract_gps(value, record)
                continue
            
            field = MetadataField(
                key=tag_name,
                value=str(value),
                namespace="EXIF",
                category=category,
                risk_level=risk_level,
                risk_score=risk_score,
                sensitive=is_sensitive,
                description=self._get_field_description(tag_name),
            )
            record.fields.append(field)
    
    def _extract_gps(self, gps_data: Dict, record: MetadataRecord):
        """Extract GPS coordinates from EXIF GPS info."""
        for tag_id, value in gps_data.items():
            tag_name = GPSTAGS.get(tag_id, f"GPS_{tag_id}")
            
            field = MetadataField(
                key=tag_name,
                value=str(value),
                namespace="GPS",
                category=MetadataCategory.LOCATION,
                risk_level=PrivacyRiskLevel.CRITICAL,
                risk_score=95,
                sensitive=True,
                description="GPS location data - reveals exact photo location",
            )
            record.fields.append(field)
    
    def modify_metadata(
        self,
        file_path: Path,
        fields_to_remove: List[str],
        fields_to_modify: Dict[str, Any],
    ) -> int:
        """Modify EXIF metadata in image."""
        if not PIL_AVAILABLE:
            raise ImportError("Pillow and piexif required for image handling")
        
        changes = 0
        
        try:
            # Load EXIF data
            exif_dict = piexif.load(str(file_path))
            
            # Remove specified fields
            for field_key in fields_to_remove:
                removed = self._remove_exif_field(exif_dict, field_key)
                if removed:
                    changes += 1
            
            # Modify specified fields
            for field_key, new_value in fields_to_modify.items():
                modified = self._modify_exif_field(exif_dict, field_key, new_value)
                if modified:
                    changes += 1
            
            # Save modified EXIF
            exif_bytes = piexif.dump(exif_dict)
            
            # Re-save image with new EXIF
            with Image.open(file_path) as img:
                img.save(file_path, exif=exif_bytes)
        
        except Exception as e:
            raise RuntimeError(f"Failed to modify metadata: {str(e)}")
        
        return changes
    
    def clean_metadata(
        self,
        file_path: Path,
        profile: Optional[str] = None,
    ) -> int:
        """Clean image metadata according to profile."""
        if not PIL_AVAILABLE:
            raise ImportError("Pillow and piexif required for image handling")
        
        profile = profile or "safe"
        changes = 0
        
        try:
            if profile == "complete":
                # Remove all metadata by re-saving without EXIF
                with Image.open(file_path) as img:
                    # Load image into memory
                    img_data = img.copy()
                    img_format = img.format or 'JPEG'
                    
                # Save without any metadata
                img_data.save(file_path, format=img_format, quality=95, optimize=True)
                return 1
            
            elif profile == "safe":
                # Load EXIF data
                try:
                    exif_dict = piexif.load(str(file_path))
                except Exception:
                    # If EXIF can't be loaded, just strip all metadata
                    with Image.open(file_path) as img:
                        img_data = img.copy()
                        img_format = img.format or 'JPEG'
                    img_data.save(file_path, format=img_format, quality=95, optimize=True)
                    return 1
                
                # Remove GPS
                if 'GPS' in exif_dict and exif_dict['GPS']:
                    exif_dict['GPS'] = {}
                    changes += 1
                
                # Remove thumbnail
                if '1st' in exif_dict and exif_dict['1st']:
                    exif_dict['1st'] = {}
                    changes += 1
                
                # Remove sensitive EXIF fields
                sensitive_tags = ['Artist', 'Copyright', 'Make', 'Model', 'Software', 'DateTime', 
                                'DateTimeOriginal', 'DateTimeDigitized', 'HostComputer', 'CameraOwnerName',
                                'BodySerialNumber', 'LensSerialNumber', 'UserComment']
                
                changes += self._remove_sensitive_tags(exif_dict, sensitive_tags)
                
                # Save with cleaned EXIF
                try:
                    exif_bytes = piexif.dump(exif_dict)
                except Exception:
                    # If EXIF dump fails, just strip all metadata
                    with Image.open(file_path) as img:
                        img_data = img.copy()
                        img_format = img.format or 'JPEG'
                    img_data.save(file_path, format=img_format, quality=95, optimize=True)
                    return changes
                
                # Open image, copy to memory, then save with new EXIF
                with Image.open(file_path) as img:
                    img_data = img.copy()
                    img_format = img.format or 'JPEG'
                
                # Save with cleaned EXIF
                img_data.save(file_path, format=img_format, exif=exif_bytes, quality=95, optimize=True)
                
                return changes
            
            elif profile == "minimal":
                # Create minimal EXIF
                minimal_exif = {
                    '0th': {},
                    'Exif': {},
                    'GPS': {},
                    '1st': {},
                    'thumbnail': None,
                }
                
                exif_bytes = piexif.dump(minimal_exif)
                
                # Open image, copy to memory, then save with minimal EXIF
                with Image.open(file_path) as img:
                    img_data = img.copy()
                    img_format = img.format or 'JPEG'
                
                img_data.save(file_path, format=img_format, exif=exif_bytes, quality=95, optimize=True)
                
                return 1
        
        except Exception as e:
            raise RuntimeError(f"Failed to clean metadata: {str(e)}")
        
        return changes
    
    def _remove_exif_field(self, exif_dict: Dict, field_key: str) -> bool:
        """Remove a specific EXIF field."""
        for ifd in ['0th', 'Exif', 'GPS', '1st']:
            if ifd in exif_dict:
                for tag_id, tag_name in TAGS.items():
                    if tag_name == field_key and tag_id in exif_dict[ifd]:
                        del exif_dict[ifd][tag_id]
                        return True
        return False
    
    def _modify_exif_field(self, exif_dict: Dict, field_key: str, new_value: Any) -> bool:
        """Modify a specific EXIF field with proper value formatting."""
        # Handle GPS fields separately
        if field_key.startswith('GPS'):
            return self._modify_gps_field(exif_dict, field_key, new_value)
        
        # Map field keys to IFD and tag IDs
        tag_mapping = {
            'Make': (piexif.ImageIFD.Make, '0th'),
            'Model': (piexif.ImageIFD.Model, '0th'),
            'Software': (piexif.ImageIFD.Software, '0th'),
            'DateTime': (piexif.ImageIFD.DateTime, '0th'),
            'Orientation': (piexif.ImageIFD.Orientation, '0th'),
            'XResolution': (piexif.ImageIFD.XResolution, '0th'),
            'YResolution': (piexif.ImageIFD.YResolution, '0th'),
            'ResolutionUnit': (piexif.ImageIFD.ResolutionUnit, '0th'),
            'DateTimeOriginal': (piexif.ExifIFD.DateTimeOriginal, 'Exif'),
            'DateTimeDigitized': (piexif.ExifIFD.DateTimeDigitized, 'Exif'),
            'ExposureTime': (piexif.ExifIFD.ExposureTime, 'Exif'),
            'FNumber': (piexif.ExifIFD.FNumber, 'Exif'),
            'ISOSpeedRatings': (piexif.ExifIFD.ISOSpeedRatings, 'Exif'),
            'ISO': (piexif.ExifIFD.ISOSpeedRatings, 'Exif'),
            'FocalLength': (piexif.ExifIFD.FocalLength, 'Exif'),
            'LensModel': (piexif.ExifIFD.LensModel, 'Exif'),
        }
        
        if field_key not in tag_mapping:
            return False
        
        tag_id, ifd = tag_mapping[field_key]
        
        # Format value properly for piexif
        formatted_value = self._format_exif_value(field_key, new_value)
        
        if ifd not in exif_dict:
            exif_dict[ifd] = {}
        
        exif_dict[ifd][tag_id] = formatted_value
        return True
    
    def _format_exif_value(self, field_key: str, value: Any) -> Any:
        """Format a value properly for piexif storage."""
        # String fields - must be bytes
        string_fields = ['Make', 'Model', 'Software', 'DateTime', 'DateTimeOriginal', 
                         'DateTimeDigitized', 'LensModel']
        if field_key in string_fields:
            if isinstance(value, str):
                return value.encode('utf-8')
            return value
        
        # Rational fields - must be tuples (numerator, denominator)
        if field_key in ['XResolution', 'YResolution']:
            if isinstance(value, str):
                value = float(value)
            if isinstance(value, (int, float)):
                return (int(value), 1)
            return value
        
        if field_key == 'FNumber':
            if isinstance(value, str):
                value = float(value)
            if isinstance(value, (int, float)):
                return (int(float(value) * 10), 10)
            return value
        
        if field_key == 'ExposureTime':
            if isinstance(value, str) and '/' in value:
                parts = value.split('/')
                return (int(parts[0]), int(parts[1]))
            elif isinstance(value, (int, float)):
                return (1, int(1/value)) if value < 1 else (int(value), 1)
            return value
        
        if field_key == 'FocalLength':
            if isinstance(value, str) and 'mm' in value:
                focal_val = value.replace('mm', '').strip()
                return (int(float(focal_val)), 1)
            if isinstance(value, str):
                return (int(float(value)), 1)
            if isinstance(value, (int, float)):
                return (int(float(value)), 1)
            return value
        
        # Integer fields
        if field_key in ['Orientation', 'ResolutionUnit', 'ISO', 'ISOSpeedRatings']:
            if isinstance(value, str):
                return int(float(value))
            return int(value) if not isinstance(value, int) else value
        
        return value
    
    def _modify_gps_field(self, exif_dict: Dict, field_key: str, new_value: Any) -> bool:
        """Modify a GPS field in EXIF data."""
        # Ensure GPS IFD exists
        if 'GPS' not in exif_dict:
            exif_dict['GPS'] = {}
        
        gps_tag_mapping = {
            'GPSLatitude': piexif.GPSIFD.GPSLatitude,
            'GPSLatitudeRef': piexif.GPSIFD.GPSLatitudeRef,
            'GPSLongitude': piexif.GPSIFD.GPSLongitude,
            'GPSLongitudeRef': piexif.GPSIFD.GPSLongitudeRef,
            'GPSAltitude': piexif.GPSIFD.GPSAltitude,
            'GPSAltitudeRef': piexif.GPSIFD.GPSAltitudeRef,
            'GPSTimeStamp': piexif.GPSIFD.GPSTimeStamp,
            'GPSDateStamp': piexif.GPSIFD.GPSDateStamp,
        }
        
        if field_key not in gps_tag_mapping:
            return False
        
        tag_id = gps_tag_mapping[field_key]
        formatted_value = self._format_gps_value(field_key, new_value)
        exif_dict['GPS'][tag_id] = formatted_value
        return True
    
    def _format_gps_value(self, field_key: str, value: Any) -> Any:
        """Format GPS value for piexif storage."""
        if field_key in ['GPSLatitudeRef', 'GPSLongitudeRef']:
            # Should be 'N', 'S', 'E', or 'W'
            if isinstance(value, str):
                return value.encode('utf-8')
            return value
        
        if field_key == 'GPSAltitudeRef':
            # 0 = above sea level, 1 = below
            return int(value) if isinstance(value, (int, float)) else 0
        
        if field_key == 'GPSAltitude':
            # Rational (altitude, 1)
            if isinstance(value, (int, float)):
                return (int(value), 1)
            return value
        
        if field_key in ['GPSLatitude', 'GPSLongitude']:
            # Parse DMS string like "41° 55' 5.28\"" to rational tuples
            if isinstance(value, str):
                return self._parse_dms_to_rational(value)
            return value
        
        if field_key == 'GPSTimeStamp':
            # Parse "HH:MM:SS" to rational tuples
            if isinstance(value, str) and ':' in value:
                parts = value.split(':')
                if len(parts) == 3:
                    return ((int(parts[0]), 1), (int(parts[1]), 1), (int(float(parts[2])), 1))
            return value
        
        if field_key == 'GPSDateStamp':
            # Should be "YYYY:MM:DD" as bytes
            if isinstance(value, str):
                return value.encode('utf-8')
            return value
        
        return value
    
    def _parse_dms_to_rational(self, dms_str: str) -> tuple:
        """Parse DMS string like '41° 55' 5.28\"' to piexif rational format."""
        import re
        # Match degrees, minutes, seconds
        pattern = r"(\d+)[°]\s*(\d+)[\']\s*([\d.]+)[\"']?"
        match = re.search(pattern, dms_str)
        if match:
            degrees = int(match.group(1))
            minutes = int(match.group(2))
            seconds = float(match.group(3))
            # Return as rational tuples: ((deg, 1), (min, 1), (sec*100, 100))
            return ((degrees, 1), (minutes, 1), (int(seconds * 100), 100))
        # Fallback: try to parse as decimal
        try:
            decimal = float(dms_str)
            degrees = int(decimal)
            minutes_full = (decimal - degrees) * 60
            minutes = int(minutes_full)
            seconds = (minutes_full - minutes) * 60
            return ((degrees, 1), (minutes, 1), (int(seconds * 100), 100))
        except:
            return ((0, 1), (0, 1), (0, 1))
    
    def _remove_sensitive_tags(self, exif_dict: Dict, tag_names: List[str]) -> int:
        """Remove multiple sensitive tags."""
        changes = 0
        for tag_name in tag_names:
            if self._remove_exif_field(exif_dict, tag_name):
                changes += 1
        return changes
    
    def _get_field_description(self, tag_name: str) -> str:
        """Get human-readable description for common EXIF tags."""
        descriptions = {
            'Make': 'Camera manufacturer',
            'Model': 'Camera model',
            'Software': 'Software used to process image',
            'DateTime': 'File modification date/time',
            'DateTimeOriginal': 'Original capture date/time',
            'Artist': 'Author/photographer name',
            'Copyright': 'Copyright information',
            'GPSLatitude': 'GPS latitude coordinate',
            'GPSLongitude': 'GPS longitude coordinate',
            'GPSAltitude': 'GPS altitude',
            'UserComment': 'User comment or note',
            'HostComputer': 'Computer name',
            'CameraOwnerName': 'Camera owner name',
            'BodySerialNumber': 'Camera serial number',
            'LensSerialNumber': 'Lens serial number',
        }
        return descriptions.get(tag_name, '')
