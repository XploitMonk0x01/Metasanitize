"""
Handler registry for mapping file extensions to appropriate handlers.
"""

from pathlib import Path
from typing import Optional, Dict, List

from .base import BaseHandler


class HandlerRegistry:
    """
    Registry for format-specific metadata handlers.
    Maps file extensions to handler instances.
    """
    
    def __init__(self):
        self._handlers: List[BaseHandler] = []
        self._extension_map: Dict[str, BaseHandler] = {}
        self._register_default_handlers()
    
    def register(self, handler: BaseHandler):
        """Register a new handler."""
        self._handlers.append(handler)
        for ext in handler.supported_extensions:
            self._extension_map[ext.lower()] = handler
    
    def get_handler(self, file_path: Path) -> Optional[BaseHandler]:
        """Get appropriate handler for file."""
        ext = file_path.suffix.lower()
        return self._extension_map.get(ext)
    
    def get_supported_extensions(self) -> List[str]:
        """Get list of all supported file extensions."""
        return list(self._extension_map.keys())
    
    def _register_default_handlers(self):
        """Register all default handlers."""
        # Import and register handlers
        try:
            from .image_handler import ImageHandler
            self.register(ImageHandler())
        except ImportError:
            pass
        
        try:
            from .pdf_handler import PDFHandler
            self.register(PDFHandler())
        except ImportError:
            pass
        
        try:
            from .document_handler import DocumentHandler
            self.register(DocumentHandler())
        except ImportError:
            pass
        
        try:
            from .audio_handler import AudioHandler
            self.register(AudioHandler())
        except ImportError:
            pass
        
        try:
            from .video_handler import VideoHandler
            self.register(VideoHandler())
        except ImportError:
            pass
