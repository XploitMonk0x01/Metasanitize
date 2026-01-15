"""
Tests for dummy metadata generator.
"""

import pytest
from datetime import datetime
from metasanitize.profiles.generator import DummyMetadataGenerator


class TestDummyMetadataGenerator:
    """Test cases for DummyMetadataGenerator."""
    
    def test_generator_initialization(self):
        """Test generator initializes correctly."""
        generator = DummyMetadataGenerator()
        assert generator is not None
        assert generator.locale == 'en_US'
    
    def test_reproducible_generation(self):
        """Test that seeded generator produces consistent results."""
        gen1 = DummyMetadataGenerator(seed=42)
        gen2 = DummyMetadataGenerator(seed=42)
        
        meta1 = gen1.generate_image_metadata(profile='smartphone')
        meta2 = gen2.generate_image_metadata(profile='smartphone')
        
        assert meta1['Make'] == meta2['Make']
        assert meta1['Model'] == meta2['Model']
    
    def test_smartphone_profile(self):
        """Test smartphone metadata generation."""
        generator = DummyMetadataGenerator()
        metadata = generator.generate_image_metadata(profile='smartphone')
        
        assert 'Make' in metadata
        assert 'Model' in metadata
        assert 'DateTime' in metadata
        assert 'FNumber' in metadata
        assert 'ISO' in metadata
        
        # Should be a known smartphone brand
        assert metadata['Make'] in ['Apple', 'Samsung', 'Google']
    
    def test_dslr_profile(self):
        """Test DSLR metadata generation."""
        generator = DummyMetadataGenerator()
        metadata = generator.generate_image_metadata(profile='dslr')
        
        assert 'Make' in metadata
        assert 'Model' in metadata
        assert 'LensModel' in metadata
        
        # Should be a known camera brand
        assert metadata['Make'] in ['Canon', 'Nikon', 'Sony']
    
    def test_gps_generation(self):
        """Test GPS coordinate generation."""
        generator = DummyMetadataGenerator()
        metadata = generator.generate_image_metadata(
            profile='smartphone',
            include_gps=True,
            region='US'
        )
        
        assert 'GPSLatitude' in metadata
        assert 'GPSLongitude' in metadata
        assert 'GPSLatitudeRef' in metadata
        assert 'GPSLongitudeRef' in metadata
        assert 'GPSTimeStamp' in metadata
        assert 'GPSDateStamp' in metadata
    
    def test_timestamp_validity(self):
        """Test that generated timestamps are valid."""
        generator = DummyMetadataGenerator()
        metadata = generator.generate_image_metadata(profile='smartphone')
        
        timestamp_str = metadata['DateTime']
        timestamp = datetime.strptime(timestamp_str, '%Y:%m:%d %H:%M:%S')
        
        # Should be in the past
        assert timestamp < datetime.now()
        
        # Should not be too old (within 2 years by default)
        age_days = (datetime.now() - timestamp).days
        assert age_days <= 730  # 2 years
        assert age_days >= 30   # At least 30 days old
    
    def test_document_metadata_generation(self):
        """Test document metadata generation."""
        generator = DummyMetadataGenerator()
        metadata = generator.generate_document_metadata(profile='office')
        
        assert 'Application' in metadata
        assert 'Created' in metadata
        assert 'Modified' in metadata
        assert 'Author' in metadata
        assert 'Revision' in metadata
    
    def test_audio_metadata_generation(self):
        """Test audio metadata generation."""
        generator = DummyMetadataGenerator()
        metadata = generator.generate_audio_metadata()
        
        assert 'date' in metadata
        assert 'genre' in metadata
    
    def test_available_profiles(self):
        """Test getting available profiles."""
        generator = DummyMetadataGenerator()
        profiles = generator.get_available_profiles()
        
        assert isinstance(profiles, list)
        assert 'smartphone' in profiles
        assert 'dslr' in profiles
        assert 'office' in profiles
    
    def test_available_regions(self):
        """Test getting available GPS regions."""
        generator = DummyMetadataGenerator()
        regions = generator.get_available_regions()
        
        assert isinstance(regions, list)
        assert 'US' in regions
        assert 'EU' in regions
        assert 'Asia' in regions


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
