from PyQt5.QtCore import Qt, QAbstractTableModel, QModelIndex, pyqtSignal
from PyQt5.QtWidgets import (
    QTableView, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QHeaderView, QAbstractItemView,
    QMenu, QAction, QFileDialog, QMessageBox
)
from PyQt5.QtGui import QDropEvent, QDragEnterEvent, QDragMoveEvent

from .audio_manager import AudioManager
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
    def __init__(self, audio_manager, parent=None):
        super().__init__(parent)
        self.audio_manager = audio_manager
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
    
    def on_add_files(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            '选择音频文件',
            '',
            '音频文件 (*.mp3 *.flac);;MP3文件 (*.mp3);;FLAC文件 (*.flac);;所有文件 (*.*)'
        )
        if file_paths:
            self.add_files(file_paths)
    
    def on_add_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, '选择文件夹')
        if folder_path:
            self.add_folder(folder_path)
    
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
    
    def add_files(self, file_paths):
        import os
        from pathlib import Path
        
        valid_files = []
        for path in file_paths:
            path_obj = Path(path)
            if path_obj.is_file():
                valid_files.append(str(path_obj))
            elif path_obj.is_dir():
                valid_files.extend(self._scan_directory(path_obj))
        
        if valid_files:
            added = self.audio_manager.load_files(valid_files)
            self.refresh()
            self.update_status()
            return len(added)
        return 0
    
    def add_folder(self, folder_path):
        added = self.audio_manager.load_directory(folder_path, recursive=True)
        self.refresh()
        self.update_status()
        return len(added)
    
    def _scan_directory(self, path_obj):
        files = []
        for item in path_obj.iterdir():
            if item.is_file() and is_supported_audio(item):
                files.append(str(item))
        return files
    
    def refresh(self):
        self.model.refresh()
    
    def update_row(self, row):
        self.model.update_row(row)
    
    def update_status(self):
        count = self.audio_manager.file_count()
        modified = self.audio_manager.get_modified_count()
        if modified > 0:
            self.status_label.setText(f'已加载 {count} 个文件，{modified} 个已修改')
        else:
            self.status_label.setText(f'已加载 {count} 个文件')
    
    def get_selected_rows(self):
        return self.file_view.get_selected_rows()
    
    def get_selected_files(self):
        rows = self.get_selected_rows()
        return self.audio_manager.get_files(rows)
