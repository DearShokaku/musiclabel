from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QGroupBox, QPushButton, QMessageBox,
    QFileDialog, QScrollArea, QFrame, QSplitter, QCheckBox
)
from PyQt5.QtGui import QPixmap

from .audio_manager import AudioFile
from .utils.constants import TAG_FIELDS, COVER_MAX_DISPLAY_SIZE, IMAGE_EXTENSIONS


class TagEditorWidget(QWidget):
    tag_changed = pyqtSignal(int, str, str)
    cover_changed = pyqtSignal(int)
    save_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_file = None
        self.current_index = -1
        self._ignore_changes = False
        self.init_ui()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(10)
        
        splitter = QSplitter(Qt.Vertical)
        
        tags_group = QGroupBox('标签信息')
        tags_layout = QVBoxLayout(tags_group)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        tags_content = QWidget()
        grid_layout = QGridLayout(tags_content)
        grid_layout.setSpacing(10)
        
        self.tag_edits = {}
        
        for i, (field_name, display_name, _, _) in enumerate(TAG_FIELDS):
            label = QLabel(f'{display_name}:')
            line_edit = QLineEdit()
            line_edit.setObjectName(field_name)
            line_edit.textChanged.connect(lambda text, fn=field_name: self.on_tag_changed(fn, text))
            
            grid_layout.addWidget(label, i, 0)
            grid_layout.addWidget(line_edit, i, 1)
            
            self.tag_edits[field_name] = line_edit
        
        grid_layout.setColumnStretch(1, 1)
        scroll.setWidget(tags_content)
        tags_layout.addWidget(scroll)
        
        splitter.addWidget(tags_group)
        
        cover_group = QGroupBox('封面图片')
        cover_layout = QVBoxLayout(cover_group)
        
        self.cover_label = QLabel()
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setMinimumSize(COVER_MAX_DISPLAY_SIZE, COVER_MAX_DISPLAY_SIZE)
        self.cover_label.setStyleSheet("""
            QLabel {
                background-color: #f0f0f0;
                border: 1px dashed #999999;
            }
        """)
        self.cover_label.setText('无封面')
        
        cover_btn_layout = QHBoxLayout()
        self.add_cover_btn = QPushButton('添加封面')
        self.clear_cover_btn = QPushButton('清除封面')
        self.save_cover_btn = QPushButton('导出封面')
        
        cover_btn_layout.addWidget(self.add_cover_btn)
        cover_btn_layout.addWidget(self.clear_cover_btn)
        cover_btn_layout.addWidget(self.save_cover_btn)
        cover_btn_layout.addStretch()
        
        cover_layout.addWidget(self.cover_label)
        cover_layout.addLayout(cover_btn_layout)
        
        splitter.addWidget(cover_group)
        
        splitter.setSizes([400, 300])
        main_layout.addWidget(splitter)
        
        batch_group = QGroupBox('批量操作')
        batch_layout = QVBoxLayout(batch_group)
        
        batch_btn_layout = QHBoxLayout()
        self.batch_edit_btn = QPushButton('批量编辑')
        self.batch_clear_btn = QPushButton('批量清除标签')
        self.batch_cover_btn = QPushButton('批量设置封面')
        
        batch_btn_layout.addWidget(self.batch_edit_btn)
        batch_btn_layout.addWidget(self.batch_clear_btn)
        batch_btn_layout.addWidget(self.batch_cover_btn)
        batch_btn_layout.addStretch()
        
        batch_layout.addLayout(batch_btn_layout)
        main_layout.addWidget(batch_group)
        
        self.add_cover_btn.clicked.connect(self.on_add_cover)
        self.clear_cover_btn.clicked.connect(self.on_clear_cover)
        self.save_cover_btn.clicked.connect(self.on_save_cover)
        
        self.clear_ui()
    
    def clear_ui(self):
        self._ignore_changes = True
        for line_edit in self.tag_edits.values():
            line_edit.clear()
            line_edit.setEnabled(False)
        self._ignore_changes = False
        
        self.cover_label.clear()
        self.cover_label.setText('无封面')
        
        self.add_cover_btn.setEnabled(False)
        self.clear_cover_btn.setEnabled(False)
        self.save_cover_btn.setEnabled(False)
        
        self.current_file = None
        self.current_index = -1
    
    def load_file(self, audio_file, index=-1):
        if audio_file is None:
            self.clear_ui()
            return
        
        self.current_file = audio_file
        self.current_index = index
        
        self._ignore_changes = True
        
        for field_name, line_edit in self.tag_edits.items():
            value = audio_file.get_tag(field_name, '')
            line_edit.setText(value)
            line_edit.setEnabled(True)
        
        self._ignore_changes = False
        
        self.update_cover_display()
        
        self.add_cover_btn.setEnabled(True)
        self.clear_cover_btn.setEnabled(audio_file.has_cover())
        self.save_cover_btn.setEnabled(audio_file.has_cover())
    
    def update_cover_display(self):
        if self.current_file is None:
            self.cover_label.clear()
            self.cover_label.setText('无封面')
            return
        
        pixmap = self.current_file.get_cover_pixmap(COVER_MAX_DISPLAY_SIZE)
        if pixmap and not pixmap.isNull():
            self.cover_label.setPixmap(pixmap)
            self.clear_cover_btn.setEnabled(True)
            self.save_cover_btn.setEnabled(True)
        else:
            self.cover_label.clear()
            self.cover_label.setText('无封面')
            self.clear_cover_btn.setEnabled(False)
            self.save_cover_btn.setEnabled(False)
    
    def on_tag_changed(self, field_name, text):
        if self._ignore_changes or self.current_file is None:
            return
        
        old_value = self.current_file.get_tag(field_name, '')
        if old_value != text:
            self.current_file.set_tag(field_name, text)
            self.tag_changed.emit(self.current_index, field_name, text)
    
    def on_add_cover(self):
        if self.current_file is None:
            return
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            '选择封面图片',
            '',
            '图片文件 (*.jpg *.jpeg *.png *.bmp *.gif);;所有文件 (*.*)'
        )
        
        if file_path:
            if self.current_file.set_cover_from_file(file_path):
                self.update_cover_display()
                self.cover_changed.emit(self.current_index)
                QMessageBox.information(self, '成功', '封面已设置')
            else:
                QMessageBox.warning(self, '错误', '设置封面失败')
    
    def on_clear_cover(self):
        if self.current_file is None:
            return
        
        if not self.current_file.has_cover():
            return
        
        reply = QMessageBox.question(
            self,
            '确认清除',
            '确定要清除封面图片吗？',
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.current_file.clear_cover()
            self.update_cover_display()
            self.cover_changed.emit(self.current_index)
    
    def on_save_cover(self):
        if self.current_file is None or not self.current_file.has_cover():
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            '保存封面图片',
            f'{self.current_file.get_tag("title", "cover")}.jpg',
            'JPEG图片 (*.jpg);;PNG图片 (*.png)'
        )
        
        if file_path:
            try:
                from PIL import Image
                import io
                
                image = Image.open(io.BytesIO(self.current_file.cover_data))
                image.save(file_path)
                QMessageBox.information(self, '成功', f'封面已保存到:\n{file_path}')
            except Exception as e:
                QMessageBox.warning(self, '错误', f'保存封面失败: {str(e)}')
    
    def apply_to_selected(self, audio_files, field_name, value):
        if not audio_files:
            return
        
        count = 0
        for af in audio_files:
            if af.get_tag(field_name) != value:
                af.set_tag(field_name, value)
                count += 1
        
        return count


class BatchEditDialog(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        grid = QGridLayout()
        
        self.field_combo = None
        self.value_edit = QLineEdit()
        
        grid.addWidget(QLabel('字段:'), 0, 0)
        grid.addWidget(QLabel('值:'), 1, 0)
        grid.addWidget(self.value_edit, 1, 1)
        
        layout.addLayout(grid)
        
        btn_layout = QHBoxLayout()
        self.apply_btn = QPushButton('应用')
        self.cancel_btn = QPushButton('取消')
        btn_layout.addWidget(self.apply_btn)
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
