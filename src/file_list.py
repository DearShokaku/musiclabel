import os
from pathlib import Path
from PyQt5.QtCore import Qt, QAbstractTableModel, QModelIndex, pyqtSignal, QTimer
from PyQt5.QtWidgets import (
    QTableView, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QHeaderView, QAbstractItemView,
    QMenu, QAction, QFileDialog, QMessageBox, QProgressDialog
)
from PyQt5.QtGui import QDropEvent, QDragEnterEvent, QDragMoveEvent

from .audio_manager import (
    AudioManager, ImportWorkerThread
)
from .utils.helpers import is_supported_audio


class FileListModel(QAbstractTableModel):
    FILE_MODIFIED = Qt.UserRole + 1
    
    COLUMNS = [
        ('文件名', 'file_name'),
        ('曲名', 'title'),
        ('歌手', 'artist'),
        ('专辑', 'album'),
        ('时长', 'duration'),
        ('格式', 'file_type'),
    ]
    
    def __init__(self, audio_manager, parent=None):
        super().__init__(parent)
        self.audio_manager = audio_manager
    
    def rowCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return self.audio_manager.file_count()
    
    def columnCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.COLUMNS)
    
    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        
        row = index.row()
        col = index.column()
        
        audio_file = self.audio_manager.get_file(row)
        if not audio_file:
            return None
        
        if role == Qt.DisplayRole:
            field_name = self.COLUMNS[col][1]
            
            if field_name == 'file_name':
                return audio_file.file_name
            elif field_name == 'duration':
                return audio_file.get_formatted_duration()
            elif field_name == 'file_type':
                return audio_file.file_type.upper()
            else:
                return audio_file.get_tag(field_name, '')
        
        elif role == Qt.ForegroundRole:
            if audio_file.modified:
                from PyQt5.QtGui import QColor
                return QColor(Qt.blue)
        
        elif role == Qt.FontRole:
            if audio_file.modified:
                from PyQt5.QtGui import QFont
                font = QFont()
                font.setBold(True)
                return font
        
        elif role == Qt.ToolTipRole:
            return audio_file.file_path
        
        elif role == self.FILE_MODIFIED:
            return audio_file.modified
        
        return None
    
    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if 0 <= section < len(self.COLUMNS):
                return self.COLUMNS[section][0]
        return None
    
    def flags(self, index):
        if not index.isValid():
            return Qt.ItemIsEnabled
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable
    
    def refresh(self):
        self.beginResetModel()
        self.endResetModel()
    
    def update_row(self, row):
        if 0 <= row < self.rowCount():
            index_left = self.index(row, 0)
            index_right = self.index(row, self.columnCount() - 1)
            self.dataChanged.emit(index_left, index_right)
    
    def begin_add_rows(self, count):
        first = self.rowCount()
        last = first + count - 1
        self.beginInsertRows(QModelIndex(), first, last)
    
    def end_add_rows(self):
        self.endInsertRows()


class FileListView(QTableView):
    files_dropped = pyqtSignal(list)
    selection_changed = pyqtSignal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(False)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setDefaultSectionSize(24)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dragMoveEvent(self, event: QDragMoveEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        file_paths = []
        for url in urls:
            file_path = url.toLocalFile()
            file_paths.append(file_path)
        
        if file_paths:
            self.files_dropped.emit(file_paths)
            event.acceptProposedAction()
    
    def selectionChanged(self, selected, deselected):
        super().selectionChanged(selected, deselected)
        rows = self.get_selected_rows()
        self.selection_changed.emit(rows)
    
    def get_selected_rows(self):
        selected = self.selectionModel().selectedRows()
        return sorted([index.row() for index in selected])
    
    def get_selected_count(self):
        return len(self.selectionModel().selectedRows())


class FileListWidget(QWidget):
    load_started = pyqtSignal()
    load_finished = pyqtSignal(int, int)
    load_progress = pyqtSignal(int, int, str)
    
    def __init__(self, audio_manager, parent=None):
        super().__init__(parent)
        self.audio_manager = audio_manager
        self._loader_thread = None
        self._scanner_thread = None
        self._progress_dialog = None
        self._is_loading = False
        
        self.init_ui()
        self.setup_model()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        toolbar = QHBoxLayout()
        toolbar.setSpacing(5)
        
        self.add_files_btn = QPushButton('添加文件')
        self.add_folder_btn = QPushButton('添加文件夹')
        self.remove_selected_btn = QPushButton('移除选中')
        self.clear_all_btn = QPushButton('清空列表')
        
        toolbar.addWidget(self.add_files_btn)
        toolbar.addWidget(self.add_folder_btn)
        toolbar.addWidget(self.remove_selected_btn)
        toolbar.addWidget(self.clear_all_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        self.file_view = FileListView()
        layout.addWidget(self.file_view)
        
        status_layout = QHBoxLayout()
        self.status_label = QLabel('就绪')
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        layout.addLayout(status_layout)
        
        self.add_files_btn.clicked.connect(self.on_add_files)
        self.add_folder_btn.clicked.connect(self.on_add_folder)
        self.remove_selected_btn.clicked.connect(self.on_remove_selected)
        self.clear_all_btn.clicked.connect(self.on_clear_all)
    
    def setup_model(self):
        self.model = FileListModel(self.audio_manager)
        self.file_view.setModel(self.model)
        
        header = self.file_view.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Interactive)
        header.setSectionResizeMode(1, QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.Interactive)
        header.setSectionResizeMode(3, QHeaderView.Interactive)
        header.setSectionResizeMode(4, QHeaderView.Fixed)
        header.setSectionResizeMode(5, QHeaderView.Fixed)
        
        self.file_view.setColumnWidth(0, 200)
        self.file_view.setColumnWidth(1, 150)
        self.file_view.setColumnWidth(2, 120)
        self.file_view.setColumnWidth(3, 120)
        self.file_view.setColumnWidth(4, 60)
        self.file_view.setColumnWidth(5, 50)
    
    def set_loading(self, loading):
        self._is_loading = loading
        self.add_files_btn.setEnabled(not loading)
        self.add_folder_btn.setEnabled(not loading)
        self.remove_selected_btn.setEnabled(not loading)
        self.clear_all_btn.setEnabled(not loading)
    
    def create_progress_dialog(self, title, label_text):
        self._progress_dialog = QProgressDialog(self)
        self._progress_dialog.setWindowTitle(title)
        self._progress_dialog.setLabelText(label_text)
        self._progress_dialog.setCancelButtonText('取消')
        self._progress_dialog.setMinimum(0)
        self._progress_dialog.setWindowModality(Qt.WindowModal)
        self._progress_dialog.setMinimumDuration(500)
        return self._progress_dialog
    
    def on_add_files(self):
        if self._is_loading:
            return
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            '选择音频文件',
            '',
            '音频文件 (*.mp3 *.flac);;MP3文件 (*.mp3);;FLAC文件 (*.flac);;所有文件 (*.*)'
        )
        if file_paths:
            self.load_files_async(file_paths)
    
    def on_add_folder(self):
        if self._is_loading:
            return
        
        folder_path = QFileDialog.getExistingDirectory(self, '选择文件夹')
        if folder_path:
            self.load_directory_async(folder_path, recursive=True)
    
    def on_remove_selected(self):
        selected_rows = self.file_view.get_selected_rows()
        if not selected_rows:
            QMessageBox.information(self, '提示', '请先选择要移除的文件')
            return
        
        count = len(selected_rows)
        reply = QMessageBox.question(
            self,
            '确认移除',
            f'确定要移除选中的 {count} 个文件吗？\n（不会删除源文件）',
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.audio_manager.remove_files(selected_rows)
            self.refresh()
    
    def on_clear_all(self):
        if self.audio_manager.file_count() == 0:
            return
        
        if self.audio_manager.has_modified_files():
            reply = QMessageBox.question(
                self,
                '未保存的更改',
                '有未保存的更改，确定要清空列表吗？',
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
        
        self.audio_manager.clear()
        self.refresh()
    
    def _get_existing_file_paths(self):
        return set(af.file_path for af in self.audio_manager.files)
    
    def _start_import_worker(self, input_paths, recursive=True):
        existing_paths = self._get_existing_file_paths()
        
        self._loader_thread = ImportWorkerThread(
            input_paths,
            existing_file_paths=existing_paths,
            recursive=recursive,
            load_cover_lazy=True
        )
        
        progress = self.create_progress_dialog('导入文件', '准备导入...')
        progress.setMaximum(0)
        
        self._loader_thread.signals.started.connect(
            lambda msg: self.on_import_started(msg, progress)
        )
        self._loader_thread.signals.scanning.connect(
            lambda path: self.on_import_scanning(path, progress)
        )
        self._loader_thread.signals.preparing.connect(
            lambda msg: self.on_import_preparing(msg, progress)
        )
        self._loader_thread.signals.loading.connect(
            lambda current, total, name: self.on_import_loading(current, total, name, progress)
        )
        self._loader_thread.signals.finished.connect(
            lambda success, failed, files: self.on_import_finished(success, failed, files, progress)
        )
        self._loader_thread.signals.skipped.connect(
            lambda count, reason: self.on_import_skipped(count, reason, progress)
        )
        self._loader_thread.signals.error.connect(
            lambda error: self.on_import_error(error, progress)
        )
        self._loader_thread.signals.cancelled.connect(
            self.on_import_cancelled
        )
        
        progress.canceled.connect(self._cancel_import_worker)
        
        self.set_loading(True)
        self.load_started.emit()
        self._loader_thread.start()
    
    def _cancel_import_worker(self):
        if self._loader_thread and self._loader_thread.isRunning():
            self._loader_thread.cancel()
    
    def load_files_async(self, file_paths):
        if self._is_loading:
            QMessageBox.information(self, '提示', '正在加载中，请稍候...')
            return
        
        if not file_paths:
            return
        
        self._start_import_worker(file_paths, recursive=True)
    
    def load_directory_async(self, directory, recursive=True):
        if self._is_loading:
            QMessageBox.information(self, '提示', '正在加载中，请稍候...')
            return
        
        if not directory:
            return
        
        self._start_import_worker([directory], recursive=recursive)
    
    def on_import_started(self, message, progress):
        progress.setLabelText(message)
    
    def on_import_scanning(self, path, progress):
        display_path = path
        if len(display_path) > 50:
            display_path = '...' + display_path[-47:]
        progress.setLabelText(f'扫描: {display_path}')
    
    def on_import_preparing(self, message, progress):
        progress.setLabelText(message)
    
    def on_import_loading(self, current, total, filename, progress):
        if progress.maximum() != total:
            progress.setMaximum(total)
        progress.setValue(current)
        progress.setLabelText(f'加载: {filename} ({current}/{total})')
        self.load_progress.emit(current, total, filename)
    
    def on_import_finished(self, success, failed, loaded_files, progress):
        progress.close()
        self.set_loading(False)
        
        added_count = 0
        if loaded_files:
            self.model.begin_add_rows(len(loaded_files))
            added = self.audio_manager.add_loaded_files(loaded_files)
            added_count = len(added)
            self.model.end_add_rows()
        
        self.update_status()
        self.load_finished.emit(success, failed)
        
        if success == 0 and failed == 0:
            QMessageBox.information(self, '提示', '没有找到新的音频文件')
        else:
            if failed > 0:
                QMessageBox.warning(
                    self,
                    '导入完成',
                    f'成功导入 {success} 个文件\n{failed} 个文件加载失败'
                )
            else:
                QMessageBox.information(
                    self,
                    '导入完成',
                    f'成功导入 {success} 个文件'
                )
    
    def on_import_skipped(self, count, reason, progress):
        pass
    
    def on_import_error(self, error, progress):
        progress.close()
        self.set_loading(False)
        QMessageBox.critical(self, '导入错误', f'导入文件时出错: {error}')
    
    def on_import_cancelled(self):
        if self._progress_dialog:
            self._progress_dialog.close()
        self.set_loading(False)
        self.update_status()
        QMessageBox.information(self, '已取消', '文件导入已取消')
    
    def add_files(self, file_paths):
        self.load_files_async(file_paths)
        return None
    
    def add_folder(self, folder_path):
        self.load_directory_async(folder_path, recursive=True)
        return None
    
    def refresh(self):
        self.model.refresh()
        self.update_status()
    
    def update_row(self, row):
        self.model.update_row(row)
    
    def update_status(self):
        count = self.audio_manager.file_count()
        modified = self.audio_manager.get_modified_count()
        if self._is_loading:
            self.status_label.setText('正在加载...')
        elif modified > 0:
            self.status_label.setText(f'已加载 {count} 个文件，{modified} 个已修改')
        else:
            self.status_label.setText(f'已加载 {count} 个文件')
    
    def get_selected_rows(self):
        return self.file_view.get_selected_rows()
    
    def get_selected_files(self):
        rows = self.get_selected_rows()
        return self.audio_manager.get_files(rows)
    
    def is_loading(self):
        return self._is_loading
