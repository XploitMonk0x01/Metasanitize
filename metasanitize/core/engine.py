"""
Core metadata extraction and modification engine.
"""

import hashlib
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

from ..core.models import (
    MetadataRecord,
    MetadataField,
    BackupRecord,
    ProcessingResult,
)
from ..handlers.base import BaseHandler
from ..handlers.registry import HandlerRegistry


class MetadataEngine:
    """
    Central engine for metadata extraction, modification, and management.
    Coordinates between format-specific handlers and provides unified interface.
    """
    
    def __init__(self, backup_dir: Optional[Path] = None):
        """
        Initialize metadata engine.
        
        Args:
            backup_dir: Directory for storing backup files (default: .originals/)
        """
        self.registry = HandlerRegistry()
        self.backup_dir = backup_dir or Path(".originals")
        self.backup_dir.mkdir(exist_ok=True, parents=True)
    
    def extract(self, file_path: Path) -> MetadataRecord:
        """
        Extract all metadata from a file.
        
        Args:
            file_path: Path to file
            
        Returns:
            MetadataRecord containing all extracted metadata
            
        Raises:
            ValueError: If file format is not supported
            FileNotFoundError: If file doesn't exist
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        handler = self.registry.get_handler(file_path)
        if not handler:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
        
        return handler.extract_metadata(file_path)
    
    def modify(
        self,
        file_path: Path,
        fields_to_remove: Optional[List[str]] = None,
        fields_to_modify: Optional[Dict[str, Any]] = None,
        dry_run: bool = False,
        create_backup: bool = True,
    ) -> ProcessingResult:
        """
        Modify metadata in a file.
        
        Args:
            file_path: Path to file
            fields_to_remove: List of field keys to remove
            fields_to_modify: Dict of {field_key: new_value} to modify
            dry_run: If True, preview changes without applying
            create_backup: If True, create backup before modifying
            
        Returns:
            ProcessingResult with operation details
        """
        start_time = datetime.now()
        result = ProcessingResult(
            file_path=str(file_path),
            success=False,
            operation="modify",
        )
        
        try:
            # Extract original metadata
            original_metadata = self.extract(file_path)
            result.risk_before = original_metadata.overall_risk_score
            
            # Create backup if requested and not dry run
            if create_backup and not dry_run:
                backup_path = self._create_backup(file_path)
                result.backup_created = True
                result.backup_path = str(backup_path)
            
            # Get handler
            handler = self.registry.get_handler(file_path)
            if not handler:
                result.errors.append(f"Unsupported file format: {file_path.suffix}")
                return result
            
            # Apply modifications
            if not dry_run:
                changes = handler.modify_metadata(
                    file_path,
                    fields_to_remove=fields_to_remove or [],
                    fields_to_modify=fields_to_modify or {},
                )
                result.changes_made = changes
                
                # Extract new metadata
                new_metadata = self.extract(file_path)
                result.risk_after = new_metadata.overall_risk_score
            else:
                # Simulate changes
                result.changes_made = len(fields_to_remove or []) + len(fields_to_modify or {})
                result.warnings.append("Dry run mode - no changes applied")
            
            result.success = True
            
        except Exception as e:
            result.errors.append(f"Error during modification: {str(e)}")
        finally:
            end_time = datetime.now()
            result.processing_time_ms = (end_time - start_time).total_seconds() * 1000
        
        return result
    
    def clean(
        self,
        file_path: Path,
        profile: Optional[str] = None,
        dry_run: bool = False,
        create_backup: bool = True,
    ) -> ProcessingResult:
        """
        Clean metadata using a profile or default safe settings.
        
        Args:
            file_path: Path to file
            profile: Profile name to use (e.g., 'safe', 'minimal', 'complete')
            dry_run: If True, preview changes without applying
            create_backup: If True, create backup before cleaning
            
        Returns:
            ProcessingResult with operation details
        """
        start_time = datetime.now()
        result = ProcessingResult(
            file_path=str(file_path),
            success=False,
            operation="clean",
        )
        
        try:
            # Extract original metadata
            original_metadata = self.extract(file_path)
            result.risk_before = original_metadata.overall_risk_score
            
            # Get sensitive fields to remove
            fields_to_remove = [
                field.key for field in original_metadata.get_sensitive_fields()
            ]
            
            # Create backup if requested and not dry run
            if create_backup and not dry_run:
                backup_path = self._create_backup(file_path)
                result.backup_created = True
                result.backup_path = str(backup_path)
            
            # Get handler
            handler = self.registry.get_handler(file_path)
            if not handler:
                result.errors.append(f"Unsupported file format: {file_path.suffix}")
                return result
            
            # Clean metadata
            if not dry_run:
                changes = handler.clean_metadata(file_path, profile=profile)
                result.changes_made = changes
                
                # Extract new metadata
                new_metadata = self.extract(file_path)
                result.risk_after = new_metadata.overall_risk_score
            else:
                result.changes_made = len(fields_to_remove)
                result.warnings.append("Dry run mode - no changes applied")
            
            result.success = True
            
        except Exception as e:
            result.errors.append(f"Error during cleaning: {str(e)}")
        finally:
            end_time = datetime.now()
            result.processing_time_ms = (end_time - start_time).total_seconds() * 1000
        
        return result
    
    def restore(self, file_path: Path) -> ProcessingResult:
        """
        Restore file from backup.
        
        Args:
            file_path: Path to file to restore
            
        Returns:
            ProcessingResult with operation details
        """
        result = ProcessingResult(
            file_path=str(file_path),
            success=False,
            operation="restore",
        )
        
        try:
            backup_path = self._get_backup_path(file_path)
            
            if not backup_path.exists():
                result.errors.append(f"No backup found for {file_path}")
                return result
            
            # Restore from backup
            shutil.copy2(backup_path, file_path)
            result.success = True
            result.warnings.append(f"Restored from {backup_path}")
            
        except Exception as e:
            result.errors.append(f"Error during restoration: {str(e)}")
        
        return result
    
    def _create_backup(self, file_path: Path) -> Path:
        """Create backup of file and return backup path."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
        backup_path = self.backup_dir / backup_name
        
        shutil.copy2(file_path, backup_path)
        return backup_path
    
    def _get_backup_path(self, file_path: Path) -> Path:
        """Get most recent backup path for a file."""
        # Find latest backup matching file pattern
        pattern = f"{file_path.stem}_*{file_path.suffix}"
        backups = sorted(self.backup_dir.glob(pattern), reverse=True)
        
        if backups:
            return backups[0]
        
        return self.backup_dir / f"{file_path.name}.backup"
    
    def _calculate_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file."""
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()
