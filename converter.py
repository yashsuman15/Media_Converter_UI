import os
import sys
import threading
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QPushButton,
    QListWidget,
    QFileDialog,
    QLabel,
    QProgressBar,
    QFrame,
    QMessageBox,
    QLineEdit,
    QDialog,
    QDialogButtonBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QDragEnterEvent, QDropEvent

from converter_logic import (
    CONVERSION_TYPES,
    detect_ffmpeg,
    run_conversion,
    filter_files_by_extension,
    save_ffmpeg_path,
    has_input_fields,
)


class ConversionThread(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)

    def __init__(
        self, files, output_dir, conversion_type, ffmpeg_path, extra_params=None
    ):
        super().__init__()
        self.files = files
        self.output_dir = output_dir
        self.conversion_type = conversion_type
        self.ffmpeg_path = ffmpeg_path
        self.extra_params = extra_params or {}

    def run(self):
        total = len(self.files)
        success_count = 0
        errors = []

        for i, file_path in enumerate(self.files):
            self.progress.emit(int((i / total) * 100), os.path.basename(file_path))

            success, result = run_conversion(
                file_path,
                self.output_dir,
                self.conversion_type,
                self.ffmpeg_path,
                self.extra_params,
            )

            if success:
                success_count += 1
            else:
                errors.append(f"{os.path.basename(file_path)}: {result}")

        self.progress.emit(100, "Complete")

        if errors:
            error_msg = f"Completed with {len(errors)} error(s):\n" + "\n".join(
                errors[:5]
            )
            if len(errors) > 5:
                error_msg += f"\n... and {len(errors) - 5} more"
            self.finished.emit(success_count > 0, error_msg)
        else:
            self.finished.emit(True, f"Successfully converted {success_count} file(s)")


class FFmpegPathDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FFmpeg Path")
        self.setModal(True)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("FFmpeg not found. Please select the ffmpeg.exe path:"))

        path_layout = QHBoxLayout()
        self.path_edit = QLineEdit()
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self.browse)
        path_layout.addWidget(self.path_edit)
        path_layout.addWidget(browse_btn)
        layout.addLayout(path_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def browse(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select ffmpeg.exe", "", "Executable (*.exe)"
        )
        if file_path:
            self.path_edit.setText(file_path)


class ConversionInputDialog(QDialog):
    def __init__(self, input_fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Conversion Settings")
        self.setModal(True)
        self.input_fields = input_fields
        self.widgets = {}

        layout = QVBoxLayout(self)

        for field in input_fields:
            field_layout = QHBoxLayout()
            field_layout.addWidget(QLabel(field["label"]))

            if field.get("type") == "combo":
                widget = QComboBox()
                widget.addItems(field.get("options", []))
                if "default" in field:
                    idx = widget.findText(field["default"])
                    if idx >= 0:
                        widget.setCurrentIndex(idx)
            else:
                widget = QLineEdit()
                widget.setText(field.get("default", ""))

            self.widgets[field["name"]] = widget
            field_layout.addWidget(widget)
            layout.addLayout(field_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        values = {}
        for name, widget in self.widgets.items():
            if isinstance(widget, QComboBox):
                values[name] = widget.currentText()
            else:
                values[name] = widget.text()
        return values


class DropZone(QFrame):
    filesDropped = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumHeight(100)
        self.setStyleSheet("""
            QFrame {
                border: 2px dashed #666;
                border-radius: 8px;
                background-color: #2a2a2a;
            }
            QFrame:hover {
                border-color: #2196F3;
            }
        """)

        layout = QVBoxLayout(self)
        self.label = QLabel("Drop files here", alignment=Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("color: #888;")
        layout.addWidget(self.label)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet("""
                QFrame {
                    border: 2px solid #2196F3;
                    border-radius: 8px;
                    background-color: #2a2a2a;
                }
            """)

    def dragLeaveEvent(self, event):
        self.setStyleSheet("""
            QFrame {
                border: 2px dashed #666;
                border-radius: 8px;
                background-color: #2a2a2a;
            }
        """)

    def dropEvent(self, event: QDropEvent):
        files = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                files.append(path)

        if files:
            self.filesDropped.emit(files)

        self.setStyleSheet("""
            QFrame {
                border: 2px dashed #666;
                border-radius: 8px;
                background-color: #2a2a2a;
            }
        """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ffmpeg_path = None
        self.selected_files = []
        self.conversion_thread = None

        self.init_ui()
        self.setWindowIcon(QIcon("assests/main_logo.ico"))
        self.check_ffmpeg()

    def init_ui(self):
        self.setWindowTitle("Media Converter")
        self.setMinimumSize(600, 450)
        self.resize(700, 550)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e1e;
                color: #ffffff;
                font-family: Segoe UI;
                font-size: 10pt;
            }
            QPushButton {
                background-color: #333;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 6px 12px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #444;
            }
            QPushButton:pressed {
                background-color: #222;
            }
            QPushButton#ConvertButton {
                background-color: #4CAF50;
                border: none;
                color: white;
                font-weight: bold;
            }
            QPushButton#ConvertButton:hover {
                background-color: #45a049;
            }
            QPushButton#ConvertButton:disabled {
                background-color: #333;
                color: #666;
            }
            QComboBox, QLineEdit {
                background-color: #2a2a2a;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 5px;
            }
            QComboBox:hover, QLineEdit:hover {
                border-color: #2196F3;
            }
            QListWidget {
                background-color: #2a2a2a;
                border: 1px solid #444;
                border-radius: 4px;
            }
            QProgressBar {
                border: 1px solid #555;
                border-radius: 4px;
                text-align: center;
                background-color: #2a2a2a;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
            }
            QLabel {
                color: #ccc;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)

        # Conversion type
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Conversion Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(CONVERSION_TYPES.keys())
        self.type_combo.currentTextChanged.connect(self.on_type_changed)
        type_layout.addWidget(self.type_combo)
        type_layout.addStretch()
        layout.addLayout(type_layout)

        # Drop zone
        self.drop_zone = DropZone()
        self.drop_zone.filesDropped.connect(self.add_files)
        layout.addWidget(self.drop_zone)

        # File buttons
        btn_layout = QHBoxLayout()
        self.browse_files_btn = QPushButton("Browse Files")
        self.browse_files_btn.clicked.connect(self.browse_files)
        self.browse_folder_btn = QPushButton("Browse Folder")
        self.browse_folder_btn.clicked.connect(self.browse_folder)
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear_files)
        btn_layout.addWidget(self.browse_files_btn)
        btn_layout.addWidget(self.browse_folder_btn)
        btn_layout.addWidget(self.clear_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # File list
        self.file_list = QListWidget()
        layout.addWidget(self.file_list)

        # Output folder
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("Output Folder:"))
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("Default: 'converted' subfolder")
        output_btn = QPushButton("Browse")
        output_btn.clicked.connect(self.browse_output)
        output_layout.addWidget(self.output_edit)
        output_layout.addWidget(output_btn)
        layout.addLayout(output_layout)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel()
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        # Action buttons
        action_layout = QHBoxLayout()
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.clicked.connect(self.reset_ui)
        action_layout.addWidget(self.reset_btn)
        action_layout.addStretch()
        self.convert_btn = QPushButton("Convert")
        self.convert_btn.setObjectName("ConvertButton")
        self.convert_btn.clicked.connect(self.start_conversion)
        action_layout.addWidget(self.convert_btn)
        layout.addLayout(action_layout)

        # Status bar for FFmpeg indicator
        self.statusBar().setStyleSheet("background-color: #1e1e1e;")
        self.ffmpeg_label = QLabel()
        self.statusBar().addPermanentWidget(self.ffmpeg_label)

        # Menu
        menubar = self.menuBar()
        menubar.setStyleSheet("""
            QMenuBar {
                background-color: #1e1e1e;
            }
            QMenuBar::item:selected {
                background-color: #333;
            }
            QMenu {
                background-color: #2a2a2a;
            }
            QMenu::item:selected {
                background-color: #333;
            }
        """)
        settings_menu = menubar.addMenu("Settings")
        set_ffmpeg_action = QAction("Set FFmpeg Path", self)
        set_ffmpeg_action.triggered.connect(self.set_ffmpeg_path)
        settings_menu.addAction(set_ffmpeg_action)

    def check_ffmpeg(self):
        self.ffmpeg_path = detect_ffmpeg()
        if self.ffmpeg_path:
            self.ffmpeg_label.setText("✓ FFmpeg found")
            self.ffmpeg_label.setStyleSheet("color: #4CAF50;")
        else:
            self.ffmpeg_label.setText("✗ FFmpeg not found")
            self.ffmpeg_label.setStyleSheet("color: #f44336;")
            self.prompt_ffmpeg_path()

    def prompt_ffmpeg_path(self):
        dialog = FFmpegPathDialog(self)
        if dialog.exec() and dialog.path_edit.text():
            path = dialog.path_edit.text()
            if os.path.exists(path):
                save_ffmpeg_path(path)
                self.ffmpeg_path = path
                self.ffmpeg_label.setText("✓ FFmpeg found")
                self.ffmpeg_label.setStyleSheet("color: #4CAF50;")
            else:
                QMessageBox.warning(
                    self, "Error", "File not found. Please select a valid ffmpeg.exe"
                )
                self.prompt_ffmpeg_path()

    def set_ffmpeg_path(self):
        dialog = FFmpegPathDialog(self)
        if dialog.exec() and dialog.path_edit.text():
            path = dialog.path_edit.text()
            if os.path.exists(path):
                save_ffmpeg_path(path)
                self.ffmpeg_path = path
                self.ffmpeg_label.setText("✓ FFmpeg found")
                self.ffmpeg_label.setStyleSheet("color: #4CAF50;")
            else:
                QMessageBox.warning(
                    self, "Error", "File not found. Please select a valid ffmpeg.exe"
                )

    def on_type_changed(self, conversion_type):
        self.filter_files()

    def filter_files(self):
        config = CONVERSION_TYPES[self.type_combo.currentText()]
        input_ext = config["input_ext"]

        filtered = [
            f for f in self.selected_files if f.lower().endswith(input_ext.lower())
        ]
        self.update_file_list(filtered)

    def add_files(self, files):
        self.selected_files.extend(files)
        self.filter_files()

    def browse_files(self):
        conversion_type = self.type_combo.currentText()
        config = CONVERSION_TYPES[conversion_type]
        input_ext = config["input_ext"]

        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Files", "", f"Files (*{input_ext})"
        )
        if files:
            self.add_files(files)

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            conversion_type = self.type_combo.currentText()
            config = CONVERSION_TYPES[conversion_type]
            input_ext = config["input_ext"]

            files = []
            for entry in os.scandir(folder):
                if entry.is_file() and entry.name.lower().endswith(input_ext.lower()):
                    files.append(entry.path)

            if files:
                self.add_files(files)
            else:
                QMessageBox.information(
                    self, "Info", f"No {input_ext} files found in selected folder"
                )

    def clear_files(self):
        self.selected_files = []
        self.file_list.clear()

    def reset_ui(self):
        self.selected_files = []
        self.file_list.clear()
        self.output_edit.clear()
        self.type_combo.setCurrentIndex(0)
        self.progress_bar.setVisible(False)
        self.status_label.setVisible(False)
        self.progress_bar.setValue(0)

    def update_file_list(self, files):
        self.file_list.clear()
        for f in files:
            self.file_list.addItem(os.path.basename(f))

    def browse_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_edit.setText(folder)

    def get_output_dir(self):
        output_path = self.output_edit.text().strip()
        if output_path:
            return output_path

        if self.selected_files:
            first_file = self.selected_files[0]
            base_dir = os.path.dirname(first_file)
            return os.path.join(base_dir, "converted")

        return "converted"

    def start_conversion(self):
        if not self.selected_files:
            QMessageBox.warning(self, "Warning", "No files selected")
            return

        if not self.ffmpeg_path:
            QMessageBox.warning(self, "Warning", "FFmpeg not configured")
            return

        output_dir = self.get_output_dir()
        os.makedirs(output_dir, exist_ok=True)

        conversion_type = self.type_combo.currentText()

        extra_params = {}
        if has_input_fields(conversion_type):
            config = CONVERSION_TYPES[conversion_type]
            dialog = ConversionInputDialog(config["input_fields"], self)
            if not dialog.exec():
                return
            extra_params = dialog.get_values()

        self.convert_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.status_label.setVisible(True)
        self.progress_bar.setValue(0)

        self.conversion_thread = ConversionThread(
            self.selected_files,
            output_dir,
            conversion_type,
            self.ffmpeg_path,
            extra_params,
        )
        self.conversion_thread.progress.connect(self.on_progress)
        self.conversion_thread.finished.connect(self.on_finished)
        self.conversion_thread.start()

    def on_progress(self, value, filename):
        self.progress_bar.setValue(value)
        self.status_label.setText(f"Converting: {filename}")

    def on_finished(self, success, message):
        self.convert_btn.setEnabled(True)
        self.status_label.setText(message)

        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.warning(self, "Completed with Errors", message)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
