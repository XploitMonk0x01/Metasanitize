"""MetaSanitize GUI Application Entry Point."""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from .main_window import MainWindow


class MetaSanitizeApp:
    """Main application class for MetaSanitize GUI."""
    
    def __init__(self, args=None):
        """Initialize the application."""
        # Enable high DPI scaling BEFORE creating QApplication
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        
        self.app = QApplication(args or sys.argv)
        self.app.setApplicationName("MetaSanitize")
        self.app.setApplicationVersion("1.0.0")
        self.app.setOrganizationName("MetaSanitize")
        
        # Set application-wide font
        font = QFont("Segoe UI", 10)
        self.app.setFont(font)
        
        # Apply modern stylesheet
        self.app.setStyleSheet(self._get_stylesheet())
        
        self.window = MainWindow()
    
    def _get_stylesheet(self) -> str:
        """Return the application stylesheet."""
        return """
            QMainWindow {
                background-color: #181825;
            }
            
            QWidget {
                background-color: #181825;
                color: #cdd6f4;
                font-family: 'Segoe UI', 'Arial', sans-serif;
            }
            
            QLabel {
                color: #cdd6f4;
                font-size: 12px;
            }
            
            QLabel#titleLabel {
                font-size: 26px;
                font-weight: bold;
                color: #89b4fa;
                padding: 5px;
            }
            
            QLabel#subtitleLabel {
                font-size: 12px;
                color: #a6adc8;
                padding-left: 5px;
            }
            
            QPushButton {
                background-color: #45475a;
                color: #cdd6f4;
                border: 1px solid #585b70;
                border-radius: 8px;
                padding: 12px 18px;
                font-size: 13px;
                font-weight: 600;
                min-height: 40px;
            }
            
            QPushButton:hover {
                background-color: #585b70;
                border-color: #89b4fa;
            }
            
            QPushButton:pressed {
                background-color: #313244;
            }

            QPushButton:disabled {
                background-color: #313244;
                color: #6c7086;
                border-color: #45475a;
            }
            
            QPushButton#primaryButton {
                background-color: #89b4fa;
                color: #11111b;
                border: none;
                font-weight: bold;
            }
            
            QPushButton#primaryButton:hover {
                background-color: #b4befe;
            }

            QPushButton#primaryButton:disabled {
                background-color: #45475a;
                color: #6c7086;
            }
            
            QPushButton#dangerButton {
                background-color: #f38ba8;
                color: #11111b;
                border: none;
                font-weight: bold;
            }
            
            QPushButton#dangerButton:hover {
                background-color: #eba0ac;
            }

            QPushButton#dangerButton:disabled {
                background-color: #45475a;
                color: #6c7086;
            }
            
            QPushButton#successButton {
                background-color: #a6e3a1;
                color: #11111b;
                border: none;
                font-weight: bold;
            }
            
            QPushButton#successButton:hover {
                background-color: #94e2d5;
            }

            QPushButton#successButton:disabled {
                background-color: #45475a;
                color: #6c7086;
            }
            
            QTableWidget {
                background-color: #1e1e2e;
                border: 2px solid #313244;
                border-radius: 10px;
                gridline-color: #313244;
                selection-background-color: #45475a;
                font-size: 12px;
            }
            
            QTableWidget::item {
                padding: 10px 8px;
                border-bottom: 1px solid #313244;
                color: #cdd6f4;
            }
            
            QTableWidget::item:selected {
                background-color: #45475a;
                color: #cdd6f4;
            }
            
            QHeaderView::section {
                background-color: #313244;
                color: #89b4fa;
                font-weight: bold;
                font-size: 12px;
                padding: 12px 10px;
                border: none;
                border-bottom: 2px solid #89b4fa;
            }
            
            QLineEdit {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 2px solid #313244;
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 12px;
            }
            
            QLineEdit:focus {
                border-color: #89b4fa;
            }
            
            QComboBox {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 2px solid #313244;
                border-radius: 8px;
                padding: 8px 14px;
                min-height: 36px;
                font-size: 12px;
                font-weight: 500;
            }
            
            QComboBox:hover {
                border-color: #89b4fa;
            }
            
            QComboBox::drop-down {
                border: none;
                width: 32px;
                background-color: transparent;
            }
            
            QComboBox::down-arrow {
                width: 12px;
                height: 12px;
            }
            
            QComboBox QAbstractItemView {
                background-color: #1e1e2e;
                color: #cdd6f4;
                selection-background-color: #45475a;
                border: 2px solid #313244;
                border-radius: 6px;
                padding: 5px;
            }
            
            QProgressBar {
                background-color: #1e1e2e;
                border: 2px solid #313244;
                border-radius: 10px;
                height: 20px;
                text-align: center;
                font-size: 11px;
                color: #cdd6f4;
            }
            
            QProgressBar::chunk {
                border-radius: 8px;
            }
            
            /* Modern Card Styling */
            QFrame[class="Card"] {
                background-color: #1e1e2e;
                border: 1px solid #313244;
                border-radius: 12px;
            }
            
            QLabel[class="CardHeader"] {
                background-color: #252538;
                color: #89b4fa;
                font-weight: bold;
                font-size: 13px;
                padding: 12px 16px;
                border-top-left-radius: 11px;
                border-top-right-radius: 11px;
                border-bottom: 1px solid #313244;
            }
            
            QWidget[class="CardBody"] {
                background-color: #1e1e2e;
                border-bottom-left-radius: 11px;
                border-bottom-right-radius: 11px;
            }

            QScrollArea {
                border: none;
                background-color: transparent;
            }
            
            QScrollBar:vertical {
                background-color: #1e1e2e;
                width: 14px;
                border-radius: 7px;
                margin: 2px;
            }
            
            QScrollBar::handle:vertical {
                background-color: #45475a;
                border-radius: 5px;
                min-height: 30px;
            }
            
            QScrollBar::handle:vertical:hover {
                background-color: #89b4fa;
            }
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            
            QTabWidget::pane {
                border: 2px solid #313244;
                border-radius: 10px;
                background-color: #1e1e2e;
            }
            
            QTabBar::tab {
                background-color: #313244;
                color: #a6adc8;
                padding: 12px 24px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                margin-right: 3px;
                font-weight: 500;
            }
            
            QTabBar::tab:hover {
                background-color: #45475a;
                color: #cdd6f4;
            }
            
            QTabBar::tab:selected {
                background-color: #89b4fa;
                color: #11111b;
                font-weight: 600;
            }
            
            QStatusBar {
                background-color: #11111b;
                color: #a6adc8;
                padding: 8px 15px;
                font-size: 12px;
                border-top: 1px solid #313244;
            }
            
            QFrame#dropZone {
                background-color: #1e1e2e;
                border: 3px dashed #45475a;
                border-radius: 16px;
            }
            
            QFrame#dropZone:hover {
                border-color: #89b4fa;
                background-color: #181825;
                border-style: solid;
            }
            
            QFrame#riskIndicator {
                border-radius: 12px;
                border: 2px solid #313244;
            }
            
            QTextEdit {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 2px solid #313244;
                border-radius: 10px;
                padding: 12px;
                font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                selection-background-color: #45475a;
            }
            
            QSplitter::handle {
                background-color: #313244;
                width: 2px;
            }
            
            QSplitter::handle:hover {
                background-color: #89b4fa;
            }
        """
    
    def run(self) -> int:
        """Run the application event loop."""
        self.window.show()
        return self.app.exec()


def main():
    """Main entry point for GUI application."""
    app = MetaSanitizeApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
