"""
Tests for core metadata engine.
"""

import pytest
from pathlib import Path
from metasanitize.core.engine import MetadataEngine
from metasanitize.core.models import MetadataRecord, PrivacyRiskLevel


class TestMetadataEngine:
    """Test cases for MetadataEngine."""
    
    def test_engine_initialization(self):
        """Test engine initializes correctly."""
        engine = MetadataEngine()
        assert engine is not None
        assert engine.registry is not None
        assert engine.backup_dir.exists()
    
    def test_unsupported_file_format(self, tmp_path):
        """Test handling of unsupported file formats."""
        engine = MetadataEngine()
        unsupported_file = tmp_path / "test.xyz"
        unsupported_file.write_text("test content")
        
        with pytest.raises(ValueError, match="Unsupported file format"):
            engine.extract(unsupported_file)
    
    def test_nonexistent_file(self):
        """Test handling of non-existent files."""
        engine = MetadataEngine()
        
        with pytest.raises(FileNotFoundError):
            engine.extract(Path("nonexistent.jpg"))
    
    def test_backup_creation(self, tmp_path):
        """Test backup file creation."""
        engine = MetadataEngine(backup_dir=tmp_path / ".backup")
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        
        backup_path = engine._create_backup(test_file)
        
        assert backup_path.exists()
        assert backup_path.parent == tmp_path / ".backup"
        assert test_file.stem in backup_path.name
    
    def test_file_hash_calculation(self, tmp_path):
        """Test file hash calculation."""
        engine = MetadataEngine()
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")
        
        hash1 = engine._calculate_hash(test_file)
        assert len(hash1) == 64  # SHA256 hex length
        
        # Same content should give same hash
        hash2 = engine._calculate_hash(test_file)
        assert hash1 == hash2


class TestHandlerRegistry:
    """Test cases for handler registry."""
    
    def test_supported_extensions(self):
        """Test that registry returns supported extensions."""
        engine = MetadataEngine()
        extensions = engine.registry.get_supported_extensions()
        
        assert isinstance(extensions, list)
        # Should have at least image formats
        assert any(ext in extensions for ext in ['.jpg', '.jpeg', '.png'])
    
    def test_handler_selection(self):
        """Test correct handler selection by extension."""
        engine = MetadataEngine()
        
        jpg_handler = engine.registry.get_handler(Path("test.jpg"))
        png_handler = engine.registry.get_handler(Path("test.png"))
        pdf_handler = engine.registry.get_handler(Path("test.pdf"))
        
        # Should get handlers for supported formats
        assert jpg_handler is not None
        assert png_handler is not None
        
        # Should return None for unsupported
        unknown_handler = engine.registry.get_handler(Path("test.xyz"))
        assert unknown_handler is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
