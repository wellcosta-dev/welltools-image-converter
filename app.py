#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════╗
║  wellcosta-dev / image-converter             ║
║  Kostyál Árpád · wellcosta.dev               ║
║  Universal Image Converter — PyQt6 + Pillow  ║
╚══════════════════════════════════════════════╝
"""

import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QComboBox, QProgressBar,
    QListWidget, QListWidgetItem, QFrame, QSplitter, QSpinBox,
    QCheckBox, QMessageBox, QStatusBar
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QMimeData
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QFont, QColor, QPalette
from PIL import Image
import pillow_heif

# ── HEIC támogatás regisztrálása
pillow_heif.register_heif_opener()

SUPPORTED_FORMATS = [
    "JPG", "JPEG", "PNG", "WEBP", "BMP", "TIFF", "GIF", "ICO",
    "HEIC", "HEIF", "AVIF", "PDF"
]

OUTPUT_FORMATS = [
    "JPG", "PNG", "WEBP", "BMP", "TIFF", "GIF", "ICO", "PDF"
]

# ── Design

DARK_STYLE = """
QMainWindow, QWidget {
    background-color: #0f0f11;
    color: #e8e8ec;
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
}

QLabel#title {
    font-size: 22px;
    font-weight: 700;
    color: #ffffff;
    letter-spacing: -0.5px;
}

QLabel#subtitle {
    font-size: 12px;
    color: #6b6b7a;
}

QLabel#section {
    font-size: 11px;
    font-weight: 600;
    color: #6b6b7a;
    text-transform: uppercase;
    letter-spacing: 1px;
}

QFrame#dropzone {
    border: 1.5px dashed #2a2a35;
    border-radius: 12px;
    background-color: #141418;
    min-height: 120px;
}

QFrame#dropzone:hover {
    border-color: #4f46e5;
    background-color: #16161e;
}

QListWidget {
    background-color: #141418;
    border: 1px solid #1e1e28;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}

QListWidget::item {
    padding: 6px 10px;
    border-radius: 6px;
    color: #c8c8d4;
}

QListWidget::item:selected {
    background-color: #1e1e2e;
    color: #ffffff;
}

QListWidget::item:hover {
    background-color: #1a1a24;
}

QPushButton#primary {
    background-color: #4f46e5;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton#primary:hover {
    background-color: #4338ca;
}

QPushButton#primary:pressed {
    background-color: #3730a3;
}

QPushButton#primary:disabled {
    background-color: #2a2a35;
    color: #4a4a5a;
}

QPushButton#secondary {
    background-color: #1e1e28;
    color: #c8c8d4;
    border: 1px solid #2a2a35;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 12px;
}

QPushButton#secondary:hover {
    background-color: #252532;
    color: #ffffff;
}

QPushButton#danger {
    background-color: transparent;
    color: #6b6b7a;
    border: 1px solid #2a2a35;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 12px;
}

QPushButton#danger:hover {
    background-color: #1e0a0a;
    color: #f87171;
    border-color: #3a1a1a;
}

QComboBox {
    background-color: #1e1e28;
    color: #e8e8ec;
    border: 1px solid #2a2a35;
    border-radius: 8px;
    padding: 8px 12px;
    min-width: 100px;
}

QComboBox:hover {
    border-color: #4f46e5;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #1a1a24;
    border: 1px solid #2a2a35;
    border-radius: 8px;
    selection-background-color: #2a2a3e;
    color: #e8e8ec;
}

QProgressBar {
    background-color: #1e1e28;
    border: none;
    border-radius: 4px;
    height: 6px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #4f46e5;
    border-radius: 4px;
}

QSpinBox {
    background-color: #1e1e28;
    color: #e8e8ec;
    border: 1px solid #2a2a35;
    border-radius: 8px;
    padding: 8px 12px;
    min-width: 80px;
}

QSpinBox:hover {
    border-color: #4f46e5;
}

QCheckBox {
    color: #c8c8d4;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1.5px solid #2a2a35;
    background-color: #1e1e28;
}

QCheckBox::indicator:checked {
    background-color: #4f46e5;
    border-color: #4f46e5;
}

QStatusBar {
    background-color: #0a0a0d;
    color: #6b6b7a;
    font-size: 11px;
    border-top: 1px solid #1e1e28;
}

QSplitter::handle {
    background-color: #1e1e28;
    width: 1px;
}

QFrame#divider {
    background-color: #1e1e28;
    max-height: 1px;
}
"""

# ── Konvertáló thread

class ConvertThread(QThread):
    progress = pyqtSignal(int)
    file_done = pyqtSignal(str, bool, str)
    finished = pyqtSignal(int, int)

    def __init__(self, files, output_format, output_dir, quality, resize_enabled, resize_width, resize_height):
        super().__init__()
        self.files = files
        self.output_format = output_format
        self.output_dir = output_dir
        self.quality = quality
        self.resize_enabled = resize_enabled
        self.resize_width = resize_width
        self.resize_height = resize_height

    def run(self):
        success = 0
        fail = 0
        total = len(self.files)

        for i, filepath in enumerate(self.files):
            try:
                img = Image.open(filepath)

                # ── RGBA → RGB ha JPG-be
                if self.output_format in ('JPG', 'JPEG') and img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')

                # ── Átméretezés
                if self.resize_enabled and self.resize_width > 0 and self.resize_height > 0:
                    img = img.resize((self.resize_width, self.resize_height), Image.LANCZOS)

                # ── Output fájlnév
                stem = Path(filepath).stem
                ext = self.output_format.lower()
                if ext == 'jpg':
                    ext = 'jpg'
                out_path = Path(self.output_dir) / f"{stem}.{ext}"

                # ── Egyedi fájlnév ha már létezik
                counter = 1
                while out_path.exists():
                    out_path = Path(self.output_dir) / f"{stem}_{counter}.{ext}"
                    counter += 1

                # ── Mentés
                save_kwargs = {}
                if self.output_format in ('JPG', 'JPEG'):
                    save_kwargs['quality'] = self.quality
                    save_kwargs['optimize'] = True
                elif self.output_format == 'WEBP':
                    save_kwargs['quality'] = self.quality
                elif self.output_format == 'PNG':
                    save_kwargs['optimize'] = True

                fmt = 'JPEG' if self.output_format in ('JPG', 'JPEG') else self.output_format
                img.save(str(out_path), format=fmt, **save_kwargs)

                success += 1
                self.file_done.emit(Path(filepath).name, True, str(out_path))

            except Exception as e:
                fail += 1
                self.file_done.emit(Path(filepath).name, False, str(e))

            self.progress.emit(int((i + 1) / total * 100))

        self.finished.emit(success, fail)


# ── Drop zone widget

class DropZone(QFrame):
    files_dropped = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("dropzone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)

        icon = QLabel("↓")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size: 28px; color: #3a3a4a;")

        text = QLabel("Húzd ide a képeket, vagy kattints a böngészéshez")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text.setStyleSheet("color: #4a4a5a; font-size: 12px;")

        hint = QLabel("JPG · PNG · WEBP · HEIC · AVIF · BMP · TIFF · GIF és más formátumok")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("color: #2a2a3a; font-size: 11px;")

        layout.addWidget(icon)
        layout.addWidget(text)
        layout.addWidget(hint)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet("QFrame#dropzone { border: 1.5px dashed #4f46e5; background-color: #16161e; border-radius: 12px; }")

    def dragLeaveEvent(self, event):
        self.setStyleSheet("")

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet("")
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if Path(path).suffix.upper().lstrip('.') in SUPPORTED_FORMATS:
                files.append(path)
        if files:
            self.files_dropped.emit(files)

    def mousePressEvent(self, event):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Képek kiválasztása", "",
            "Képfájlok (*.jpg *.jpeg *.png *.webp *.bmp *.tiff *.gif *.ico *.heic *.heif *.avif *.pdf)"
        )
        if files:
            self.files_dropped.emit(files)


# ── Main frame

class ImageConverter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.files = []
        self.output_dir = str(Path.home() / "Pictures")
        self.convert_thread = None

        self.setWindowTitle("Image Converter — wellcosta-dev | Kostyál Árpád")
        self.setMinimumSize(820, 600)
        self.resize(960, 680)
        self.setStyleSheet(DARK_STYLE)

        self._build_ui()
        self._update_status()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main = QVBoxLayout(central)
        main.setContentsMargins(24, 24, 24, 16)
        main.setSpacing(16)

        # ── Header
        header = QHBoxLayout()
        title_block = QVBoxLayout()
        title_block.setSpacing(2)

        title = QLabel("Image Converter")
        title.setObjectName("title")
        subtitle = QLabel("wellcosta-dev · Kostyál Árpád · Bármilyen képformátum, bármilyen formátumba")
        subtitle.setObjectName("subtitle")

        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header.addLayout(title_block)
        header.addStretch()

        version = QLabel("v1.0")
        version.setStyleSheet("color: #2a2a3a; font-size: 11px;")
        header.addWidget(version)
        main.addLayout(header)

        # ── Divider
        div = QFrame()
        div.setObjectName("divider")
        div.setFrameShape(QFrame.Shape.HLine)
        main.addWidget(div)

        # ── Drop zone
        self.drop_zone = DropZone()
        self.drop_zone.files_dropped.connect(self.add_files)
        self.drop_zone.setFixedHeight(110)
        main.addWidget(self.drop_zone)

        # ── Fájl lista + beállítások
        content = QHBoxLayout()
        content.setSpacing(16)

        # Bal – fájllista
        left = QVBoxLayout()
        left.setSpacing(8)

        list_header = QHBoxLayout()
        list_label = QLabel("FÁJLOK")
        list_label.setObjectName("section")
        self.count_label = QLabel("0 fájl")
        self.count_label.setStyleSheet("color: #4a4a5a; font-size: 11px;")
        list_header.addWidget(list_label)
        list_header.addStretch()
        list_header.addWidget(self.count_label)

        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)

        list_btns = QHBoxLayout()
        btn_clear = QPushButton("Lista törlése")
        btn_clear.setObjectName("danger")
        btn_clear.clicked.connect(self.clear_files)
        btn_remove = QPushButton("Kijelöltek törlése")
        btn_remove.setObjectName("secondary")
        btn_remove.clicked.connect(self.remove_selected)
        list_btns.addWidget(btn_remove)
        list_btns.addWidget(btn_clear)

        left.addLayout(list_header)
        left.addWidget(self.file_list)
        left.addLayout(list_btns)
        content.addLayout(left, 2)

        # Jobb – beállítások
        right = QVBoxLayout()
        right.setSpacing(16)
        right.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Formátum
        fmt_label = QLabel("KIMENETI FORMÁTUM")
        fmt_label.setObjectName("section")
        self.format_combo = QComboBox()
        self.format_combo.addItems(OUTPUT_FORMATS)
        self.format_combo.setCurrentText("JPG")

        # Minőség
        quality_label = QLabel("MINŐSÉG (JPG/WEBP)")
        quality_label.setObjectName("section")
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(1, 100)
        self.quality_spin.setValue(90)
        self.quality_spin.setSuffix("%")

        # Átméretezés
        resize_label = QLabel("ÁTMÉRETEZÉS")
        resize_label.setObjectName("section")
        self.resize_check = QCheckBox("Átméretezés engedélyezése")
        resize_dims = QHBoxLayout()
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 99999)
        self.width_spin.setValue(1920)
        self.width_spin.setSuffix(" px")
        self.width_spin.setEnabled(False)
        x_label = QLabel("×")
        x_label.setStyleSheet("color: #4a4a5a;")
        self.height_spin = QSpinBox()
        self.height_spin.setRange(1, 99999)
        self.height_spin.setValue(1080)
        self.height_spin.setSuffix(" px")
        self.height_spin.setEnabled(False)
        resize_dims.addWidget(self.width_spin)
        resize_dims.addWidget(x_label)
        resize_dims.addWidget(self.height_spin)
        self.resize_check.toggled.connect(self.width_spin.setEnabled)
        self.resize_check.toggled.connect(self.height_spin.setEnabled)

        # Output mappa
        out_label = QLabel("MENTÉSI MAPPA")
        out_label.setObjectName("section")
        out_row = QHBoxLayout()
        self.out_path_label = QLabel(self.output_dir)
        self.out_path_label.setStyleSheet("color: #6b6b7a; font-size: 11px;")
        self.out_path_label.setWordWrap(True)
        btn_browse = QPushButton("Mappa…")
        btn_browse.setObjectName("secondary")
        btn_browse.setFixedWidth(70)
        btn_browse.clicked.connect(self.browse_output)
        out_row.addWidget(self.out_path_label, 1)
        out_row.addWidget(btn_browse)

        # Konvertálás gomb
        self.btn_convert = QPushButton("Konvertálás")
        self.btn_convert.setObjectName("primary")
        self.btn_convert.setFixedHeight(42)
        self.btn_convert.clicked.connect(self.start_convert)
        self.btn_convert.setEnabled(False)

        # Progress
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setVisible(False)
        self.progress.setFixedHeight(6)

        right.addWidget(fmt_label)
        right.addWidget(self.format_combo)
        right.addWidget(quality_label)
        right.addWidget(self.quality_spin)
        right.addWidget(resize_label)
        right.addWidget(self.resize_check)
        right.addLayout(resize_dims)
        right.addWidget(out_label)
        right.addLayout(out_row)
        right.addStretch()
        right.addWidget(self.progress)
        right.addWidget(self.btn_convert)

        content.addLayout(right, 1)
        main.addLayout(content)

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Kész · wellcosta-dev")

    def add_files(self, files):
        existing = set(self.files)
        added = 0
        for f in files:
            if f not in existing:
                self.files.append(f)
                existing.add(f)
                item = QListWidgetItem(Path(f).name)
                item.setToolTip(f)
                self.file_list.addItem(item)
                added += 1
        self._update_status()
        if added:
            self.status.showMessage(f"{added} fájl hozzáadva")

    def clear_files(self):
        self.files.clear()
        self.file_list.clear()
        self._update_status()

    def remove_selected(self):
        selected = self.file_list.selectedItems()
        for item in selected:
            row = self.file_list.row(item)
            self.file_list.takeItem(row)
            self.files.pop(row)
        self._update_status()

    def browse_output(self):
        d = QFileDialog.getExistingDirectory(self, "Mentési mappa", self.output_dir)
        if d:
            self.output_dir = d
            self.out_path_label.setText(d)

    def _update_status(self):
        count = len(self.files)
        self.count_label.setText(f"{count} fájl")
        self.btn_convert.setEnabled(count > 0)

    def start_convert(self):
        if not self.files:
            return

        self.btn_convert.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setValue(0)

        self.convert_thread = ConvertThread(
            files=self.files,
            output_format=self.format_combo.currentText(),
            output_dir=self.output_dir,
            quality=self.quality_spin.value(),
            resize_enabled=self.resize_check.isChecked(),
            resize_width=self.width_spin.value(),
            resize_height=self.height_spin.value()
        )
        self.convert_thread.progress.connect(self.progress.setValue)
        self.convert_thread.file_done.connect(self.on_file_done)
        self.convert_thread.finished.connect(self.on_finished)
        self.convert_thread.start()

    def on_file_done(self, filename, success, info):
        if success:
            self.status.showMessage(f"✓ {filename}")
        else:
            self.status.showMessage(f"✗ {filename}: {info}")

    def on_finished(self, success, fail):
        self.btn_convert.setEnabled(True)
        self.progress.setVisible(False)
        total = success + fail
        msg = f"Kész: {success}/{total} fájl konvertálva"
        if fail:
            msg += f" · {fail} hiba"
        self.status.showMessage(msg)
        QMessageBox.information(
            self, "Konvertálás kész",
            f"✓ Sikeres: {success}\n✗ Hibás: {fail}\n\nMentve: {self.output_dir}"
        )


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Image Converter")
    app.setOrganizationName("wellcosta-dev | Kostyál Árpád")
    window = ImageConverter()
    window.show()
    sys.exit(app.exec())