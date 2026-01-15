"""Main Window for MetaSanitize GUI."""

from pathlib import Path
from typing import Optional, List

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QTableWidget, QTableWidgetItem,
    QFrame, QGroupBox, QComboBox, QProgressBar, QMessageBox,
    QStatusBar, QHeaderView, QSizePolicy, QSplitter, QTextEdit,
    QScrollArea
)
from PySide6.QtCore import Qt, QMimeData, Signal, QThread, QSize
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QIcon, QColor

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from metasanitize.core.engine import MetadataEngine
from metasanitize.privacy.analyzer import PrivacyAnalyzer
from metasanitize.profiles.generator import DummyMetadataGenerator


class WorkerThread(QThread):
    """Background worker thread for metadata operations."""
    
    finished = Signal(object)
    error = Signal(str)
    progress = Signal(int, str)
    
    def __init__(self, operation: str, file_path: Path, **kwargs):
        super().__init__()
        self.operation = operation
        self.file_path = file_path
        self.kwargs = kwargs
        self.engine = MetadataEngine()
        self.analyzer = PrivacyAnalyzer()
        self.generator = DummyMetadataGenerator()
    
    def run(self):
        """Execute the background operation."""
        try:
            if self.operation == "scan":
                self.progress.emit(30, "Extracting metadata...")
                record = self.engine.extract(self.file_path)
                
                self.progress.emit(70, "Analyzing privacy risks...")
                risk = self.analyzer.analyze(record)
                
                self.progress.emit(100, "Complete")
                self.finished.emit({"record": record, "risk": risk})
                
            elif self.operation == "clean":
                self.progress.emit(30, "Creating backup...")
                self.progress.emit(60, "Removing metadata...")
                self.engine.clean(self.file_path, create_backup=True)
                
                self.progress.emit(100, "Complete")
                self.finished.emit({"success": True})
                
            elif self.operation == "inject":
                profile = self.kwargs.get("profile", "smartphone")
                region = self.kwargs.get("region", "us")
                include_gps = region is not None
                
                # Check if file format supports EXIF injection
                ext = self.file_path.suffix.lower()
                if ext in ['.png', '.gif', '.bmp', '.webp']:
                    self.error.emit(f"Metadata injection is not supported for {ext.upper()} files.\n\nSupported formats for injection:\n• JPEG (.jpg, .jpeg)\n• TIFF (.tiff, .tif)")
                    return
                
                self.progress.emit(30, f"Generating {profile} metadata...")
                
                # Determine file type and use appropriate generator method
                if ext in ['.jpg', '.jpeg', '.tiff', '.tif']:
                    dummy_data = self.generator.generate_image_metadata(
                        profile=profile,
                        include_gps=include_gps,
                        region=region
                    )
                elif ext in ['.pdf', '.docx', '.xlsx', '.pptx']:
                    dummy_data = self.generator.generate_document_metadata(profile='office')
                elif ext in ['.mp3', '.flac', '.ogg', '.m4a', '.wav']:
                    dummy_data = self.generator.generate_audio_metadata()
                else:
                    self.error.emit(f"Unsupported file format for metadata injection: {ext}")
                    return
                
                self.progress.emit(60, "Injecting metadata...")
                # Pass dummy_data as fields_to_modify dict
                result = self.engine.modify(
                    self.file_path, 
                    fields_to_remove=None,
                    fields_to_modify=dummy_data, 
                    create_backup=True
                )
                
                if not result.success:
                    self.error.emit(f"Injection failed: {', '.join(result.errors)}")
                    return
                
                self.progress.emit(100, "Complete")
                self.finished.emit({"success": True, "injected": dummy_data, "changes": result.changes_made})
                
        except Exception as e:
            self.error.emit(str(e))


class DropZone(QFrame):
    """Drag-and-drop file zone widget."""
    
    fileDropped = Signal(Path)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(160)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 25, 20, 25)
        
        self.icon_label = QLabel("📂")
        self.icon_label.setStyleSheet("font-size: 52px; background: transparent;")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.text_label = QLabel("Drag & Drop Files Here")
        self.text_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #89b4fa; background: transparent;")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.hint_label = QLabel("or click Browse to select files")
        self.hint_label.setStyleSheet("font-size: 12px; color: #6c7086; background: transparent;")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)
        layout.addWidget(self.hint_label)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet("""
                QFrame#dropZone {
                    background-color: #1e1e2e;
                    border: 2px dashed #89b4fa;
                    border-radius: 12px;
                }
            """)
    
    def dragLeaveEvent(self, event):
        """Handle drag leave event."""
        self.setStyleSheet("")
    
    def dropEvent(self, event: QDropEvent):
        """Handle file drop event."""
        self.setStyleSheet("")
        
        for url in event.mimeData().urls():
            file_path = Path(url.toLocalFile())
            if file_path.is_file():
                self.fileDropped.emit(file_path)
                break


class RiskIndicator(QFrame):
    """Visual risk score indicator widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("riskIndicator")
        # Removed fixed height to allow flexible sizing
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        # Score display
        self.score_label = QLabel("--")
        self.score_label.setStyleSheet("font-size: 36px; font-weight: bold;")
        self.score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.level_label = QLabel("No file loaded")
        self.level_label.setStyleSheet("font-size: 14px;")
        self.level_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        
        layout.addWidget(self.score_label)
        layout.addWidget(self.level_label)
        layout.addWidget(self.progress)
    
    def set_score(self, score: int):
        """Update the risk score display."""
        self.score_label.setText(str(score))
        self.progress.setValue(score)
        
        # Color based on risk level
        if score < 30:
            color = "#a6e3a1"  # Green
            level = "✓ LOW RISK"
            bg = "#1a2f23"
            border = "#2d5a3e"
        elif score < 60:
            color = "#f9e2af"  # Yellow
            level = "⚠ MEDIUM RISK"
            bg = "#2f2a1a"
            border = "#5a4a2d"
        elif score < 80:
            color = "#fab387"  # Orange
            level = "⚠ HIGH RISK"
            bg = "#2f231a"
            border = "#5a3a2d"
        else:
            color = "#f38ba8"  # Red
            level = "✗ CRITICAL RISK"
            bg = "#2f1a23"
            border = "#5a2d3e"
        
        self.level_label.setText(level)
        self.score_label.setStyleSheet(f"font-size: 42px; font-weight: bold; color: {color}; background: transparent;")
        self.level_label.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {color}; background: transparent; letter-spacing: 1px;")
        self.setStyleSheet(f"""
            QFrame#riskIndicator {{
                background-color: {bg};
                border: 2px solid {border};
                border-radius: 12px;
                padding: 12px;
            }}
        """)
        self.progress.setStyleSheet(f"""
            QProgressBar {{
                background-color: #1e1e2e;
                border: 1px solid {border};
                border-radius: 6px;
            }}
            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 5px;
            }}
        """)


class Card(QFrame):
    """Modern Card Container with Header and Body."""
    def __init__(self, title: str, content_layout: "QLayout", parent=None):
        super().__init__(parent)
        self.setProperty("class", "Card")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Header
        header = QLabel(title)
        header.setProperty("class", "CardHeader")
        main_layout.addWidget(header)
        
        # Body
        body = QWidget()
        body.setProperty("class", "CardBody")
        body.setLayout(content_layout)
        main_layout.addWidget(body)


class MainWindow(QMainWindow):
    """Main application window for MetaSanitize."""
    
    def __init__(self):
        super().__init__()
        self.current_file: Optional[Path] = None
        self.current_record = None
        self.current_risk = None
        self.worker: Optional[WorkerThread] = None
        
        self.setup_ui()
        self.setup_connections()
    
    def setup_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("MetaSanitize - Privacy-Focused Metadata Tool")
        self.setMinimumSize(1000, 700)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Main content splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - File selection and actions
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Metadata display
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        splitter.setSizes([350, 650])
        main_layout.addWidget(splitter, 1)
        
        # Status bar
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("Ready - Drop a file or click Browse to begin")
    
    def create_header(self) -> QWidget:
        """Create the application header."""
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 10)
        
        # Title section
        title_section = QVBoxLayout()
        title_section.setContentsMargins(0, 0, 0, 0)
        title_section.setSpacing(0)
        
        title = QLabel("🛡️ MetaSanitize")
        title.setObjectName("titleLabel")
        
        subtitle = QLabel("Privacy-Focused Metadata Extraction & Modification Tool")
        subtitle.setObjectName("subtitleLabel")
        
        title_section.addWidget(title)
        title_section.addWidget(subtitle)
        
        layout.addLayout(title_section)
        layout.addStretch()
        
        return header
    
    def create_left_panel(self) -> QWidget:
        """Create the left panel with file selection and actions."""
        # Scroll area for left panel
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        container = QWidget()
        scroll_area.setWidget(container)
        
        layout = QVBoxLayout(container)
        layout.setSpacing(15)
        layout.setContentsMargins(5, 5, 10, 5)
        
        # Drop zone & Browse
        drop_layout = QVBoxLayout()
        drop_layout.setContentsMargins(15, 15, 15, 15)
        drop_layout.setSpacing(12)
        
        self.drop_zone = DropZone()
        drop_layout.addWidget(self.drop_zone)
        
        self.browse_btn = QPushButton("📂 Browse Files")
        self.browse_btn.setObjectName("primaryButton")
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        drop_layout.addWidget(self.browse_btn)
        
        layout.addWidget(Card("File Selection", drop_layout))
        
        # Current file info
        file_layout = QVBoxLayout()
        file_layout.setContentsMargins(15, 15, 15, 15)
        file_layout.setSpacing(10)
        
        self.file_name_label = QLabel("No file selected")
        self.file_name_label.setWordWrap(True)
        self.file_name_label.setStyleSheet("color: #89b4fa; padding: 2px;")
        
        self.file_size_label = QLabel("")
        self.file_size_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        
        file_layout.addWidget(self.file_name_label)
        file_layout.addWidget(self.file_size_label)
        
        self.file_card = Card("Current File", file_layout)
        layout.addWidget(self.file_card)
        
        # Risk indicator
        risk_layout = QVBoxLayout()
        risk_layout.setContentsMargins(15, 15, 15, 15)
        self.risk_indicator = RiskIndicator()
        risk_layout.addWidget(self.risk_indicator)

        layout.addWidget(Card("Privacy Risk Score", risk_layout))
        
        # Action buttons
        actions_layout = QVBoxLayout()
        actions_layout.setContentsMargins(15, 15, 15, 15)
        actions_layout.setSpacing(10)
        
        self.scan_btn = QPushButton("🔍 Scan Metadata")
        self.scan_btn.setEnabled(False)
        self.scan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self.clean_btn = QPushButton("🧹 Clean Metadata")
        self.clean_btn.setObjectName("dangerButton")
        self.clean_btn.setEnabled(False)
        self.clean_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Inject section
        inject_layout = QHBoxLayout()
        
        self.inject_btn = QPushButton("💉 Inject")
        self.inject_btn.setObjectName("successButton")
        self.inject_btn.setEnabled(False)
        self.inject_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self.profile_combo = QComboBox()
        self.profile_combo.addItems(["smartphone", "dslr", "scanner"])
        self.profile_combo.setMinimumWidth(100)
        
        self.region_combo = QComboBox()
        self.region_combo.addItems(["us", "eu", "asia"])
        
        inject_layout.addWidget(self.inject_btn)
        inject_layout.addWidget(self.profile_combo)
        inject_layout.addWidget(self.region_combo)
        
        actions_layout.addWidget(self.scan_btn)
        actions_layout.addWidget(self.clean_btn)
        actions_layout.addLayout(inject_layout)
        
        layout.addWidget(Card("Actions", actions_layout))
        
        # Progress indicator
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color: #a6adc8;")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.progress_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        layout.addStretch()
        
        return scroll_area
    
    def create_right_panel(self) -> QWidget:
        """Create the right panel with metadata display."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(15)
        layout.setContentsMargins(10, 5, 5, 5)
        
        # Metadata table
        table_layout = QVBoxLayout()
        table_layout.setContentsMargins(15, 15, 15, 15)
        
        self.metadata_table = QTableWidget()
        self.metadata_table.setColumnCount(4)
        self.metadata_table.setHorizontalHeaderLabels([
            "Field", "Value", "Category", "Risk Level"
        ])
        
        header = self.metadata_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        
        self.metadata_table.setAlternatingRowColors(True)
        self.metadata_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
        table_layout.addWidget(self.metadata_table)
        layout.addWidget(Card("Extracted Metadata", table_layout), 1)
        
        # Details section
        details_layout = QVBoxLayout()
        details_layout.setContentsMargins(15, 15, 15, 15)
        
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setMaximumHeight(180)
        self.details_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 12px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                line-height: 1.4;
            }
        """)
        
        details_layout.addWidget(self.details_text)
        layout.addWidget(Card("Risk Analysis Details", details_layout))
        
        return panel
    
    def setup_connections(self):
        """Connect signals and slots."""
        self.drop_zone.fileDropped.connect(self.load_file)
        self.browse_btn.clicked.connect(self.browse_files)
        self.scan_btn.clicked.connect(self.scan_file)
        self.clean_btn.clicked.connect(self.clean_file)
        self.inject_btn.clicked.connect(self.inject_metadata)
    
    def browse_files(self):
        """Open file browser dialog."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select File",
            "",
            "All Supported Files (*.jpg *.jpeg *.png *.tiff *.tif *.gif *.bmp *.webp "
            "*.pdf *.mp3 *.flac *.ogg *.m4a *.wav *.mp4 *.mov *.avi *.mkv "
            "*.docx *.xlsx *.pptx);;"
            "Images (*.jpg *.jpeg *.png *.tiff *.tif *.gif *.bmp *.webp);;"
            "PDF Files (*.pdf);;"
            "Audio Files (*.mp3 *.flac *.ogg *.m4a *.wav);;"
            "Video Files (*.mp4 *.mov *.avi *.mkv);;"
            "Office Documents (*.docx *.xlsx *.pptx);;"
            "All Files (*.*)"
        )
        
        if file_path:
            self.load_file(Path(file_path))
    
    def load_file(self, file_path: Path):
        """Load a file for processing."""
        self.current_file = file_path
        self.current_record = None
        self.current_risk = None
        
        # Update file info
        self.file_name_label.setText(file_path.name)
        
        size = file_path.stat().st_size
        if size < 1024:
            size_str = f"{size} bytes"
        elif size < 1024 * 1024:
            size_str = f"{size / 1024:.1f} KB"
        else:
            size_str = f"{size / (1024 * 1024):.1f} MB"
        
        self.file_size_label.setText(f"Path: {file_path}\nSize: {size_str}")
        
        # Enable buttons
        self.scan_btn.setEnabled(True)
        self.clean_btn.setEnabled(True)
        self.inject_btn.setEnabled(True)
        
        # Clear previous results
        self.metadata_table.setRowCount(0)
        self.details_text.clear()
        self.risk_indicator.set_score(0)
        self.risk_indicator.level_label.setText("Click 'Scan' to analyze")
        
        self.statusBar.showMessage(f"Loaded: {file_path.name}")
        
        # Auto-scan
        self.scan_file()
    
    def scan_file(self):
        """Scan the current file for metadata."""
        if not self.current_file:
            return
        
        self.set_busy(True, "Scanning metadata...")
        
        self.worker = WorkerThread("scan", self.current_file)
        self.worker.finished.connect(self.on_scan_finished)
        self.worker.error.connect(self.on_error)
        self.worker.progress.connect(self.on_progress)
        self.worker.start()
    
    def on_scan_finished(self, result: dict):
        """Handle scan completion."""
        self.set_busy(False)
        
        self.current_record = result["record"]
        self.current_risk = result["risk"]
        
        # Update risk indicator
        self.risk_indicator.set_score(self.current_risk.score)
        
        # Populate metadata table
        self.metadata_table.setRowCount(0)
        
        for field in self.current_record.fields:
            row = self.metadata_table.rowCount()
            self.metadata_table.insertRow(row)
            
            # Field key/name
            self.metadata_table.setItem(row, 0, QTableWidgetItem(field.key))
            
            # Value (truncate if too long)
            value_str = str(field.value)
            if len(value_str) > 100:
                value_str = value_str[:97] + "..."
            self.metadata_table.setItem(row, 1, QTableWidgetItem(value_str))
            
            # Category
            category_str = str(field.category) if field.category else "General"
            self.metadata_table.setItem(row, 2, QTableWidgetItem(category_str))
            
            # Risk level color coding based on field's risk_level
            risk_item = QTableWidgetItem("●")
            field_key_lower = field.key.lower()
            if field_key_lower in ["gps", "gpsinfo", "author", "creator", "make", "model", "software"]:
                risk_item.setForeground(QColor("#f38ba8"))  # Red
            elif field_key_lower in ["datetime", "datetimeoriginal", "createdate"]:
                risk_item.setForeground(QColor("#fab387"))  # Orange
            else:
                risk_item.setForeground(QColor("#a6e3a1"))  # Green
            
            self.metadata_table.setItem(row, 3, risk_item)
        
        # Update details
        details = f"📊 Metadata Analysis Results\n"
        details += f"{'='*40}\n\n"
        details += f"Total Fields: {len(self.current_record.fields)}\n"
        details += f"File Format: {self.current_record.file_type}\n"
        details += f"Privacy Risk Score: {self.current_risk.score}/100\n"
        details += f"Risk Level: {self.current_risk.level}\n\n"
        
        # Show critical fields
        if self.current_risk.critical_fields:
            details += "🚨 Critical Privacy Concerns:\n"
            for field in self.current_risk.critical_fields[:5]:
                details += f"  • {field}\n"
        
        # Show high risk fields
        if self.current_risk.high_fields:
            details += "\n⚠️ High Risk Fields:\n"
            for field in self.current_risk.high_fields[:5]:
                details += f"  • {field}\n"
        
        # Show exposure indicators
        exposures = []
        if self.current_risk.location_exposed:
            exposures.append("📍 Location data exposed")
        if self.current_risk.identity_exposed:
            exposures.append("👤 Identity information exposed")
        if self.current_risk.device_fingerprint:
            exposures.append("📱 Device fingerprint detected")
        if self.current_risk.pii_detected:
            exposures.append("🔐 PII detected")
        
        if exposures:
            details += "\n🔴 Exposure Indicators:\n"
            for exp in exposures:
                details += f"  {exp}\n"
        
        if self.current_risk.recommendations:
            details += "\n💡 Recommendations:\n"
            for rec in self.current_risk.recommendations[:3]:
                details += f"  • {rec}\n"
        
        self.details_text.setPlainText(details)
        
        self.statusBar.showMessage(
            f"Scan complete: {len(self.current_record.fields)} fields found, "
            f"risk score: {self.current_risk.score}/100"
        )
    
    def clean_file(self):
        """Clean metadata from the current file."""
        if not self.current_file:
            return
        
        reply = QMessageBox.question(
            self,
            "Confirm Clean",
            f"This will remove all metadata from:\n{self.current_file.name}\n\n"
            "A backup will be created. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        self.set_busy(True, "Cleaning metadata...")
        
        self.worker = WorkerThread("clean", self.current_file)
        self.worker.finished.connect(self.on_clean_finished)
        self.worker.error.connect(self.on_error)
        self.worker.progress.connect(self.on_progress)
        self.worker.start()
    
    def on_clean_finished(self, result: dict):
        """Handle clean completion."""
        self.set_busy(False)
        
        QMessageBox.information(
            self,
            "Clean Complete",
            f"Successfully removed metadata from:\n{self.current_file.name}\n\n"
            "A backup was created in the .originals folder."
        )
        
        self.statusBar.showMessage("Metadata cleaned successfully")
        
        # Re-scan to show updated state
        self.scan_file()
    
    def inject_metadata(self):
        """Inject dummy metadata into the current file."""
        if not self.current_file:
            return
        
        profile = self.profile_combo.currentText()
        region = self.region_combo.currentText()
        
        reply = QMessageBox.question(
            self,
            "Confirm Injection",
            f"This will inject {profile} metadata into:\n{self.current_file.name}\n\n"
            f"Profile: {profile}\nRegion: {region}\n\n"
            "A backup will be created. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        self.set_busy(True, f"Injecting {profile} metadata...")
        
        self.worker = WorkerThread(
            "inject", 
            self.current_file, 
            profile=profile, 
            region=region
        )
        self.worker.finished.connect(self.on_inject_finished)
        self.worker.error.connect(self.on_error)
        self.worker.progress.connect(self.on_progress)
        self.worker.start()
    
    def on_inject_finished(self, result: dict):
        """Handle inject completion."""
        self.set_busy(False)
        
        QMessageBox.information(
            self,
            "Injection Complete",
            f"Successfully injected dummy metadata into:\n{self.current_file.name}\n\n"
            "A backup was created in the .originals folder."
        )
        
        self.statusBar.showMessage("Metadata injected successfully")
        
        # Re-scan to show updated state
        self.scan_file()
    
    def on_error(self, error_msg: str):
        """Handle worker thread errors."""
        self.set_busy(False)
        
        QMessageBox.critical(
            self,
            "Error",
            f"An error occurred:\n\n{error_msg}"
        )
        
        self.statusBar.showMessage(f"Error: {error_msg}")
    
    def on_progress(self, value: int, message: str):
        """Handle progress updates."""
        self.progress_bar.setValue(value)
        self.progress_label.setText(message)
    
    def set_busy(self, busy: bool, message: str = ""):
        """Set the busy state of the UI."""
        self.progress_bar.setVisible(busy)
        self.progress_label.setText(message if busy else "")
        
        self.scan_btn.setEnabled(not busy and self.current_file is not None)
        self.clean_btn.setEnabled(not busy and self.current_file is not None)
        self.inject_btn.setEnabled(not busy and self.current_file is not None)
        self.browse_btn.setEnabled(not busy)
        self.drop_zone.setEnabled(not busy)
        
        if busy:
            self.progress_bar.setValue(0)
