import sys
import numpy as np
import cv2
import tempfile
import os
import shutil
import ctypes
import time
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QMainWindow, QApplication, QLabel, QFileDialog, QAction,
                             QToolBar, QVBoxLayout, QWidget, QScrollArea, QMessageBox,
                             QInputDialog, QMenu, QRubberBand, QPushButton, QHBoxLayout, 
                             QSizePolicy, QSlider, QColorDialog, QToolButton)
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QBrush, QCursor, QIcon
from PyQt5.QtCore import Qt, QPoint, QRect, QSize, QEvent
from collage import SmartA4CollageDialog
from Titlebar import enable_dark_titlebar, set_window_dark_titlebar_on_show


def set_dark_theme(app):
    app.setStyle("Fusion")
    dark_palette = app.palette()
    
    # Base colors
    dark_palette.setColor(dark_palette.Window, QColor(45, 45, 48))
    dark_palette.setColor(dark_palette.WindowText, Qt.white)
    dark_palette.setColor(dark_palette.Base, QColor(30, 30, 30))
    dark_palette.setColor(dark_palette.AlternateBase, QColor(45, 45, 48))
    dark_palette.setColor(dark_palette.ToolTipBase, QColor(53, 53, 53))
    dark_palette.setColor(dark_palette.ToolTipText, Qt.white)
    dark_palette.setColor(dark_palette.Text, Qt.white)
    dark_palette.setColor(dark_palette.Button, QColor(53, 53, 53))
    dark_palette.setColor(dark_palette.ButtonText, Qt.white)
    dark_palette.setColor(dark_palette.BrightText, Qt.red)
    dark_palette.setColor(dark_palette.Link, QColor(100, 149, 237))
    dark_palette.setColor(dark_palette.Highlight, QColor(97, 63, 138))  # Purple highlight
    dark_palette.setColor(dark_palette.HighlightedText, Qt.white)
    
    # Disabled colors
    dark_palette.setColor(dark_palette.Disabled, dark_palette.Text, QColor(127, 127, 127))
    dark_palette.setColor(dark_palette.Disabled, dark_palette.ButtonText, QColor(127, 127, 127))
    
    app.setPalette(dark_palette)
    app.setStyleSheet("""
        QToolTip {
            color: #ffffff;
            background-color: #2a2a2a;
            border: 1px solid #3a3a3a;
        }
        
        QMenuBar {
            background-color: #2d2d2d;
        }
        
        QMenuBar::item {
            background: transparent;
            padding: 5px 10px;
        }
        
        QMenuBar::item:selected {
            background: #3a3a3a;
        }
        
        QMenuBar::item:pressed {
            background: #4a4a4a;
        }
        
        QMenu {
            background-color: #2d2d2d;
            border: 1px solid #3a3a3a;
        }
        
        QMenu::item:selected {
            background-color: #61408a;
        }
        
        QPushButton {
            background-color: #3a3a3a;
            border: 1px solid #4a4a4a;
            border-radius: 4px;
            padding: 5px 10px;
            min-width: 80px;
        }
        
        QPushButton:hover {
            background-color: #4a4a4a;
            border: 1px solid #5a5a5a;
        }
        
        QPushButton:pressed {
            background-color: #61408a;
            border: 1px solid #71409a;
        }
        
        QPushButton:disabled {
            background-color: #2a2a2a;
            border: 1px solid #3a3a3a;
            color: #7a7a7a;
        }
        
        QComboBox {
            background-color: #3a3a3a;
            border: 1px solid #4a4a4a;
            border-radius: 4px;
            padding: 3px 5px;
            min-width: 100px;
        }
        
        QComboBox:hover {
            background-color: #4a4a4a;
            border: 1px solid #5a5a5a;
        }
        
        QComboBox::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border-left-width: 1px;
            border-left-color: #4a4a4a;
            border-left-style: solid;
            border-top-right-radius: 4px;
            border-bottom-right-radius: 4px;
        }
        
        QComboBox QAbstractItemView {
            background-color: #3a3a3a;
            border: 1px solid #4a4a4a;
            selection-background-color: #61408a;
        }
        
        QScrollBar:vertical {
            border: none;
            background: #2d2d2d;
            width: 10px;
            margin: 0px 0px 0px 0px;
        }
        
        QScrollBar::handle:vertical {
            background: #4a4a4a;
            min-height: 20px;
            border-radius: 4px;
        }
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            background: none;
            height: 0px;
        }
        
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
            background: none;
        }
        
        QScrollBar:horizontal {
            border: none;
            background: #2d2d2d;
            height: 10px;
            margin: 0px 0px 0px 0px;
        }
        
        QScrollBar::handle:horizontal {
            background: #4a4a4a;
            min-width: 20px;
            border-radius: 4px;
        }
        
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            background: none;
            width: 0px;
        }
        
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
            background: none;
        }
        
        QSlider::groove:horizontal {
            height: 8px;
            background: #3a3a3a;
            border-radius: 4px;
        }
        
        QSlider::handle:horizontal {
            background: #61408a;
            border: 1px solid #4a4a4a;
            width: 18px;
            margin: -5px 0;
            border-radius: 9px;
        }
        
        QSlider::sub-page:horizontal {
            background: #61408a;
            border-radius: 4px;
        }
        
        QStatusBar {
            background-color: #2d2d2d;
            border-top: 1px solid #3a3a3a;
        }
        
        QLabel {
            color: #ffffff;
        }
        
        QRubberBand {
            border: 2px solid #61408a;
            background-color: rgba(97, 63, 138, 50);
        }
                      
    """)


class ImageProcessor:
    def __init__(self):
        self.images = []  # List of all loaded images
        self.current_index = -1  # Index of the currently displayed image
        self.history = []  # History for undo/redo
        self.history_index = -1
        self.image_histories = {}  # Separate history for each image
        
    @property
    def current(self):
        """Get the currently active image."""
        if 0 <= self.current_index < len(self.images):
            return self.images[self.current_index]
        return None
        
    @current.setter
    def current(self, value):
        """Set the currently active image."""
        if 0 <= self.current_index < len(self.images):
            self.images[self.current_index] = value
        else:
            raise IndexError("Current index out of range")
            
    def load(self, filepath):
        """Load an image and add it to the list."""
        # Handle regular image files
        img = cv2.imread(filepath)
        if img is None:
            raise ValueError("Failed to load image")
        
        self.images.append(img)
        self.current_index = len(self.images) - 1
        self._save_to_history()
        
    def remove_image(self, index):
        """Remove an image from the list."""
        if 0 <= index < len(self.images):
            # Remove from images list
            self.images.pop(index)
            
            # Remove from history
            if index in self.image_histories:
                del self.image_histories[index]
            
            # Adjust current_index
            if self.current_index >= len(self.images):
                self.current_index = len(self.images) - 1
            
            # Update history for new current image
            if self.current_index >= 0:
                self._load_history_for_image(self.current_index)
            
            return True
        return False
        
    def set_current_index(self, index):
        """Switch to a different image."""
        if 0 <= self.current_index < len(self.images):
            self._save_current_history()
        
        if 0 <= index < len(self.images):
            self.current_index = index
            self._load_history_for_image(index)
            return True
        return False
    
    def _save_current_history(self):
        """Save current image's history."""
        if self.current_index >= 0:
            self.image_histories[self.current_index] = {
                'history': self.history.copy(),
                'history_index': self.history_index
            }
    
    def _load_history_for_image(self, index):
        """Load history for specified image."""
        if index in self.image_histories:
            self.history = self.image_histories[index]['history'].copy()
            self.history_index = self.image_histories[index]['history_index']
        else:
            self.history = []
            self.history_index = -1
            self._save_to_history()
    
    def _save_to_history(self, max_history=20):
        """Add current image to history with max limit"""
        if self.current is not None:
            # Truncate history if we're not at the end
            if self.history_index < len(self.history) - 1:
                self.history = self.history[:self.history_index + 1]
            
            # Add current state to history
            self.history.append(self.current.copy())
            self.history_index = len(self.history) - 1
            
            # Limit history size
            if len(self.history) > max_history:
                self.history.pop(0)
                self.history_index -= 1

    def undo(self):
        """Revert to previous state"""
        if self.history_index > 0:
            self.history_index -= 1
            self.current = self.history[self.history_index].copy()
            return True
        return False

    def redo(self):
        """Redo to next state"""
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.current = self.history[self.history_index].copy()
            return True
        return False

    def save(self, filepath):
        if self.current is not None:
            success = cv2.imwrite(filepath, self.current)
            if not success:
                raise ValueError("Failed to save image")

    def reset(self):
        if len(self.history) > 0:
            self.current = self.history[0].copy()
            self.history_index = 0
            self._save_to_history()

    def rotate(self, clockwise=True):
        if self.current is not None:
            angle = -90 if clockwise else 90
            self.current = cv2.rotate(self.current, cv2.ROTATE_90_CLOCKWISE if clockwise else cv2.ROTATE_90_COUNTERCLOCKWISE)
            self._save_to_history()

    def flip(self, horizontal=True):
        if self.current is not None:
            self.current = cv2.flip(self.current, 1 if horizontal else 0)
            self._save_to_history()

    def resize(self, width, height):
        if self.current is not None and width > 0 and height > 0:
            self.current = cv2.resize(self.current, (int(width), int(height)))
            self._save_to_history()

    def to_grayscale(self):
        if self.current is not None:
            gray = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            self.current = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            self._save_to_history()

    def to_sepia(self):
        if self.current is not None:
            kernel = np.array([[0.272, 0.534, 0.131],
                             [0.349, 0.686, 0.168],
                             [0.393, 0.769, 0.189]])
            self.current = cv2.transform(self.current, kernel)
            self.current = np.clip(self.current, 0, 255).astype(np.uint8)
            self._save_to_history()

    def to_negative(self):
        if self.current is not None:
            self.current = cv2.bitwise_not(self.current)
            self._save_to_history()

    def blur(self):
        if self.current is not None:
            self.current = cv2.GaussianBlur(self.current, (9, 9), 0)
            self._save_to_history()

    def edge_detection(self):
        if self.current is not None:
            gray = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 100, 200)
            self.current = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            self._save_to_history()

    def upscale(self, scale_factor=2):
        if self.current is not None and scale_factor > 0:
            for _ in range(scale_factor):  # Apply scaling multiple times if scale_factor > 1
                height, width = self.current.shape[:2]
                new_width, new_height = width * 2, height * 2
                self.current = cv2.resize(self.current, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            self._save_to_history()

    def reduce_size(self):
        if self.current is not None:
            percent, ok = QInputDialog.getInt(None, "Reduce Image Size", "Enter compression quality (1-100):", 50, 1, 100)
            if ok and percent > 0:
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), percent]
                _, encimg = cv2.imencode('.jpg', self.current, encode_param)
                self.current = cv2.imdecode(encimg, 1)
                self._save_to_history()

    def enhance_quality(self):
        if self.current is not None:
            # Step 1: Apply mild denoising
            denoised = cv2.fastNlMeansDenoisingColored(self.current, None, 10, 10, 7, 21)

            # Step 2: CLAHE for contrast enhancement
            lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))  # slightly stronger
            cl = clahe.apply(l)
            limg = cv2.merge((cl, a, b))
            contrast_enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

            # Step 3: Sharpening
            kernel = np.array([[0, -1, 0],
                            [-1, 5, -1],
                            [0, -1, 0]])
            sharpened = cv2.filter2D(contrast_enhanced, -1, kernel)

            self.current = sharpened
            self._save_to_history()

    def remove_background_simple(self):
        """Simple background removal (original method)"""
        if self.current is None:
            return False
            
        try:
            gray = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                        cv2.THRESH_BINARY, 11, 2)
            self.current = cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)
            self._save_to_history()
            return True
        except Exception as e:
            print(f"Error in simple background removal: {str(e)}")
            return False

    def apply_pen_tool_crop(self, points):
        """Apply polygon crop using pen tool points with transparent background"""
        if self.current is None or len(points) < 3:
            return False

        try:
            # Create a blank mask
            height, width = self.current.shape[:2]
            mask = np.zeros((height, width), dtype=np.uint8)
            
            # Convert QPoint objects to a numpy array of points
            points_array = []
            for p in points:
                x = max(0, min(p.x(), width - 1))
                y = max(0, min(p.y(), height - 1))
                points_array.append([x, y])
            
            points_array = np.array(points_array, dtype=np.int32)
            
            # Draw filled polygon on the mask
            cv2.fillPoly(mask, [points_array], 255)
            
            # Apply the mask to the original image
            masked_image = cv2.bitwise_and(self.current, self.current, mask=mask)
            
            # Find bounding rectangle of the polygon
            x, y, w, h = cv2.boundingRect(points_array)
            
            # Ensure x, y, w, h are within image bounds
            x = max(0, x)
            y = max(0, y)
            w = min(w, width - x)
            h = min(h, height - y)
            
            # Crop the image to the bounding rectangle
            if w > 0 and h > 0:
                cropped = masked_image[y:y+h, x:x+w]
                cropped_mask = mask[y:y+h, x:x+w]
                
                # Create BGRA image (with alpha channel)
                bgra = cv2.cvtColor(cropped, cv2.COLOR_BGR2BGRA)
                
                # Set alpha channel based on mask
                bgra[:, :, 3] = cropped_mask
                
                # Update the current image
                self.current = bgra
                self._save_to_history()
                return True
            return False
        except Exception as e:
            print(f"Error in pen tool crop: {str(e)}")
            return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        set_window_dark_titlebar_on_show(self)
        
        self.setWindowTitle("IMAGICA - Export Reality")
        try:
            self.setWindowIcon(QIcon("Main_Logo.png"))
        except:
            pass
        
        self.showMaximized()
        self.setMinimumSize(1500, 900)
        
        # Apply the dark theme
        set_dark_theme(QApplication.instance())
        
        # Rest of your initialization code...
        self.processor = ImageProcessor()
        self.imageLabel = QLabel()
        self.imageLabel.setAlignment(Qt.AlignCenter)
        self.imageLabel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.imageLabel.setStyleSheet("background-color: #1e1e1e;")
        
        # Enhanced scroll area
        self.scrollArea = QScrollArea()
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setWidget(self.imageLabel)
        self.scrollArea.setFrameShape(QScrollArea.NoFrame)
        
        # Right side - thumbnail bar
        self.thumbnail_bar = QWidget()
        self.thumbnail_bar.setFixedWidth(200)
        self.thumbnail_bar.setStyleSheet("""
            background-color: #2d2d2d; 
            border-left: 1px solid #3a3a3a;
            margin-right: 10px;
        """)
        
        # Thumbnail scroll area setup
        self.thumbnail_scroll = QScrollArea()
        self.thumbnail_scroll.setWidgetResizable(True)
        self.thumbnail_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.thumbnail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.thumbnail_scroll.setFrameShape(QScrollArea.NoFrame)
        
        self.thumbnail_container = QWidget()
        self.thumbnail_layout = QVBoxLayout(self.thumbnail_container)
        self.thumbnail_layout.setSpacing(10)
        self.thumbnail_layout.setContentsMargins(5, 5, 5, 5)
        self.thumbnail_scroll.setWidget(self.thumbnail_container)
        
        # Add widgets to thumbnail bar
        thumbnail_bar_layout = QVBoxLayout(self.thumbnail_bar)
        thumbnail_bar_layout.addWidget(self.thumbnail_scroll)
        thumbnail_bar_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create main layout
        central_widget = QWidget()
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left side - image canvas
        main_layout.addWidget(self.scrollArea, stretch=1)  # Image area takes most space
        main_layout.addWidget(self.thumbnail_bar)         # Thumbnail bar on right
        
        self.setCentralWidget(central_widget)
        
        # Enable drag and drop
        self.setAcceptDrops(True)
        self.scrollArea.setAcceptDrops(True)
        self.imageLabel.setAcceptDrops(True)
        
        # Tool variables
        self._zoom = 1.0
        self._drawing = False
        self._lastPoint = QPoint()
        self._penColor = QColor(97, 63, 138)  # Purple default color
        self._brushSize = 4
        self._cropMode = False
        self._cropStart = None
        self._cropEnd = None
        self._rubberBand = None
        self.pen_tool_active = False
        self.pen_points = []
        self.is_path_closed = False
        
        self.initUI()

    def initUI(self):
        # Create menu bar with dark style
        menubar = self.menuBar()
        menubar.setStyleSheet("""
            QMenuBar {
                background-color: #2d2d2d;
                padding: 5px;
                margin:12px 0px 0px 0px;
                              
            }
            QMenuBar::item {
                background: transparent;
                padding: 5px 10px;
                color: white;
                border: 1px solid gray;
                border-radius: 4px;
                              
            }
            QMenuBar::item:selected {
                background: #3a3a3a;
            }
            QMenuBar::item:pressed {
                background: #4a4a4a;
            }
        """)
        
        # File menu
        fileMenu = menubar.addMenu("File")
        openAct = self.create_action("Open", "Ctrl+O", "Open an image file", self.openImage, "document-open")
        saveAct = self.create_action("Save", "Ctrl+S", "Save the current image", self.saveImage, "document-save")
        closeImageAct = self.create_action("Close Image", "", "Close current image", self.closeCurrentImage, "window-close")
        fileMenu.addActions([openAct, saveAct, closeImageAct])
        
        # Edit menu
        editMenu = menubar.addMenu("Edit")
        resizeAct = self.create_action("Resize", "", "Resize the image", self.resizeImage, "transform-scale")
        drawAct = self.create_action("Draw", "", "Enable drawing mode", self.enableDrawMode, "draw-brush")
        eraseAct = self.create_action("Erase", "", "Enable erasing mode", self.enableEraseMode, "draw-eraser")
        cropAct = self.create_action("Crop", "Ctrl+C", "Enable crop mode", self.enableCropMode, "transform-crop")
        penToolAct = self.create_action("Pen Tool Crop", "Ctrl+P", "Enable pen tool for custom crop", self.enablePenTool, "draw-path")
        undoAct = self.create_action("Undo", "Ctrl+Z", "Undo last action", self.undo, "edit-undo")
        redoAct = self.create_action("Redo", "Ctrl+Y", "Redo last action", self.redo, "edit-redo")
        editMenu.addActions([resizeAct, drawAct, eraseAct, cropAct, penToolAct, undoAct, redoAct])
        
        # Transform menu
        transformMenu = menubar.addMenu("Transform")
        rotateLAct = self.create_action("Rotate Left", "Ctrl+L", "Rotate image 90° counter-clockwise", 
                                    lambda: self.applyTransform('rotateL'), "object-rotate-left")
        rotateRAct = self.create_action("Rotate Right", "Ctrl+R", "Rotate image 90° clockwise", 
                                    lambda: self.applyTransform('rotateR'), "object-rotate-right")
        flipHAct = self.create_action("Flip Horizontal", "", "Flip image horizontally", 
                                    lambda: self.applyTransform('flipH'), "object-flip-horizontal")
        flipVAct = self.create_action("Flip Vertical", "", "Flip image vertically", 
                                    lambda: self.applyTransform('flipV'), "object-flip-vertical")
        transformMenu.addActions([rotateLAct, rotateRAct, flipHAct, flipVAct])
        
        # Filter menu
        filterMenu = menubar.addMenu("Filters")
        filterMenu.addAction(self.create_action("Grayscale", "", "Convert to grayscale", 
                                            lambda: self.applyFilter('gray'), "color-fill-grayscale"))
        filterMenu.addAction(self.create_action("Sepia", "", "Apply sepia tone", 
                                            lambda: self.applyFilter('sepia'), "color-fill"))
        filterMenu.addAction(self.create_action("Negative", "", "Invert colors", 
                                            lambda: self.applyFilter('negative'), "color-fill-gradient"))
        filterMenu.addAction(self.create_action("Blur", "", "Apply blur effect", 
                                            lambda: self.applyFilter('blur'), "blur"))
        filterMenu.addAction(self.create_action("Edge Detection", "", "Detect edges", 
                                            lambda: self.applyFilter('edge'), "draw-line"))
        
        # AI Tools menu
        aiMenu = menubar.addMenu("AI Tools")
        aiMenu.addAction(self.create_action("Upscale", "", "Increase image resolution", 
                                        lambda: self.applyFilter('upscale'), "zoom-in"))
        aiMenu.addAction(self.create_action("Compress", "", "Reduce image size", 
                                        lambda: self.applyFilter('compress'), "zoom-out"))
        aiMenu.addAction(self.create_action("Enhance Quality", "", "Improve image quality", 
                                        lambda: self.applyFilter('enhance'), "camera-enhance"))
        
        # Layout menu
        layoutMenu = menubar.addMenu("Layout")
        collageAct = self.create_action("Smart A4 Collage", "", "Create a collage layout", 
                                    self.openA4CollageDialog, "view-grid")
        layoutMenu.addAction(collageAct)
        
        # Create enhanced toolbar
        toolbar = QToolBar("Main Toolbar")
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setMovable(False)
        toolbar.setStyleSheet("""
            QToolBar {
                background-color: #2d2d2d;
                border-bottom: 1px solid #3a3a3a;
                spacing: 5px;
                padding: 5px;
                 
            }
            QToolButton:hover {
                background-color: #4a4a4a;
            }
        """)
        self.addToolBar(toolbar)
        toolbar.addAction(openAct)
        toolbar.addAction(saveAct)
        toolbar.addSeparator()
        toolbar.addAction(undoAct)
        toolbar.addAction(redoAct)
        toolbar.addSeparator()
        
        zoomInAct = self.create_action("Zoom In", "Ctrl++", "Zoom in", self.zoomIn, "zoom-in")
        zoomOutAct = self.create_action("Zoom Out", "Ctrl+-", "Zoom out", self.zoomOut, "zoom-out")
        resetZoomAct = self.create_action("Reset Zoom", "Ctrl+0", "Reset zoom to 100%", self.resetZoom, "zoom-original")
        fitToWindowAct = self.create_action("Fit to Window", "Ctrl+F", "Fit image to window", self.fitToWindow, "zoom-fit-best")
        toolbar.addActions([zoomInAct, zoomOutAct, resetZoomAct, fitToWindowAct])

        toolbar.addSeparator()
        
        # Brush size slider
        self.brushSizeSlider = QSlider(Qt.Horizontal)
        self.brushSizeSlider.setRange(1, 50)
        self.brushSizeSlider.setValue(self._brushSize)
        self.brushSizeSlider.valueChanged.connect(self.updateBrushSize)
        self.brushSizeSlider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #3a3a3a;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #61408a;
                border: 1px solid #4a4a4a;
                width: 16px;
                margin: -5px 0;
                border-radius: 8px;
                margin-left: 10px;
            }
            QSlider::sub-page:horizontal {
                background: #61408a;
                border-radius: 3px;
            }
        """)
        
        self.colorButton = QToolButton()
        self.colorButton.setToolTip("Select drawing color")
        self.colorButton.setPopupMode(QToolButton.InstantPopup)
        self.colorButton.setStyleSheet("""
            QToolButton {
                background-color: #61408a;
                border: 1px solid #4a4a4a;
                border-radius: 4px;
                min-width: 30px;
                min-height: 30px;
            }
            QToolButton:hover {
                background-color: #71409a;
            }
        """)
        self.colorButton.clicked.connect(self.chooseColor)
        toolbar.addWidget(QLabel("Brush - Size :   "))
        toolbar.addWidget(self.brushSizeSlider)
        toolbar.addWidget(self.colorButton)

        # Pen Tool Controls (initially hidden)
        self.pen_tool_controls = QWidget()
        pen_layout = QHBoxLayout(self.pen_tool_controls)
        pen_layout.setContentsMargins(5, 0, 5, 0)
        pen_layout.setSpacing(5)
        
        self.done_button = self.create_tool_button("Complete", self.completePenSelection, "dialog-ok")
        self.undo_point_button = self.create_tool_button("Undo Point", self.undoPenLastPoint, "edit-undo")
        self.reset_pen_button = self.create_tool_button("Reset", self.resetPenSelection, "edit-clear")
        
        pen_layout.addWidget(self.done_button)
        pen_layout.addWidget(self.undo_point_button)
        pen_layout.addWidget(self.reset_pen_button)
        
        self.statusBar().addPermanentWidget(self.pen_tool_controls)
        self.pen_tool_controls.hide()
        
        # Status bar styling
        self.statusBar().setStyleSheet("""
            QStatusBar {
                background-color: #2d2d2d;
                color: white;
                border-top: 1px solid #3a3a3a;
            }
        """)
    
    def create_action(self, text, shortcut, tooltip, callback, icon_name=None):
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        if tooltip:
            action.setToolTip(tooltip)
            action.setStatusTip(tooltip)
        if callback:
            action.triggered.connect(callback)
        if icon_name:
            try:
                action.setIcon(QIcon.fromTheme(icon_name))
            except:
                pass
        return action
    
    def create_tool_button(self, text, callback, icon_name=None):
        btn = QPushButton(text)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #3a3a3a;
                border: 1px solid #4a4a4a;
                border-radius: 4px;
                padding: 3px 8px;
                min-width: 60px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #61408a;
            }
        """)
        if icon_name:
            try:
                btn.setIcon(QIcon.fromTheme(icon_name))
            except:
                pass
        if callback:
            btn.clicked.connect(callback)
        return btn
    
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """Handle multiple dropped images."""
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                try:
                    self.processor.load(file_path)
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to load {file_path}: {str(e)}")
        
        if self.processor.images:
            self.showImage()
            self.update_thumbnails()
            self.fitToWindow()
        event.acceptProposedAction()

    def update_thumbnails(self):
        """Update the thumbnail bar with all loaded images."""
        # Clear existing thumbnails
        for i in reversed(range(self.thumbnail_layout.count())):
            widget = self.thumbnail_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        # Add new thumbnails
        for i, img in enumerate(self.processor.images):
            # Create thumbnail container
            container = QWidget()
            container.setFixedSize(180, 140)
            
            # Highlight current image
            if i == self.processor.current_index:
                container.setStyleSheet("""
                    QWidget {
                        background-color: #61408a;
                        border-radius: 5px;
                        padding: 2px;
                    }
                """)
            else:
                container.setStyleSheet("""
                    QWidget {
                        background-color: #3a3a3a;
                        border-radius: 5px;
                        padding: 2px;
                    }
                    QWidget:hover {
                        background-color: #4a4a4a;
                    }
                """)
            
            # Create layout for thumbnail
            layout = QVBoxLayout(container)
            layout.setContentsMargins(5, 5, 5, 5)
            
            # Convert OpenCV image to QPixmap
            if len(img.shape) == 2:  # Grayscale
                qimg = QImage(img.data, img.shape[1], img.shape[0], img.shape[1], QImage.Format_Grayscale8)
            elif img.shape[2] == 4:  # BGRA
                rgb = cv2.cvtColor(img, cv2.COLOR_BGRA2RGB)
                qimg = QImage(rgb.data, img.shape[1], img.shape[0], 3 * img.shape[1], QImage.Format_RGB888)
            else:  # BGR
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                qimg = QImage(rgb.data, img.shape[1], img.shape[0], 3 * img.shape[1], QImage.Format_RGB888)
            
            pixmap = QPixmap.fromImage(qimg).scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            # Create thumbnail label
            thumbnail = QLabel()
            thumbnail.setPixmap(pixmap)
            thumbnail.setAlignment(Qt.AlignCenter)
            
            # Add to layout
            layout.addWidget(thumbnail)
            
            # Add image index label
            index_label = QLabel(f"Image {i+1}")
            index_label.setAlignment(Qt.AlignCenter)
            index_label.setStyleSheet("color: white; font-size: 10px;")
            layout.addWidget(index_label)
            
            # Make clickable
            container.mousePressEvent = lambda event, idx=i: self.switch_image(idx)
            
            self.thumbnail_layout.addWidget(container)
        
        # Add spacer at the bottom
        self.thumbnail_layout.addStretch()

    def openA4CollageDialog(self):
        if not hasattr(self.processor, 'images') or not self.processor.images:
            QMessageBox.warning(self, "Warning", "No images loaded.")
            return
        dlg = SmartA4CollageDialog(self.processor.images)
        dlg.exec_()

    def closeCurrentImage(self):
        """Remove the currently displayed image."""
        if len(self.processor.images) <= 1:
            QMessageBox.warning(self, "Warning", "Cannot close the last image.")
            return
        
        if self.processor.remove_image(self.processor.current_index):
            self.showImage()
            self.update_thumbnails()

    def switch_image(self, index):
        """Switch to a different image."""
        if self.processor.set_current_index(index):
            self.showImage()
            self.update_thumbnails()

    def zoomIn(self):
        """Zoom in by 25%"""
        if self.processor.current is not None:
            self._zoom *= 1.25
            self._updateZoom()

    def zoomOut(self):
        """Zoom out by 25%"""
        if self.processor.current is not None and self._zoom > 0.1:
            self._zoom /= 1.25
            self._updateZoom()

    def resetZoom(self):
        """Reset zoom to 100%"""
        self._zoom = 1.0
        self._updateZoom()

    def _updateZoom(self):
        """Update the displayed image with current zoom level"""
        if self.processor.current is not None:
            h, w = self.processor.current.shape[:2]
            new_w = int(w * self._zoom)
            new_h = int(h * self._zoom)
            
            resized = cv2.resize(self.processor.current, (new_w, new_h))
            
            if len(resized.shape) == 2:  # Grayscale
                bytesPerLine = new_w
                qImg = QImage(resized.data, new_w, new_h, bytesPerLine, QImage.Format_Grayscale8)
            elif resized.shape[2] == 4:  # BGRA
                rgb = cv2.cvtColor(resized, cv2.COLOR_BGRA2RGBA)
                bytesPerLine = 4 * new_w
                qImg = QImage(rgb.data, new_w, new_h, bytesPerLine, QImage.Format_RGBA8888)
            else:  # Color
                rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
                bytesPerLine = 3 * new_w
                qImg = QImage(rgb.data, new_w, new_h, bytesPerLine, QImage.Format_RGB888)
            
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
            self.imageLabel.setAlignment(Qt.AlignCenter)
            self.imageLabel.adjustSize()
            
            if self.pen_tool_active and self.pen_points:
                self.updateImageWithPenPoints()

    def fitToWindow(self):
        """Fit the image to the current window size"""
        if self.processor.current is not None and self.imageLabel.pixmap():
            scroll_width = self.scrollArea.viewport().width()
            scroll_height = self.scrollArea.viewport().height()
            
            pixmap = self.imageLabel.pixmap()
            img_width = pixmap.width()
            img_height = pixmap.height()
            
            scale = min(scroll_width / img_width, scroll_height / img_height)
            
            self._zoom = scale
            self._updateZoom()

    def undo(self):
        if self.processor.undo():
            self.showImage()
            if self.pen_tool_active:
                self.pen_points = []
                self.is_path_closed = False

    def redo(self):
        if self.processor.redo():
            self.showImage()

    def openImage(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", 
                                            "Image Files (*.png *.jpg *.bmp *.jpeg *.gif)")
            if path:
                self.processor.load(path)
                self.showImage()
                self.resetAllTools()
                self.fitToWindow()  # Ensure image fits window on open
                self.resetZoom()   # Reset zoom to 100% after fitting
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load file: {str(e)}")

    def saveImage(self):
        try:
            path, _ = QFileDialog.getSaveFileName(self, "Save Image", "", "PNG Files (*.png);JPEG Files (*.jpg)")
            if path:
                self.processor.save(path)
                QMessageBox.information(self, "Success", "Image saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save image: {str(e)}")

    def showImage(self):
        if self.processor.current is not None:
            h, w = self.processor.current.shape[:2]
            
            if len(self.processor.current.shape) == 2:  # Grayscale
                bytesPerLine = w
                qImg = QImage(self.processor.current.data, w, h, bytesPerLine, QImage.Format_Grayscale8)
            elif self.processor.current.shape[2] == 4:  # BGRA (with alpha channel)
                rgb = cv2.cvtColor(self.processor.current, cv2.COLOR_BGRA2RGBA)
                bytesPerLine = 4 * w
                qImg = QImage(rgb.data, w, h, bytesPerLine, QImage.Format_RGBA8888)
            else:  # BGR (color without alpha)
                rgb = cv2.cvtColor(self.processor.current, cv2.COLOR_BGR2RGB)
                bytesPerLine = 3 * w
                qImg = QImage(rgb.data, w, h, bytesPerLine, QImage.Format_RGB888)
            
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
            self.imageLabel.setAlignment(Qt.AlignCenter)
            self.imageLabel.adjustSize()
            self.update_thumbnails()

    def applyTransform(self, op):
        current_zoom = self._zoom  # Save current zoom level
        
        if op == 'rotateL':
            self.processor.rotate(clockwise=False)
        elif op == 'rotateR':
            self.processor.rotate(clockwise=True)
        elif op == 'flipH':
            self.processor.flip(horizontal=True)
        elif op == 'flipV':
            self.processor.flip(horizontal=False)
        
        self.showImage()
        self._zoom = current_zoom  # Restore zoom level
        self._updateZoom()  # Apply the zoom
        
        if self.pen_tool_active:
            self.pen_points = []
            self.is_path_closed = False
            self.updateImageWithPenPoints()

    def applyFilter(self, ftype):
        if ftype == 'gray':
            self.processor.to_grayscale()
        elif ftype == 'sepia':
            self.processor.to_sepia()
        elif ftype == 'negative':
            self.processor.to_negative()
        elif ftype == 'blur':
            self.processor.blur()
        elif ftype == 'edge':
            self.processor.edge_detection()
        elif ftype == 'upscale':
            self.processor.upscale()
        elif ftype == 'compress':
            self.processor.reduce_size()
        elif ftype == 'enhance':
            self.processor.enhance_quality()
        self.showImage()

    def resizeImage(self):
        if self.processor.current is not None:
            w, ok1 = QInputDialog.getInt(self, "Width", "Enter new width:", min=1)
            h, ok2 = QInputDialog.getInt(self, "Height", "Enter new height:", min=1)
            if ok1 and ok2:
                self.processor.resize(w, h)
                self.showImage()

    def enableDrawMode(self):
        self.resetAllTools()
        self._drawing = True
        self._penColor = Qt.red
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Draw Mode: Click and drag to draw")

    def enableEraseMode(self):
        self.resetAllTools()
        self._drawing = True
        self._penColor = Qt.white
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Erase Mode: Click and drag to erase")
    
    def updateBrushSize(self, size):
        self._brushSize = size
        if self._drawing:
            self.imageLabel.setCursor(self.createBrushCursor(self._penColor, size))

    def createBrushCursor(self, color, size):
        pixmap = QPixmap(size * 2, size * 2)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setPen(QPen(color, 1))
        painter.setBrush(QBrush(color))
        painter.drawEllipse(0, 0, size, size)
        painter.end()
        return QCursor(pixmap)

    def chooseColor(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self._penColor = color
            if self._drawing:
                self.imageLabel.setCursor(self.createBrushCursor(color, self._brushSize))

    def resetAllTools(self):
        self._drawing = False
        self._cropMode = False
        self.pen_tool_active = False
        self.pen_points = []
        self.is_path_closed = False
        self.pen_tool_controls.hide()
        self.imageLabel.setCursor(Qt.ArrowCursor)
        self.statusBar().clearMessage()
        
        if hasattr(self, '_rubberBand') and self._rubberBand:
            self._rubberBand.hide()
            self._rubberBand = None

    def enableCropMode(self):
        self.resetAllTools()
        self._cropMode = True
        self._cropStart = None
        self._cropEnd = None
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Crop Mode: Click and drag to select area")
        if hasattr(self, '_rubberBand') and self._rubberBand:
            self._rubberBand.hide()
        self._rubberBand = QRubberBand(QRubberBand.Rectangle, self.scrollArea)

    def enablePenTool(self):
        if self.processor.current is None:
            QMessageBox.warning(self, "Warning", "Please load an image first")
            return
            
        self.resetAllTools()
        self.pen_tool_active = True
        self.pen_points = []
        self.is_path_closed = False
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.pen_tool_controls.show()
        self.statusBar().showMessage("Pen Tool: Click to add points, click near first point to close")

    def penToolMousePressEvent(self, event):
        if not self.pen_tool_active or self.processor.current is None:
            return
            
        adjusted_pos = self.getImageCoordinates(event.pos())
        if adjusted_pos is None:
            return
        
        if len(self.pen_points) > 2:
            first_point = self.pen_points[0]
            distance = ((adjusted_pos.x() - first_point.x())**2 + 
                       (adjusted_pos.y() - first_point.y())**2)**0.5
            
            if distance < 10:
                self.completePenSelection()
                return
        
        self.pen_points.append(adjusted_pos)
        self.undo_point_button.setEnabled(True)
        self.updateImageWithPenPoints()

    def updateImageWithPenPoints(self):
        if self.processor.current is None or not self.pen_points:
            return
            
        current_pixmap = self.imageLabel.pixmap()
        if current_pixmap is None:
            return
            
        pixmap_copy = QPixmap(current_pixmap)
        painter = QPainter(pixmap_copy)
        
        line_pen = QPen(QColor(255, 0, 0))
        line_pen.setWidth(2)
        painter.setPen(line_pen)
        
        scale_x = pixmap_copy.width() / self.processor.current.shape[1]
        scale_y = pixmap_copy.height() / self.processor.current.shape[0]
        
        scaled_points = [QPoint(int(p.x() * scale_x), int(p.y() * scale_y)) for p in self.pen_points]
        
        for i in range(len(scaled_points) - 1):
            painter.drawLine(scaled_points[i], scaled_points[i + 1])
            
        if self.is_path_closed and len(scaled_points) > 2:
            painter.drawLine(scaled_points[-1], scaled_points[0])
            
        point_pen = QPen(QColor(0, 0, 255))
        point_pen.setWidth(6)
        painter.setPen(point_pen)
        
        for point in scaled_points:
            painter.drawEllipse(point, 5, 5)
            
        painter.end()
        self.imageLabel.setPixmap(pixmap_copy)

    def undoPenLastPoint(self):
        if len(self.pen_points) > 0:
            self.pen_points.pop()
            if len(self.pen_points) == 0:
                self.undo_point_button.setEnabled(False)
            self.showImage()
            self.updateImageWithPenPoints()

    def resetPenSelection(self):
        self.pen_points = []
        self.is_path_closed = False
        self.undo_point_button.setEnabled(False)
        self.showImage()

    def completePenSelection(self):
        if len(self.pen_points) < 3:
            QMessageBox.warning(self, "Warning", "Please add at least 3 points to create a valid selection.")
            return
            
        self.is_path_closed = True
        self.updateImageWithPenPoints()
        
        success = self.processor.apply_pen_tool_crop(self.pen_points)
        if success:
            self.showImage()
            self.pen_points = []
            self.is_path_closed = False
            self.pen_tool_active = False
            self.pen_tool_controls.hide()
            self.imageLabel.setCursor(Qt.ArrowCursor)
            self.statusBar().clearMessage()
        else:
            QMessageBox.warning(self, "Warning", "Failed to crop the image. Please try again.")

    def mousePressEvent(self, event):
        if self.pen_tool_active:
            self.penToolMousePressEvent(event)
        elif self._cropMode and event.button() == Qt.LeftButton:
            viewport_pos = event.pos()
            scroll_pos = self.scrollArea.viewport().mapFrom(self, viewport_pos)
            
            scroll_x = self.scrollArea.horizontalScrollBar().value()
            scroll_y = self.scrollArea.verticalScrollBar().value()
            adjusted_pos = QPoint(scroll_pos.x() + scroll_x, scroll_pos.y() + scroll_y)
            
            self._cropStart = adjusted_pos
            self._cropEnd = adjusted_pos
            
            self._rubberBand.setGeometry(QRect(adjusted_pos, QSize()))
            self._rubberBand.show()
            
        elif event.button() == Qt.LeftButton and self._drawing:
            adjusted_pos = self.getImageCoordinates(event.pos())
            if adjusted_pos is not None:
                self._lastPoint = adjusted_pos
        
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.pen_tool_active:
            pass
        elif self._cropMode and self._cropStart and hasattr(self, '_rubberBand') and self._rubberBand:
            viewport_pos = event.pos()
            scroll_pos = self.scrollArea.viewport().mapFrom(self, viewport_pos)
            
            scroll_x = self.scrollArea.horizontalScrollBar().value()
            scroll_y = self.scrollArea.verticalScrollBar().value()
            adjusted_pos = QPoint(scroll_pos.x() + scroll_x, scroll_pos.y() + scroll_y)
            
            self._cropEnd = adjusted_pos
            
            self._rubberBand.setGeometry(QRect(self._cropStart, adjusted_pos).normalized())
            
        elif (event.buttons() & Qt.LeftButton) and self._drawing:
            adjusted_pos = self.getImageCoordinates(event.pos())
            if adjusted_pos is None:
                return
                
            pixmap = self.imageLabel.pixmap()
            if pixmap:
                temp_pixmap = QPixmap(pixmap)
                painter = QPainter(temp_pixmap)
                pen = QPen(self._penColor, self._brushSize, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                painter.setPen(pen)

                scale_x = pixmap.width() / self.processor.current.shape[1]
                scale_y = pixmap.height() / self.processor.current.shape[0]
                
                start_point = QPoint(int(self._lastPoint.x() * scale_x), int(self._lastPoint.y() * scale_y))
                end_point = QPoint(int(adjusted_pos.x() * scale_x), int(adjusted_pos.y() * scale_y))
                
                painter.drawLine(start_point, end_point)
                painter.end()
                self.imageLabel.setPixmap(temp_pixmap)
                self._lastPoint = adjusted_pos
        
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.pen_tool_active:
            pass
        elif self._cropMode and event.button() == Qt.LeftButton and self._cropStart:
            viewport_pos = event.pos()
            scroll_pos = self.scrollArea.viewport().mapFrom(self, viewport_pos)
            
            scroll_x = self.scrollArea.horizontalScrollBar().value()
            scroll_y = self.scrollArea.verticalScrollBar().value()
            adjusted_pos = QPoint(scroll_pos.x() + scroll_x, scroll_pos.y() + scroll_y)
            
            self._cropEnd = adjusted_pos
            
            if hasattr(self, '_rubberBand') and self._rubberBand:
                self._rubberBand.hide()
                
            self.performCrop()
            self._cropMode = False
            self.imageLabel.setCursor(Qt.ArrowCursor)
            self.statusBar().clearMessage()
            
        elif event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            if self.processor.current is not None:
                try:
                    temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                    self.imageLabel.pixmap().save(temp_file.name)
                    self.processor.current = cv2.imread(temp_file.name)
                    temp_file.close()
                    os.unlink(temp_file.name)
                    self.processor._save_to_history()
                except Exception as e:
                    QMessageBox.warning(self, "Error", f"Failed to save drawing: {str(e)}")
        
        super().mouseReleaseEvent(event)

    def getImageCoordinates(self, pos):
        """Get the image coordinates from screen coordinates"""
        if not self.imageLabel.pixmap():
            return None
            
        viewport = self.scrollArea.viewport()
        viewport_pos = viewport.mapFrom(self, pos)
        
        scroll_x = self.scrollArea.horizontalScrollBar().value()
        scroll_y = self.scrollArea.verticalScrollBar().value()
        
        label_pos = self.imageLabel.mapFrom(viewport, viewport_pos)
        
        pixmap = self.imageLabel.pixmap()
        if not pixmap:
            return None
            
        pix_width = pixmap.width()
        pix_height = pixmap.height()
        
        label_width = self.imageLabel.width()
        label_height = self.imageLabel.height()
        x_offset = max(0, (label_width - pix_width) // 2)
        y_offset = max(0, (label_height - pix_height) // 2)
        
        adjusted_x = label_pos.x() - x_offset + scroll_x
        adjusted_y = label_pos.y() - y_offset + scroll_y
        
        adjusted_x = max(0, min(adjusted_x, pix_width - 1))
        adjusted_y = max(0, min(adjusted_y, pix_height - 1))
        
        if pix_width > 0 and pix_height > 0 and self.processor.current is not None:
            img_x = int(adjusted_x * (self.processor.current.shape[1] / pix_width))
            img_y = int(adjusted_y * (self.processor.current.shape[0] / pix_height))
            return QPoint(img_x, img_y)
        
        return None

    def performCrop(self):
        if not (self._cropStart and self._cropEnd):
            return
            
        pixmap = self.imageLabel.pixmap()
        if not pixmap:
            return
        
        scroll_x = self.scrollArea.horizontalScrollBar().value()
        scroll_y = self.scrollArea.verticalScrollBar().value()
        
        label_width = self.imageLabel.width()
        label_height = self.imageLabel.height()
        pix_width = pixmap.width()
        pix_height = pixmap.height()
        x_offset = max(0, (label_width - pix_width) // 2)
        y_offset = max(0, (label_height - pix_height) // 2)
        
        adjusted_x1 = max(0, self._cropStart.x() - x_offset - scroll_x)
        adjusted_y1 = max(0, self._cropStart.y() - y_offset - scroll_y)
        adjusted_x2 = max(0, self._cropEnd.x() - x_offset - scroll_x)
        adjusted_y2 = max(0, self._cropEnd.y() - y_offset - scroll_y)
        
        x1 = min(adjusted_x1, adjusted_x2)
        y1 = min(adjusted_y1, adjusted_y2)
        x2 = max(adjusted_x1, adjusted_x2)
        y2 = max(adjusted_y1, adjusted_y2)
        
        x1 = max(0, min(x1, pix_width - 1))
        y1 = max(0, min(y1, pix_height - 1))
        x2 = max(0, min(x2, pix_width - 1))
        y2 = max(0, min(y2, pix_height - 1))
        
        if x2 <= x1 or y2 <= y1:
            QMessageBox.warning(self, "Warning", "Invalid crop selection")
            return

        cropped_qimg = pixmap.copy(QRect(QPoint(x1, y1), QPoint(x2, y2)))
        self.imageLabel.setPixmap(cropped_qimg)
        self.imageLabel.adjustSize()
        
        try:
            temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            cropped_qimg.save(temp_file.name)
            self.processor.current = cv2.imread(temp_file.name)
            temp_file.close()
            os.unlink(temp_file.name)
            self.processor._save_to_history()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save cropped image: {str(e)}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())