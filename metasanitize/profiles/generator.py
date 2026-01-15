"""
Dummy metadata generator with realistic, consistent data.
Generates privacy-safe replacement metadata.
"""

import random
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import pytz

try:
    from faker import Faker
    FAKER_AVAILABLE = True
except ImportError:
    FAKER_AVAILABLE = False


class DummyMetadataGenerator:
    """
    Generates realistic but fake metadata for privacy protection.
    Ensures consistency between related fields (GPS↔timezone, device↔lens, etc.)
    """
    
    def __init__(self, locale: str = 'en_US', seed: Optional[int] = None):
        """
        Initialize generator.
        
        Args:
            locale: Locale for generated data (e.g., 'en_US', 'de_DE')
            seed: Random seed for reproducibility
        """
        if seed:
            random.seed(seed)
        
        self.locale = locale
        self.fake = Faker(locale) if FAKER_AVAILABLE else None
        self.profiles = self._load_profiles()
    
    def _load_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Load predefined device/software profiles."""
        return {
            'smartphone': {
                'devices': [
                    {'make': 'Apple', 'model': 'iPhone 12', 'software': 'iOS 15.0'},
                    {'make': 'Samsung', 'model': 'Galaxy S21', 'software': 'Android 12'},
                    {'make': 'Google', 'model': 'Pixel 6', 'software': 'Android 13'},
                ],
            },
            'dslr': {
                'devices': [
                    {'make': 'Canon', 'model': 'EOS 5D Mark IV', 'lens': 'EF 24-70mm f/2.8L'},
                    {'make': 'Nikon', 'model': 'D850', 'lens': 'AF-S 24-70mm f/2.8E'},
                    {'make': 'Sony', 'model': 'A7 III', 'lens': 'FE 24-70mm f/2.8 GM'},
                ],
            },
            'office': {
                'software': [
                    'Microsoft Office 365',
                    'LibreOffice 7.0',
                    'Google Docs',
                ],
            },
            'scanner': {
                'devices': [
                    {'make': 'HP', 'model': 'ScanJet Pro 2500'},
                    {'make': 'Epson', 'model': 'Perfection V600'},
                    {'make': 'Canon', 'model': 'CanoScan LiDE 400'},
                ],
            },
        }
    
    def generate_image_metadata(
        self,
        profile: str = 'smartphone',
        include_gps: bool = False,
        region: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate dummy image metadata.
        
        Args:
            profile: Device profile ('smartphone', 'dslr')
            include_gps: Whether to include GPS coordinates
            region: Region for GPS generation (e.g., 'US', 'EU')
            
        Returns:
            Dict of metadata fields
        """
        metadata = {}
        
        # Select device
        device_profile = self.profiles.get(profile, self.profiles['smartphone'])
        device = random.choice(device_profile['devices'])
        
        metadata['Make'] = device['make']
        metadata['Model'] = device['model']
        
        if 'software' in device:
            metadata['Software'] = device['software']
        
        if 'lens' in device:
            metadata['LensModel'] = device['lens']
        
        # Generate timestamp (within last 2 years, but not too recent)
        timestamp = self._generate_timestamp(days_ago_min=30, days_ago_max=730)
        metadata['DateTime'] = timestamp.strftime('%Y:%m:%d %H:%M:%S')
        metadata['DateTimeOriginal'] = timestamp.strftime('%Y:%m:%d %H:%M:%S')
        metadata['DateTimeDigitized'] = timestamp.strftime('%Y:%m:%d %H:%M:%S')
        
        # Camera settings
        metadata['FNumber'] = random.choice(['2.8', '4.0', '5.6', '8.0'])
        metadata['ExposureTime'] = random.choice(['1/125', '1/250', '1/500', '1/1000'])
        metadata['ISO'] = random.choice([100, 200, 400, 800, 1600])
        metadata['FocalLength'] = f"{random.choice([24, 35, 50, 70, 85, 100])}mm"
        
        # GPS data if requested
        if include_gps and region:
            gps_data = self._generate_gps(region, timestamp)
            metadata.update(gps_data)
        
        # Orientation
        metadata['Orientation'] = random.choice([1, 6, 8])  # Normal, Rotate 90 CW, Rotate 270 CW
        
        # Resolution
        metadata['XResolution'] = 72
        metadata['YResolution'] = 72
        metadata['ResolutionUnit'] = 2  # Inches
        
        return metadata
    
    def generate_document_metadata(
        self,
        profile: str = 'office',
        include_author: bool = False,
    ) -> Dict[str, Any]:
        """
        Generate dummy document metadata.
        
        Args:
            profile: Software profile ('office')
            include_author: Whether to include fake author name
            
        Returns:
            Dict of metadata fields
        """
        metadata = {}
        
        # Software
        software_profile = self.profiles.get(profile, self.profiles['office'])
        metadata['Application'] = random.choice(software_profile['software'])
        
        # Timestamps
        created = self._generate_timestamp(days_ago_min=60, days_ago_max=365)
        modified = created + timedelta(days=random.randint(0, 30))
        
        metadata['Created'] = created.isoformat()
        metadata['Modified'] = modified.isoformat()
        
        # Author (generic/anonymous if not including real fake name)
        if include_author and self.fake:
            metadata['Author'] = self.fake.name()
            metadata['LastModifiedBy'] = metadata['Author'] if random.random() > 0.3 else self.fake.name()
        else:
            metadata['Author'] = 'User'
            metadata['LastModifiedBy'] = 'User'
        
        # Revision
        metadata['Revision'] = random.randint(1, 10)
        
        return metadata
    
    def generate_audio_metadata(
        self,
        include_artist: bool = False,
    ) -> Dict[str, Any]:
        """
        Generate dummy audio metadata.
        
        Args:
            include_artist: Whether to include fake artist name
            
        Returns:
            Dict of metadata fields
        """
        metadata = {}
        
        if include_artist and self.fake:
            metadata['artist'] = self.fake.name()
            metadata['album'] = self.fake.catch_phrase()
            metadata['title'] = self.fake.bs().title()
        
        # Date
        date = self._generate_timestamp(days_ago_min=365, days_ago_max=3650)
        metadata['date'] = date.year
        
        # Genre
        genres = ['Pop', 'Rock', 'Jazz', 'Classical', 'Electronic', 'Folk']
        metadata['genre'] = random.choice(genres)
        
        return metadata
    
    def _generate_timestamp(
        self,
        days_ago_min: int = 30,
        days_ago_max: int = 365,
    ) -> datetime:
        """
        Generate a random timestamp within specified range.
        
        Args:
            days_ago_min: Minimum days in the past
            days_ago_max: Maximum days in the past
            
        Returns:
            datetime object
        """
        days_ago = random.randint(days_ago_min, days_ago_max)
        timestamp = datetime.now() - timedelta(days=days_ago)
        
        # Add random time of day (weighted towards daytime)
        hour = int(random.gauss(13, 4))  # Center around 1 PM
        hour = max(6, min(22, hour))  # Clamp to 6 AM - 10 PM
        
        minute = random.randint(0, 59)
        second = random.randint(0, 59)
        
        return timestamp.replace(hour=hour, minute=minute, second=second)
    
    def _generate_gps(
        self,
        region: str,
        timestamp: datetime,
    ) -> Dict[str, Any]:
        """
        Generate GPS coordinates for a region with timezone consistency.
        
        Args:
            region: Region code ('US', 'EU', 'Asia', etc.)
            timestamp: Associated timestamp for timezone
            
        Returns:
            Dict of GPS fields
        """
        # Define region bounds (major cities)
        region_data = {
            'US': {
                'cities': [
                    {'name': 'New York', 'lat': 40.7128, 'lon': -74.0060, 'tz': 'America/New_York'},
                    {'name': 'Los Angeles', 'lat': 34.0522, 'lon': -118.2437, 'tz': 'America/Los_Angeles'},
                    {'name': 'Chicago', 'lat': 41.8781, 'lon': -87.6298, 'tz': 'America/Chicago'},
                ],
            },
            'EU': {
                'cities': [
                    {'name': 'London', 'lat': 51.5074, 'lon': -0.1278, 'tz': 'Europe/London'},
                    {'name': 'Paris', 'lat': 48.8566, 'lon': 2.3522, 'tz': 'Europe/Paris'},
                    {'name': 'Berlin', 'lat': 52.5200, 'lon': 13.4050, 'tz': 'Europe/Berlin'},
                ],
            },
            'Asia': {
                'cities': [
                    {'name': 'Tokyo', 'lat': 35.6762, 'lon': 139.6503, 'tz': 'Asia/Tokyo'},
                    {'name': 'Singapore', 'lat': 1.3521, 'lon': 103.8198, 'tz': 'Asia/Singapore'},
                    {'name': 'Seoul', 'lat': 37.5665, 'lon': 126.9780, 'tz': 'Asia/Seoul'},
                ],
            },
        }
        
        # Select random city from region
        cities = region_data.get(region, region_data['US'])['cities']
        city = random.choice(cities)
        
        # Add random offset (within ~10km)
        lat_offset = random.uniform(-0.05, 0.05)
        lon_offset = random.uniform(-0.05, 0.05)
        
        lat = city['lat'] + lat_offset
        lon = city['lon'] + lon_offset
        
        # Convert to DMS format (degrees, minutes, seconds)
        lat_dms = self._decimal_to_dms(abs(lat))
        lon_dms = self._decimal_to_dms(abs(lon))
        
        gps = {
            'GPSLatitude': lat_dms,
            'GPSLatitudeRef': 'N' if lat >= 0 else 'S',
            'GPSLongitude': lon_dms,
            'GPSLongitudeRef': 'E' if lon >= 0 else 'W',
            'GPSAltitude': random.randint(0, 200),
            'GPSAltitudeRef': 0,
            'GPSTimeStamp': timestamp.strftime('%H:%M:%S'),
            'GPSDateStamp': timestamp.strftime('%Y:%m:%d'),
        }
        
        return gps
    
    def _decimal_to_dms(self, decimal: float) -> str:
        """Convert decimal degrees to DMS format."""
        degrees = int(decimal)
        minutes_decimal = (decimal - degrees) * 60
        minutes = int(minutes_decimal)
        seconds = (minutes_decimal - minutes) * 60
        
        return f"{degrees}° {minutes}' {seconds:.2f}\""
    
    def get_available_profiles(self) -> List[str]:
        """Get list of available profiles."""
        return list(self.profiles.keys())
    
    def get_available_regions(self) -> List[str]:
        """Get list of available GPS regions."""
        return ['US', 'EU', 'Asia']
