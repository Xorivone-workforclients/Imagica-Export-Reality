"""
Dark Title Bar Module for PyQt5 Applications
============================================

This module provides functionality to enable dark title bars on Windows 10/11
and also includes a custom title bar implementation as a fallback.

Usage:
    from dark_titlebar import enable_dark_titlebar, CustomTitleBar
    
    # In your MainWindow.__init__():
    enable_dark_titlebar(self)
"""

import ctypes
from ctypes import wintypes
import sys
from PyQt5.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton, 
                             QLabel, QMainWindow, QApplication)
from PyQt5.QtGui import QIcon, QPainter, QFont, QPixmap
from PyQt5.QtCore import QPoint, Qt


def enable_dark_titlebar(window):
    """
    Enable dark title bar for Windows 10/11 applications.
    
    Args:
        window: QMainWindow or QWidget instance
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Ensure the window is created and has a valid handle
        if not window.winId():
            return False
            
        hwnd = int(window.winId())
        
        # Windows 10 version 1903 and later constants
        DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1 = 19
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        
        # Get the DWM API function
        set_window_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
        value = ctypes.c_int(1)  # Enable dark mode
        
        # Try the newer attribute first (Windows 10 20H1+)
        result = set_window_attribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_int(DWMWA_USE_IMMERSIVE_DARK_MODE),
            ctypes.byref(value),
            ctypes.sizeof(value)
        )
        
        # If that fails, try the older attribute (Windows 10 1903-1909)
        if result != 0:
            result = set_window_attribute(
                ctypes.c_void_p(hwnd),
                ctypes.c_int(DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1),
                ctypes.byref(value),
                ctypes.sizeof(value)
            )
        
        return result == 0
        
    except Exception as e:
        print(f"Failed to enable dark title bar: {e}")
        return False


def set_window_dark_titlebar_on_show(window):
    """
    Decorator/wrapper to automatically set dark title bar when window is shown.
    
    Args:
        window: QMainWindow instance
    """
    original_show_event = window.showEvent
    
    def new_show_event(event):
        original_show_event(event)
        if not hasattr(window, '_dark_titlebar_applied'):
            # Small delay to ensure window is fully created
            QApplication.processEvents()
            enable_dark_titlebar(window)
            window._dark_titlebar_applied = True
    
    window.showEvent = new_show_event


class CustomTitleBar(QWidget):
    """
    Custom title bar widget with dark styling.
    Use this as a fallback when native dark title bar doesn't work.
    """
    
    def __init__(self, parent=None, title="Application"):
        super().__init__(parent)
        self.parent = parent
        self.title = title
        self.start_pos = None
        
        self.setFixedHeight(40)
        self.setStyleSheet("""
            CustomTitleBar {
                background-color: #262624;
                border-bottom: 1px solid #3a3a3a;
            }
        """)
        
        self.setup_ui()
        self.setMouseTracking(True)
    
    def setup_ui(self):
        """Setup the title bar UI components."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 0, 0)
        layout.setSpacing(0)
        
        # Icon
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(30, 30)
        
        # Title
        self.title_label = QLabel(self.title)
        self.title_label.setStyleSheet("""
            QLabel {
                color: white;
                font-weight: bold;
                padding-left: 8px;
                font-size: 16px;
            }
        """)
        
        # Add widgets to layout
        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label)
        layout.addStretch()
        
        # Control buttons
        self.minimize_btn = self.create_control_button("−", self.minimize_window)
        self.maximize_btn = self.create_control_button("□", self.maximize_window)
        self.close_btn = self.create_control_button("×", self.close_window)
        
        # Special styling for close button
        self.close_btn.setStyleSheet(self.close_btn.styleSheet() + """
            QPushButton:hover {
                background-color: #e74c3c !important;
                color: white !important;
            }
        """)
        
        layout.addWidget(self.minimize_btn)
        layout.addWidget(self.maximize_btn)
        layout.addWidget(self.close_btn)
    
    def create_control_button(self, text, callback):
        """Create a window control button."""
        btn = QPushButton(text)
        btn.setFixedSize(40, 40)
        btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: white;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #5a5a5a;
            }
        """)
        btn.clicked.connect(callback)
        return btn
    
    def set_icon(self, icon_path_or_qicon):
        """Set the window icon."""
        try:
            if isinstance(icon_path_or_qicon, str):
                # It's a file path
                pixmap = QPixmap(icon_path_or_qicon).scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.icon_label.setPixmap(pixmap)
            elif isinstance(icon_path_or_qicon, QIcon):
                # It's a QIcon
                pixmap = icon_path_or_qicon.pixmap(24, 24)
                self.icon_label.setPixmap(pixmap)
            elif isinstance(icon_path_or_qicon, QPixmap):
                # It's a QPixmap
                scaled = icon_path_or_qicon.scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.icon_label.setPixmap(scaled)
        except Exception as e:
            print(f"Failed to set icon: {e}")
    
    def set_title(self, title):
        """Update the title text."""
        self.title = title
        self.title_label.setText(title)
    
    def minimize_window(self):
        """Minimize the parent window."""
        if self.parent:
            self.parent.showMinimized()
    
    def maximize_window(self):
        """Toggle maximize/restore the parent window."""
        if self.parent:
            if self.parent.isMaximized():
                self.parent.showNormal()
                self.maximize_btn.setText("□")
            else:
                self.parent.showMaximized()
                self.maximize_btn.setText("❐")
    
    def close_window(self):
        """Close the parent window."""
        if self.parent:
            self.parent.close()
    
    def mousePressEvent(self, event):
        """Handle mouse press for window dragging."""
        if event.button() == Qt.LeftButton:
            self.start_pos = event.globalPos() - self.parent.frameGeometry().topLeft()
    
    def mouseMoveEvent(self, event):
        """Handle mouse move for window dragging."""
        if event.buttons() == Qt.LeftButton and self.start_pos and self.parent:
            if not self.parent.isMaximized():  # Don't drag when maximized
                self.parent.move(event.globalPos() - self.start_pos)
    
    def mouseDoubleClickEvent(self, event):
        """Handle double-click to maximize/restore."""
        if event.button() == Qt.LeftButton:
            self.maximize_window()


class DarkTitleBarMixin:
    """
    Mixin class to add dark title bar functionality to any QMainWindow.
    
    Usage:
        class MyWindow(QMainWindow, DarkTitleBarMixin):
            def __init__(self):
                super().__init__()
                self.setup_dark_titlebar()
    """
    
    def setup_dark_titlebar(self, use_custom=False):
        """
        Setup dark title bar for the window.
        
        Args:
            use_custom (bool): Force use of custom title bar instead of native
        """
        if not use_custom:
            # Try native dark title bar first
            self._setup_native_dark_titlebar()
        else:
            # Use custom title bar
            self._setup_custom_titlebar()
    
    def _setup_native_dark_titlebar(self):
        """Setup native Windows dark title bar."""
        # Hook into the show event to apply dark title bar
        original_show_event = self.showEvent if hasattr(self, 'showEvent') else lambda x: None
        
        def enhanced_show_event(event):
            if hasattr(self, '_original_show_event'):
                self._original_show_event(event)
            else:
                super(type(self), self).showEvent(event)
            
            # Apply dark title bar after window is shown
            if not hasattr(self, '_dark_titlebar_applied'):
                QApplication.processEvents()
                success = enable_dark_titlebar(self)
                if success:
                    print("Dark title bar enabled successfully")
                else:
                    print("Failed to enable native dark title bar")
                self._dark_titlebar_applied = True
        
        self._original_show_event = original_show_event
        self.showEvent = enhanced_show_event
    
    def _setup_custom_titlebar(self):
        """Setup custom dark title bar."""
        # Make window frameless
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        
        # Create container for title bar + content
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(1, 1, 1, 1)
        container_layout.setSpacing(0)
        
        # Add border to container
        container.setStyleSheet("""
            QWidget {
                background-color: #262624;
                border: 1px solid #3a3a3a;
            }
        """)
        
        # Create and add custom title bar
        self.custom_title_bar = CustomTitleBar(self, self.windowTitle())
        if hasattr(self, 'windowIcon') and not self.windowIcon().isNull():
            self.custom_title_bar.set_icon(self.windowIcon())
        
        container_layout.addWidget(self.custom_title_bar)
        
        # Move existing central widget to container
        old_central = self.centralWidget()
        if old_central:
            old_central.setParent(None)
            container_layout.addWidget(old_central)
        
        self.setCentralWidget(container)


# Convenience functions
def apply_dark_titlebar_to_window(window, use_custom=False):
    """
    Apply dark title bar to any QMainWindow instance.
    
    Args:
        window: QMainWindow instance
        use_custom (bool): Use custom title bar instead of native
    """
    if use_custom:
        # This would require more complex implementation to retrofit
        print("Custom title bar retrofit not implemented. Use DarkTitleBarMixin instead.")
        return False
    else:
        set_window_dark_titlebar_on_show(window)
        return True


def is_dark_mode_supported():
    """
    Check if the current system supports dark title bars.
    
    Returns:
        bool: True if dark mode is supported
    """
    try:
        import platform
        if platform.system() != "Windows":
            return False
            
        # Check Windows version
        version = platform.version().split('.')
        major = int(version[0])
        build = int(version[2]) if len(version) > 2 else 0
        
        # Windows 10 1903 (build 18362) or later
        return major >= 10 and build >= 18362
    except:
        return False


# Example usage and testing
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel
    import sys
    
    class TestWindow(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Dark Title Bar Test")
            self.setGeometry(100, 100, 800, 600)
            
            # Set up a simple central widget
            label = QLabel("Dark Title Bar Test\nThe title bar should be dark!")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("background-color: #262624; color: white; font-size: 16px;")
            self.setCentralWidget(label)
            
            # Apply dark title bar
            set_window_dark_titlebar_on_show(self)
    
    app = QApplication(sys.argv)
    
    # Set dark theme for the application
    app.setStyle("Fusion")
    palette = app.palette()
    palette.setColor(palette.Window, Qt.darkGray)
    palette.setColor(palette.WindowText, Qt.white)
    app.setPalette(palette)
    
    window = TestWindow()
    window.show()
    
    print(f"Dark mode supported: {is_dark_mode_supported()}")
    
    sys.exit(app.exec_())