import sys
import os
import cv2
import numpy as np
import time
from PyQt5.QtWidgets import (QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
                             QFileDialog, QApplication, QScrollArea, QMessageBox,
                             QComboBox, QSpinBox, QFormLayout, QDialogButtonBox, QStatusBar)
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QCursor
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QPoint, QRect, QThread, pyqtSlot
from fpdf import FPDF

class ImageProcessingThread(QThread):
    processing_complete = pyqtSignal(list)  # Changed to emit list of pages
    
    def __init__(self, image_data, canvas_size, selected_index=None):
        super().__init__()
        self.image_data = image_data
        self.canvas_size = canvas_size
        self.selected_index = selected_index
    
    def run(self):
        pages = []
        current_page_images = []
        
        # Group images by page based on their page_number attribute
        for data in self.image_data:
            if 'page_number' not in data:
                data['page_number'] = 0
            while len(pages) <= data['page_number']:
                pages.append([])
            pages[data['page_number']].append(data)
        
        processed_pages = []
        
        for page_num, page_images in enumerate(pages):
            canvas = np.ones((self.canvas_size[1], self.canvas_size[0], 3), dtype=np.uint8) * 255
            
            # Draw non-selected images first
            for i, data in enumerate(page_images):
                if self.selected_index is not None and data['index'] == self.selected_index:
                    continue
                    
                x, y, w, h = data["x"], data["y"], data["w"], data["h"]
                if 'resized' not in data or data['w'] != data['resized'].shape[1] or data['h'] != data['resized'].shape[0]:
                    data['resized'] = cv2.resize(data["image"], (w, h), interpolation=cv2.INTER_AREA)
                
                # Boundary checking
                x_end = min(x + w, self.canvas_size[0])
                y_end = min(y + h, self.canvas_size[1])
                w_adj = x_end - x
                h_adj = y_end - y
                
                if x >= 0 and y >= 0 and w_adj > 0 and h_adj > 0:
                    canvas[y:y_end, x:x_end] = data['resized'][:h_adj, :w_adj]
            
            # Draw selected image last (on top)
            if self.selected_index is not None:
                for data in page_images:
                    if data['index'] == self.selected_index:
                        x, y, w, h = data["x"], data["y"], data["w"], data["h"]
                        if 'resized' not in data or data['w'] != data['resized'].shape[1] or data['h'] != data['resized'].shape[0]:
                            data['resized'] = cv2.resize(data["image"], (w, h), interpolation=cv2.INTER_AREA)
                        
                        x_end = min(x + w, self.canvas_size[0])
                        y_end = min(y + h, self.canvas_size[1])
                        w_adj = x_end - x
                        h_adj = y_end - y
                        
                        if x >= 0 and y >= 0 and w_adj > 0 and h_adj > 0:
                            canvas[y:y_end, x:x_end] = data['resized'][:h_adj, :w_adj]
                        break
            
            processed_pages.append(canvas)
        
        self.processing_complete.emit(processed_pages)

class InteractiveLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        
        # Manipulation variables
        self.dragging = False
        self.resizing = False
        self.selected_image = None
        self.drag_start_pos = None
        self.image_start_pos = None
        self.image_start_size = None
        self.resize_handle = None
        self.cursor_margin = 10
        self.handle_size = 10
        self.last_update = 0
        self.update_throttle = 0.05  # 20fps
        
        # Parent reference and scaling factors
        self.parent_dialog = None
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.aspect_ratio_locked = True
    
    def set_parent_dialog(self, dialog):
        self.parent_dialog = dialog
    
    def update_scale_factors(self):
        if (self.parent_dialog and 
            self.parent_dialog.layout_pages and 
            len(self.parent_dialog.layout_pages) > self.parent_dialog.current_page and 
            self.pixmap() is not None):
            
            pixmap = self.pixmap()
            current_page = self.parent_dialog.layout_pages[self.parent_dialog.current_page]
            self.scale_x = current_page.shape[1] / pixmap.width()
            self.scale_y = current_page.shape[0] / pixmap.height()
    
    def get_handle_cursor(self, handle):
        if handle in ["top-left", "bottom-right"]:
            return Qt.SizeFDiagCursor
        elif handle in ["top-right", "bottom-left"]:
            return Qt.SizeBDiagCursor
        elif handle in ["left", "right"]:
            return Qt.SizeHorCursor
        elif handle in ["top", "bottom"]:
            return Qt.SizeVerCursor
        return Qt.ArrowCursor
        
    def get_resize_handle(self, pos, rect):
        margin = self.cursor_margin
        x, y = pos.x(), pos.y()
        
        if abs(x - rect.left()) <= margin:
            if abs(y - rect.top()) <= margin:
                return "top-left"
            elif abs(y - rect.bottom()) <= margin:
                return "bottom-left"
            else:
                return "left"
        elif abs(x - rect.right()) <= margin:
            if abs(y - rect.top()) <= margin:
                return "top-right"
            elif abs(y - rect.bottom()) <= margin:
                return "bottom-right"
            else:
                return "right"
        elif abs(y - rect.top()) <= margin:
            return "top"
        elif abs(y - rect.bottom()) <= margin:
            return "bottom"
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.parent_dialog:
            current_time = time.time()
            if current_time - self.last_update < self.update_throttle:
                return
            self.last_update = current_time
            
            self.update_scale_factors()
            pos = event.pos()
            
            if self.selected_image is not None:
                img_data = self.parent_dialog.image_data[self.selected_image]
                img_rect = self.transform_rect_to_display(
                    QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
                )
                
                handle = self.get_resize_handle(pos, img_rect)
                if handle:
                    self.resizing = True
                    self.resize_handle = handle
                    self.drag_start_pos = pos
                    self.image_start_pos = QPoint(img_data["x"], img_data["y"])
                    self.image_start_size = QSize(img_data["w"], img_data["h"])
                    return
                
                if img_rect.contains(pos):
                    self.dragging = True
                    self.drag_start_pos = pos
                    self.image_start_pos = QPoint(img_data["x"], img_data["y"])
                    return
            
            for idx, img_data in enumerate(self.parent_dialog.image_data):
                img_rect = self.transform_rect_to_display(
                    QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
                )
                
                if img_rect.contains(pos):
                    self.selected_image = idx
                    self.dragging = True
                    self.drag_start_pos = pos
                    self.image_start_pos = QPoint(img_data["x"], img_data["y"])
                    self.parent_dialog.start_processing_thread()
                    return
            
            if self.selected_image is not None:
                self.selected_image = None
                self.parent_dialog.start_processing_thread()

    def mouseMoveEvent(self, event):
        if not self.parent_dialog or not self.pixmap():
            return

        current_time = time.time()
        if current_time - self.last_update < self.update_throttle:
            return
        self.last_update = current_time
        
        self.update_scale_factors()
        pos = event.pos()
        
        # Update cursor if hovering over a handle
        if self.selected_image is not None and not self.dragging and not self.resizing:
            img_data = self.parent_dialog.image_data[self.selected_image]
            img_rect = self.transform_rect_to_display(
                QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
            )
            handle = self.get_resize_handle(pos, img_rect)
            if handle:
                self.setCursor(self.get_handle_cursor(handle))
            else:
                self.setCursor(Qt.ArrowCursor)
        
        if self.dragging and self.selected_image is not None:
            delta_x = pos.x() - self.drag_start_pos.x()
            delta_y = pos.y() - self.drag_start_pos.y()
            
            delta_x_orig = int(delta_x * self.scale_x)
            delta_y_orig = int(delta_y * self.scale_y)
            
            img_data = self.parent_dialog.image_data[self.selected_image]
            img_data["x"] = self.image_start_pos.x() + delta_x_orig
            img_data["y"] = self.image_start_pos.y() + delta_y_orig
            
            # Get current page dimensions
            if (self.parent_dialog.layout_pages and 
                len(self.parent_dialog.layout_pages) > self.parent_dialog.current_page):
                current_page = self.parent_dialog.layout_pages[self.parent_dialog.current_page]
                canvas_w = current_page.shape[1]
                canvas_h = current_page.shape[0]
                
                img_data["x"] = max(0, min(img_data["x"], canvas_w - img_data["w"]))
                img_data["y"] = max(0, min(img_data["y"], canvas_h - img_data["h"]))
                
                self.parent_dialog.start_processing_thread()
        
        elif self.resizing and self.selected_image is not None:
            delta_x = pos.x() - self.drag_start_pos.x()
            delta_y = pos.y() - self.drag_start_pos.y()
            
            delta_x_orig = int(delta_x * self.scale_x)
            delta_y_orig = int(delta_y * self.scale_y)
            
            img_data = self.parent_dialog.image_data[self.selected_image]
            new_w = self.image_start_size.width()
            new_h = self.image_start_size.height()
            
            if self.resize_handle in ["left", "top-left", "bottom-left"]:
                new_w = max(10, self.image_start_size.width() - delta_x_orig)
                img_data["x"] = self.image_start_pos.x() + (self.image_start_size.width() - new_w)
            elif self.resize_handle in ["right", "top-right", "bottom-right"]:
                new_w = max(10, self.image_start_size.width() + delta_x_orig)
            
            if self.resize_handle in ["top", "top-left", "top-right"]:
                new_h = max(10, self.image_start_size.height() - delta_y_orig)
                img_data["y"] = self.image_start_pos.y() + (self.image_start_size.height() - new_h)
            elif self.resize_handle in ["bottom", "bottom-left", "bottom-right"]:
                new_h = max(10, self.image_start_size.height() + delta_y_orig)
            
            if self.aspect_ratio_locked:
                # Maintain aspect ratio
                orig_aspect = self.image_start_size.width() / self.image_start_size.height()
                if new_w / new_h > orig_aspect:
                    new_h = int(new_w / orig_aspect)
                    if self.resize_handle in ["top", "top-left", "top-right"]:
                        img_data["y"] = self.image_start_pos.y() + (self.image_start_size.height() - new_h)
                else:
                    new_w = int(new_h * orig_aspect)
                    if self.resize_handle in ["left", "top-left", "bottom-left"]:
                        img_data["x"] = self.image_start_pos.x() + (self.image_start_size.width() - new_w)
            
            img_data["w"] = new_w
            img_data["h"] = new_h
            
            # Boundary checking
            if (self.parent_dialog.layout_pages and 
                len(self.parent_dialog.layout_pages) > self.parent_dialog.current_page):
                current_page = self.parent_dialog.layout_pages[self.parent_dialog.current_page]
                canvas_w = current_page.shape[1]
                canvas_h = current_page.shape[0]
                
                if img_data["x"] + img_data["w"] > canvas_w:
                    img_data["w"] = canvas_w - img_data["x"]
                if img_data["y"] + img_data["h"] > canvas_h:
                    img_data["h"] = canvas_h - img_data["y"]
                
                self.parent_dialog.start_processing_thread()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self.resizing = False
            self.drag_start_pos = None
            self.image_start_pos = None
            self.resize_handle = None
            self.setCursor(Qt.ArrowCursor)

    def transform_rect_to_display(self, rect):
        if not self.pixmap() or not self.parent_dialog or not self.parent_dialog.layout_pages:
            return rect
            
        pixmap = self.pixmap()
        pixmap_width = pixmap.width()
        pixmap_height = pixmap.height()
        
        viewport_width = self.width()
        viewport_height = self.height()
        
        x_offset = (viewport_width - pixmap_width) // 2 if viewport_width > pixmap_width else 0
        y_offset = (viewport_height - pixmap_height) // 2 if viewport_height > pixmap_height else 0
        
        current_page = self.parent_dialog.layout_pages[self.parent_dialog.current_page]
        x_ratio = pixmap_width / current_page.shape[1]
        y_ratio = pixmap_height / current_page.shape[0]
        
        return QRect(
            int(rect.x() * x_ratio) + x_offset,
            int(rect.y() * y_ratio) + y_offset,
            int(rect.width() * x_ratio),
            int(rect.height() * y_ratio)
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        
        if self.selected_image is not None and self.pixmap() and self.parent_dialog:
            painter = QPainter(self)
            
            img_data = self.parent_dialog.image_data[self.selected_image]
            img_rect = self.transform_rect_to_display(
                QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
            )
            
            pen = QPen(Qt.blue, 2, Qt.DashLine)
            painter.setPen(pen)
            painter.drawRect(img_rect)
            
            pen.setStyle(Qt.SolidLine)
            painter.setPen(pen)
            painter.setBrush(Qt.white)
            
            handle_size = self.handle_size
            
            # Draw corner handles
            painter.drawRect(img_rect.left() - handle_size//2, img_rect.top() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.right() - handle_size//2, img_rect.top() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.left() - handle_size//2, img_rect.bottom() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.right() - handle_size//2, img_rect.bottom() - handle_size//2, handle_size, handle_size)
            
            # Draw edge handles
            painter.drawRect(img_rect.left() + img_rect.width()//2 - handle_size//2, img_rect.top() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.left() + img_rect.width()//2 - handle_size//2, img_rect.bottom() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.left() - handle_size//2, img_rect.top() + img_rect.height()//2 - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.right() - handle_size//2, img_rect.top() + img_rect.height()//2 - handle_size//2, handle_size, handle_size)
            
            painter.end()

class SmartA4CollageDialog(QDialog):
    def __init__(self, image_list):
        super().__init__()
        self.setWindowTitle("Smart A4 Collage Layout")
        self.resize(900, 600)
        self.image_list = image_list
        self.image_data = []
        self.layout_pages = []  # Changed to store multiple pages
        self.current_page = 0
        self.processing_thread = None
        self.a4_width_px = 2480
        self.a4_height_px = 3508

        self.previewLabel = InteractiveLabel()
        self.previewLabel.set_parent_dialog(self)
        self.previewLabel.setAlignment(Qt.AlignCenter)
        self.previewLabel.setScaledContents(False)

        self.scrollArea = QScrollArea()
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setWidget(self.previewLabel)

        self.exportPngBtn = QPushButton("Export as PNG")
        self.exportPngBtn.clicked.connect(self.export_as_png)

        self.exportPdfBtn = QPushButton("Export as PDF")
        self.exportPdfBtn.clicked.connect(self.export_as_pdf)

        self.printBtn = QPushButton("Print Layout")
        self.printBtn.clicked.connect(self.print_layout)

        self.layoutModeBox = QComboBox()
        self.layoutModeBox.addItems(["Default Collage", "FUll Page", "Wallet (4)", "Wallet (9)", "Grid 4x4", "Grid 5x5", "Grid 6x6"])
        self.layoutModeBox.currentIndexChanged.connect(self.generate_collage)

        self.toggleRatioBtn = QPushButton("Toggle Aspect Ratio Lock")
        self.toggleRatioBtn.setCheckable(True)
        self.toggleRatioBtn.setChecked(True)
        self.toggleRatioBtn.clicked.connect(self.toggle_aspect_ratio)
        
        self.resetLayoutBtn = QPushButton("Reset Layout")
        self.resetLayoutBtn.clicked.connect(self.generate_collage)

        self.prevPageBtn = QPushButton("Previous Page")
        self.prevPageBtn.clicked.connect(self.prev_page)
        self.nextPageBtn = QPushButton("Next Page")
        self.nextPageBtn.clicked.connect(self.next_page)
        self.pageLabel = QLabel("Page 1 of 1")

        self.statusBar = QStatusBar()
        self.statusBar.showMessage("Ready")

        btnLayout1 = QHBoxLayout()
        btnLayout1.addWidget(self.layoutModeBox)
        btnLayout1.addWidget(self.resetLayoutBtn)
        btnLayout1.addWidget(self.toggleRatioBtn)
        
        btnLayout2 = QHBoxLayout()
        btnLayout2.addWidget(self.prevPageBtn)
        btnLayout2.addWidget(self.pageLabel)
        btnLayout2.addWidget(self.nextPageBtn)
        
        btnLayout3 = QHBoxLayout()
        btnLayout3.addWidget(self.exportPngBtn)
        btnLayout3.addWidget(self.exportPdfBtn)
        btnLayout3.addWidget(self.printBtn)

        mainLayout = QVBoxLayout()
        mainLayout.addWidget(self.scrollArea)
        mainLayout.addLayout(btnLayout1)
        mainLayout.addLayout(btnLayout2)
        mainLayout.addLayout(btnLayout3)
        mainLayout.addWidget(self.statusBar)

        self.setLayout(mainLayout)
        self.generate_collage()

    def toggle_aspect_ratio(self):
        self.previewLabel.aspect_ratio_locked = self.toggleRatioBtn.isChecked()

    def generate_collage(self):
        self.statusBar.showMessage("Generating layout...")
        QApplication.processEvents()  # Allow UI to update
        
        mode = self.layoutModeBox.currentText()
        padding = 40
        self.image_data = []
        self.current_page = 0
        
        if mode == "FUll Page":
            self.generate_vertical_layout( 0 , padding)
        elif mode == "Wallet (4)":
            self.generate_wallet_layout(2, 2, padding)
        elif mode == "Wallet (9)":
            self.generate_wallet_layout(3, 3, padding)
        elif mode == "Grid 4x4":
            self.generate_wallet_layout(4, 4, padding)
        elif mode == "Grid 5x5":
            self.generate_wallet_layout(5, 5, padding)
        elif mode == "Grid 6x6":
            self.generate_wallet_layout(6, 6, padding)
        else:  # Default Collage Mode
            self.generate_default_layout(padding)
        
        self.update_page_controls()
        self.start_processing_thread()

    def generate_vertical_layout(self, padding):
        page_images = []
        current_page = 0
        y = padding
        
        for idx, img in enumerate(self.image_list):
            scale = (self.a4_width_px - 2*padding) / img.shape[1]
            new_w = int(img.shape[1] * scale)
            new_h = int(img.shape[0] * scale)
            
            # If image doesn't fit on current page, create new page
            if y + new_h > self.a4_height_px - padding:
                current_page += 1
                y = padding
            
            resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
            self.image_data.append({
                "index": idx, 
                "x": padding, 
                "y": y, 
                "w": new_w, 
                "h": new_h, 
                "image": img,
                "resized": resized,
                "page_number": current_page
            })
            
            y += new_h + padding

    def generate_wallet_layout(self, rows, cols, padding):
        cell_w = (self.a4_width_px - (cols+1)*padding) // cols
        cell_h = (self.a4_height_px - (rows+1)*padding) // rows
        images_per_page = rows * cols
        current_page = 0
        position_in_page = 0
        
        for idx, img in enumerate(self.image_list):
            # Calculate position in current page
            if position_in_page >= images_per_page:
                current_page += 1
                position_in_page = 0
            
            row = (position_in_page // cols) % rows
            col = position_in_page % cols
            
            scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
            new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
            resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
            
            x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
            y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
            
            self.image_data.append({
                "index": idx, 
                "x": x, 
                "y": y, 
                "w": new_w, 
                "h": new_h, 
                "image": img,
                "resized": resized,
                "page_number": current_page
            })
            
            position_in_page += 1

    def generate_default_layout(self, padding):
        sorted_images = sorted([(i, img) for i, img in enumerate(self.image_list)],
                               key=lambda pair: pair[1].shape[0]*pair[1].shape[1], reverse=True)
        
        current_page = 0
        left_width = int(self.a4_width_px * 0.6)
        right_width = self.a4_width_px - left_width - 2 * padding
        
        if sorted_images:
            # First image on left
            idx0, left_img = sorted_images[0]
            lh, lw = left_img.shape[:2]
            scale = min((self.a4_height_px - 2*padding) / lh, left_width / lw)
            new_lw, new_lh = int(lw * scale), int(lh * scale)
            resized_left = cv2.resize(left_img, (new_lw, new_lh), interpolation=cv2.INTER_AREA)
            
            self.image_data.append({
                "index": idx0, 
                "x": padding, 
                "y": padding, 
                "w": new_lw, 
                "h": new_lh, 
                "image": left_img,
                "resized": resized_left,
                "page_number": current_page
            })

            # Other images on right
            right_x = left_width + 2 * padding
            right_y = padding
            
            for idx, img in sorted_images[1:]:
                ih, iw = img.shape[:2]
                max_rh = (self.a4_height_px - 3 * padding) // 2
                scale = min(max_rh / ih, right_width / iw)
                nw, nh = int(iw * scale), int(ih * scale)
                
                # If image doesn't fit, create new page
                if right_y + nh > self.a4_height_px - padding:
                    current_page += 1
                    right_y = padding
                    
                    # Add largest remaining image to left of new page
                    remaining_images = sorted_images[idx+1:]
                    if remaining_images:
                        idx_next, next_img = remaining_images[0]
                        lh, lw = next_img.shape[:2]
                        scale = min((self.a4_height_px - 2*padding) / lh, left_width / lw)
                        new_lw, new_lh = int(lw * scale), int(lh * scale)
                        resized_left = cv2.resize(next_img, (new_lw, new_lh), interpolation=cv2.INTER_AREA)
                        
                        self.image_data.append({
                            "index": idx_next, 
                            "x": padding, 
                            "y": padding, 
                            "w": new_lw, 
                            "h": new_lh, 
                            "image": next_img,
                            "resized": resized_left,
                            "page_number": current_page
                        })
                        
                        # Skip this image in the right column loop
                        continue
                
                resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
                self.image_data.append({
                    "index": idx, 
                    "x": right_x, 
                    "y": right_y, 
                    "w": nw, 
                    "h": nh, 
                    "image": img,
                    "resized": resized,
                    "page_number": current_page
                })
                right_y += nh + padding

    def update_page_controls(self):
        total_pages = max((data['page_number'] for data in self.image_data), default=0) + 1
        self.pageLabel.setText(f"Page {self.current_page + 1} of {total_pages}")
        self.prevPageBtn.setEnabled(self.current_page > 0)
        self.nextPageBtn.setEnabled(self.current_page < total_pages - 1)

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.update_page_controls()
            self.start_processing_thread()

    def next_page(self):
        total_pages = max((data['page_number'] for data in self.image_data), default=0) + 1
        if self.current_page < total_pages - 1:
            self.current_page += 1
            self.update_page_controls()
            self.start_processing_thread()

    def start_processing_thread(self):
        if self.processing_thread and self.processing_thread.isRunning():
            self.processing_thread.terminate()
            
        self.statusBar.showMessage("Updating layout...")
        self.processing_thread = ImageProcessingThread(
            [data for data in self.image_data if data['page_number'] == self.current_page],
            (self.a4_width_px, self.a4_height_px),
            self.previewLabel.selected_image
        )
        self.processing_thread.processing_complete.connect(self.on_processing_complete)
        self.processing_thread.start()

    @pyqtSlot(list)
    def on_processing_complete(self, pages):
        if pages:
            self.layout_pages = pages
            self.update_preview()
        self.statusBar.showMessage("Ready")

    def update_preview(self):
        if not self.layout_pages or self.current_page >= len(self.layout_pages):
            return
            
        rgb = cv2.cvtColor(self.layout_pages[self.current_page], cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qImg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qImg)
        self.previewLabel.setPixmap(pixmap.scaled(
            self.scrollArea.viewport().width(),
            self.scrollArea.viewport().height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        ))
        self.previewLabel.update()

    def export_as_png(self):
        if not self.layout_pages:
            return
            
        temp_selection = self.previewLabel.selected_image
        self.previewLabel.selected_image = None
        
        # Get directory to save all PNGs
        dir_path = QFileDialog.getExistingDirectory(self, "Select Directory to Save PNGs")
        if dir_path:
            for i, page in enumerate(self.layout_pages):
                filename = os.path.join(dir_path, f"a4_collage_page_{i+1}.png")
                cv2.imwrite(filename, page, [int(cv2.IMWRITE_PNG_COMPRESSION), 0])
            
            QMessageBox.information(self, "Export", f"Saved {len(self.layout_pages)} pages as PNGs in {dir_path}")
        
        self.previewLabel.selected_image = temp_selection
        self.start_processing_thread()
        
    def export_as_pdf(self):
        if not self.image_data:
            QMessageBox.warning(self, "No Images", "No images to export. Please generate a layout first.")
            return
        
        # Temporarily disable selection highlight for clean export
        temp_selection = self.previewLabel.selected_image
        self.previewLabel.selected_image = None
        
        # Get save location from user
        pdf_path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "a4_collage_output.pdf", "PDF Files (*.pdf)")
        if not pdf_path:
            # User cancelled, restore selection and return
            self.previewLabel.selected_image = temp_selection
            return
        
        try:
            # Get total number of pages
            total_pages = max((data['page_number'] for data in self.image_data), default=0) + 1
            
            # Update status bar
            self.statusBar.showMessage(f"Generating {total_pages} pages for PDF export...")
            QApplication.processEvents()
            
            # Generate all pages by processing each page separately
            all_pages = []
            for page_num in range(total_pages):
                self.statusBar.showMessage(f"Processing page {page_num + 1} of {total_pages}...")
                QApplication.processEvents()
                
                # Create canvas for this page
                canvas = np.ones((self.a4_height_px, self.a4_width_px, 3), dtype=np.uint8) * 255
                
                # Get all images for this page
                page_images = [data for data in self.image_data if data['page_number'] == page_num]
                
                # Draw all images on this page
                for data in page_images:
                    x, y, w, h = data["x"], data["y"], data["w"], data["h"]
                    
                    # Resize image if needed
                    if 'resized' not in data or data['w'] != data['resized'].shape[1] or data['h'] != data['resized'].shape[0]:
                        data['resized'] = cv2.resize(data["image"], (w, h), interpolation=cv2.INTER_AREA)
                    
                    # Boundary checking
                    x_end = min(x + w, self.a4_width_px)
                    y_end = min(y + h, self.a4_height_px)
                    w_adj = x_end - x
                    h_adj = y_end - y
                    
                    if x >= 0 and y >= 0 and w_adj > 0 and h_adj > 0:
                        canvas[y:y_end, x:x_end] = data['resized'][:h_adj, :w_adj]
                
                all_pages.append(canvas)
            
            # Create PDF with A4 dimensions
            pdf = FPDF(unit="pt", format=[self.a4_width_px, self.a4_height_px])
            
            # Process each page for PDF
            temp_dir = os.path.dirname(pdf_path) or os.getcwd()
            temp_paths = []
            
            for i, page in enumerate(all_pages):
                self.statusBar.showMessage(f"Adding page {i+1} to PDF...")
                QApplication.processEvents()
                
                # Create temporary image file
                temp_filename = f"_temp_collage_page_{i}_{int(time.time())}.png"
                temp_path = os.path.join(temp_dir, temp_filename)
                
                # Save page as PNG with high quality
                success = cv2.imwrite(temp_path, page, [
                    int(cv2.IMWRITE_PNG_COMPRESSION), 1,  # Low compression for better quality
                    int(cv2.IMWRITE_PNG_STRATEGY), cv2.IMWRITE_PNG_STRATEGY_DEFAULT
                ])
                
                if not success:
                    raise Exception(f"Failed to save temporary image for page {i+1}")
                
                temp_paths.append(temp_path)
                
                # Add page to PDF
                pdf.add_page()
                pdf.image(temp_path, 0, 0, self.a4_width_px, self.a4_height_px)
            
            # Save the final PDF
            self.statusBar.showMessage("Saving PDF file...")
            QApplication.processEvents()
            pdf.output(pdf_path)
            
            # Show success message
            QMessageBox.information(
                self, 
                "Export Successful", 
                f"Successfully exported {len(all_pages)} pages to PDF:\n{pdf_path}"
            )
            
        except Exception as e:
            # Show error message
            QMessageBox.critical(
                self, 
                "Export Error", 
                f"Failed to export PDF:\n{str(e)}"
            )
            
        finally:
            # Clean up temporary files
            for temp_path in temp_paths:
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except Exception as cleanup_error:
                    print(f"Warning: Could not remove temporary file {temp_path}: {cleanup_error}")
            
            # Restore the original selection and update display
            self.previewLabel.selected_image = temp_selection
            self.statusBar.showMessage("Ready")
            
            # Refresh the display if there was a selection
            if temp_selection is not None:
                self.start_processing_thread()
            else:
                self.update_preview()

    def print_layout(self):
        if not self.image_data:
            QMessageBox.warning(self, "No Images", "No images to print. Please generate a layout first.")
            return
        
        # Temporarily disable selection highlight for clean print
        temp_selection = self.previewLabel.selected_image
        self.previewLabel.selected_image = None
        
        try:
            # Get total number of pages
            total_pages = max((data['page_number'] for data in self.image_data), default=0) + 1
            
            # Update status bar
            self.statusBar.showMessage(f"Preparing {total_pages} pages for printing...")
            QApplication.processEvents()
            
            # Create temporary directory for print images
            import tempfile
            temp_dir = tempfile.mkdtemp(prefix="collage_print_")
            temp_paths = []
            
            # Generate all pages and save as temporary images
            for page_num in range(total_pages):
                self.statusBar.showMessage(f"Preparing page {page_num + 1} of {total_pages}...")
                QApplication.processEvents()
                
                # Create canvas for this page
                canvas = np.ones((self.a4_height_px, self.a4_width_px, 3), dtype=np.uint8) * 255
                
                # Get all images for this page
                page_images = [data for data in self.image_data if data['page_number'] == page_num]
                
                # Draw all images on this page
                for data in page_images:
                    x, y, w, h = data["x"], data["y"], data["w"], data["h"]
                    
                    # Resize image if needed
                    if 'resized' not in data or data['w'] != data['resized'].shape[1] or data['h'] != data['resized'].shape[0]:
                        data['resized'] = cv2.resize(data["image"], (w, h), interpolation=cv2.INTER_AREA)
                    
                    # Boundary checking
                    x_end = min(x + w, self.a4_width_px)
                    y_end = min(y + h, self.a4_height_px)
                    w_adj = x_end - x
                    h_adj = y_end - y
                    
                    if x >= 0 and y >= 0 and w_adj > 0 and h_adj > 0:
                        canvas[y:y_end, x:x_end] = data['resized'][:h_adj, :w_adj]
                
                # Save page as high-quality image
                temp_filename = f"collage_page_{page_num + 1}_of_{total_pages}.png"
                temp_path = os.path.join(temp_dir, temp_filename)
                
                # Save with high quality settings
                success = cv2.imwrite(temp_path, canvas, [
                    int(cv2.IMWRITE_PNG_COMPRESSION), 1,  # Low compression for better quality
                    int(cv2.IMWRITE_PNG_STRATEGY), cv2.IMWRITE_PNG_STRATEGY_DEFAULT
                ])
                
                if success:
                    temp_paths.append(temp_path)
                else:
                    raise Exception(f"Failed to save temporary image for page {page_num + 1}")
            
            self.statusBar.showMessage("Opening Windows Print Pictures dialog...")
            QApplication.processEvents()
            
            # Open Windows Print Pictures dialog
            if temp_paths:
                try:
                    # Method 1: Try using Windows shell command to open print pictures dialog
                    import subprocess
                    
                    # Create a command to select all images and open print dialog
                    if len(temp_paths) == 1:
                        # Single image - open directly
                        subprocess.run(['rundll32.exe', 'shimgvw.dll,ImageView_PrintTo', temp_paths[0]], 
                                    check=False, shell=True)
                    else:
                        # Multiple images - try to open folder and select all images
                        # First try: Use Windows Photo Viewer or Photos app
                        try:
                            # Try Windows Photos app first
                            for path in temp_paths:
                                subprocess.run(['start', 'ms-photos:', path], 
                                            check=False, shell=True, capture_output=True)
                                time.sleep(0.5)  # Small delay between opening images
                        except:
                            # Fallback: Open each image for printing individually
                            for i, path in enumerate(temp_paths):
                                try:
                                    # Use shell execute to print
                                    os.startfile(path, 'print')
                                    if i < len(temp_paths) - 1:  # Don't sleep after last image
                                        time.sleep(1)  # Give time for print dialog to appear
                                except Exception as e:
                                    print(f"Failed to open print dialog for page {i+1}: {e}")
                    
                    # Show info message
                    QMessageBox.information(
                        self, 
                        "Print Dialog Opened", 
                        f"Opened Windows print dialog for {len(temp_paths)} pages.\n\n"
                        f"Pages will be named:\n" + 
                        "\n".join([f"• {os.path.basename(path)}" for path in temp_paths]) +
                        f"\n\nTemporary files will be cleaned up automatically."
                    )
                    
                except Exception as e:
                    # Fallback: Open folder containing images
                    try:
                        os.startfile(temp_dir)
                        QMessageBox.information(
                            self, 
                            "Print Folder Opened", 
                            f"Opened folder with {len(temp_paths)} pages ready for printing.\n\n"
                            f"Select the images and right-click → Print to use Windows Print Pictures dialog.\n\n"
                            f"Folder: {temp_dir}"
                        )
                    except:
                        QMessageBox.critical(
                            self, 
                            "Print Error", 
                            f"Could not open print dialog. Images saved to:\n{temp_dir}\n\n"
                            f"Please navigate to this folder and print the images manually."
                        )
            
            # Schedule cleanup after a delay (giving time for printing)
            from PyQt5.QtCore import QTimer
            def cleanup_temp_files():
                try:
                    for path in temp_paths:
                        if os.path.exists(path):
                            os.remove(path)
                    if os.path.exists(temp_dir):
                        os.rmdir(temp_dir)
                except Exception as e:
                    print(f"Cleanup warning: {e}")
            
            # Clean up after 5 minutes (300000 ms)
            QTimer.singleShot(300000, cleanup_temp_files)
            
        except Exception as e:
            QMessageBox.critical(self, "Print Error", f"Failed to prepare for printing: {str(e)}")
            
        finally:
            # Restore the original selection and update display
            self.previewLabel.selected_image = temp_selection
            self.statusBar.showMessage("Ready")
            
            # Refresh the display if there was a selection
            if temp_selection is not None:
                self.start_processing_thread()
            else:
                self.update_preview()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    files, _ = QFileDialog.getOpenFileNames(None, "Select Images", "", "Image Files (*.png *.jpg *.jpeg *.bmp *.pdf)")
    images = [cv2.imread(f) for f in files if os.path.exists(f)]
    images = [img for img in images if img is not None]

    if images:
        dlg = SmartA4CollageDialog(images)
        dlg.exec_()
    else:
        QMessageBox.critical(None, "No Images", "No valid images selected.")

    sys.exit(app.exec_())