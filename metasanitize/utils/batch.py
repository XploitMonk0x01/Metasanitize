"""
Batch processing utilities for directory traversal and bulk operations.
"""

from pathlib import Path
from typing import List, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from ..core.engine import MetadataEngine
from ..core.models import ProcessingResult


class BatchProcessor:
    """
    Process multiple files in batch with parallel execution support.
    """
    
    def __init__(self, max_workers: int = 4):
        """
        Initialize batch processor.
        
        Args:
            max_workers: Maximum number of parallel workers
        """
        self.max_workers = max_workers
        self.engine = MetadataEngine()
    
    def process_directory(
        self,
        directory: Path,
        operation: str = 'scan',
        profile: Optional[str] = None,
        recursive: bool = True,
        dry_run: bool = False,
        create_backup: bool = True,
        extensions: Optional[List[str]] = None,
        progress_callback: Optional[Callable] = None,
    ) -> List[ProcessingResult]:
        """
        Process all files in a directory.
        
        Args:
            directory: Directory to process
            operation: Operation to perform ('scan', 'clean', 'modify')
            profile: Profile for cleaning operations
            recursive: Process subdirectories
            dry_run: Preview mode without applying changes
            create_backup: Create backups before modification
            extensions: Filter by file extensions (e.g., ['.jpg', '.png'])
            progress_callback: Optional callback(current, total, file_path)
            
        Returns:
            List of ProcessingResult objects
        """
        # Collect files
        files = self._collect_files(directory, recursive, extensions)
        
        if not files:
            return []
        
        results = []
        total = len(files)
        
        # Process files in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_file = {
                executor.submit(
                    self._process_single_file,
                    file_path,
                    operation,
                    profile,
                    dry_run,
                    create_backup,
                ): file_path
                for file_path in files
            }
            
            # Collect results
            for i, future in enumerate(as_completed(future_to_file), 1):
                file_path = future_to_file[future]
                
                try:
                    result = future.result()
                    results.append(result)
                    
                    if progress_callback:
                        progress_callback(i, total, file_path)
                
                except Exception as e:
                    # Create error result
                    error_result = ProcessingResult(
                        file_path=str(file_path),
                        success=False,
                        operation=operation,
                    )
                    error_result.errors.append(str(e))
                    results.append(error_result)
        
        return results
    
    def _collect_files(
        self,
        directory: Path,
        recursive: bool,
        extensions: Optional[List[str]],
    ) -> List[Path]:
        """Collect files to process."""
        files = []
        
        # Get supported extensions
        supported_extensions = self.engine.registry.get_supported_extensions()
        
        if extensions:
            # Filter to only supported extensions
            extensions = [ext.lower() for ext in extensions if ext.lower() in supported_extensions]
        else:
            extensions = supported_extensions
        
        # Collect files
        if recursive:
            for ext in extensions:
                files.extend(directory.rglob(f'*{ext}'))
        else:
            for ext in extensions:
                files.extend(directory.glob(f'*{ext}'))
        
        return sorted(files)
    
    def _process_single_file(
        self,
        file_path: Path,
        operation: str,
        profile: Optional[str],
        dry_run: bool,
        create_backup: bool,
    ) -> ProcessingResult:
        """Process a single file."""
        if operation == 'scan':
            # Just extract metadata
            record = self.engine.extract(file_path)
            return ProcessingResult(
                file_path=str(file_path),
                success=True,
                operation='scan',
                risk_before=record.overall_risk_score,
            )
        
        elif operation == 'clean':
            # Clean metadata
            return self.engine.clean(
                file_path,
                profile=profile,
                dry_run=dry_run,
                create_backup=create_backup,
            )
        
        elif operation == 'modify':
            # Custom modification
            return self.engine.modify(
                file_path,
                dry_run=dry_run,
                create_backup=create_backup,
            )
        
        else:
            result = ProcessingResult(
                file_path=str(file_path),
                success=False,
                operation=operation,
            )
            result.errors.append(f"Unknown operation: {operation}")
            return result
    
    def generate_report(self, results: List[ProcessingResult]) -> dict:
        """
        Generate summary report from batch results.
        
        Args:
            results: List of ProcessingResult objects
            
        Returns:
            Dict with summary statistics
        """
        total = len(results)
        successful = sum(1 for r in results if r.success)
        failed = total - successful
        
        total_changes = sum(r.changes_made for r in results if r.success)
        total_risk_reduction = sum(
            (r.risk_before - r.risk_after) 
            for r in results 
            if r.success and r.risk_after > 0
        )
        
        avg_processing_time = (
            sum(r.processing_time_ms for r in results) / total 
            if total > 0 else 0
        )
        
        return {
            'total_files': total,
            'successful': successful,
            'failed': failed,
            'success_rate': (successful / total * 100) if total > 0 else 0,
            'total_changes': total_changes,
            'total_risk_reduction': total_risk_reduction,
            'avg_processing_time_ms': avg_processing_time,
            'errors': [
                {'file': r.file_path, 'errors': r.errors}
                for r in results
                if not r.success
            ],
        }
