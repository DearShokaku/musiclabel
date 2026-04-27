from PyQt5.QtCore import Qt, QSize
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QMenuBar, QMenu, QToolBar, QStatusBar, QMessageBox,
    QAction, QFileDialog, QProgressDialog, QLabel
)
from PyQt5.QtGui import QIcon, QKeySequence

from .audio_manager import AudioManager
from .file_list import FileListWidget
from .tag_editor import TagEditorWidget
from .regex_dialog import RegexDialog, BatchTagEditDialog
from .utils.constants import WINDOW_TITLE, WINDOW_SIZE, MIN_WINDOW_SIZE


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.audio_manager = AudioManager()
        self._current_selection = []
        
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*WINDOW_SIZE)
        self.setMinimumSize(*MIN_WINDOW_SIZE)
        
        self.init_ui()
        self.connect_signals()
        
        self.update_status()
    
    def init_ui(self):
        self.create_menubar()
        self.create_toolbar()
        self.create_central_widget()
        self.create_statusbar()
    
    def create_menubar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu('文件(&F)')
        
        add_files_action = QAction('添加文件(&F)', self)
        add_files_action.setShortcut(QKeySequence.Open)
        add_files_action.triggered.connect(self.on_add_files)
        file_menu.addAction(add_files_action)
        
        add_folder_action = QAction('添加文件夹(&D)', self)
        add_folder_action.setShortcut('Ctrl+Shift+O')
        add_folder_action.triggered.connect(self.on_add_folder)
        file_menu.addAction(add_folder_action)
        
        file_menu.addSeparator()
        
        save_action = QAction('保存选中(&S)', self)
        save_action.setShortcut(QKeySequence.Save)
        save_action.triggered.connect(self.on_save_selected)
        file_menu.addAction(save_action)
        
        save_all_action = QAction('保存全部(&A)', self)
        save_all_action.setShortcut('Ctrl+Shift+S')
        save_all_action.triggered.connect(self.on_save_all)
        file_menu.addAction(save_all_action)
        
        file_menu.addSeparator()
        
        clear_action = QAction('清空列表(&L)', self)
        clear_action.triggered.connect(self.on_clear_list)
        file_menu.addAction(clear_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('退出(&X)', self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        edit_menu = menubar.addMenu('编辑(&E)')
        
        remove_action = QAction('移除选中(&R)', self)
        remove_action.setShortcut(QKeySequence.Delete)
        remove_action.triggered.connect(self.on_remove_selected)
        edit_menu.addAction(remove_action)
        
        edit_menu.addSeparator()
        
        batch_edit_action = QAction('批量编辑标签(&B)', self)
        batch_edit_action.setShortcut('Ctrl+B')
        batch_edit_action.triggered.connect(self.on_batch_edit)
        edit_menu.addAction(batch_edit_action)
        
        batch_clear_action = QAction('批量清除标签(&C)', self)
        batch_clear_action.triggered.connect(self.on_batch_clear)
        edit_menu.addAction(batch_clear_action)
        
        tools_menu = menubar.addMenu('工具(&T)')
        
        regex_action = QAction('正则表达式提取(&R)', self)
        regex_action.setShortcut('Ctrl+R')
        regex_action.triggered.connect(self.on_regex_tool)
        tools_menu.addAction(regex_action)
        
        tools_menu.addSeparator()
        
        batch_cover_action = QAction('批量设置封面(&I)', self)
        batch_cover_action.triggered.connect(self.on_batch_cover)
        tools_menu.addAction(batch_cover_action)
        
        batch_clear_cover_action = QAction('批量清除封面(&V)', self)
        batch_clear_cover_action.triggered.connect(self.on_batch_clear_cover)
        tools_menu.addAction(batch_clear_cover_action)
        
        help_menu = menubar.addMenu('帮助(&H)')
        
        about_action = QAction('关于(&A)', self)
        about_action.triggered.connect(self.on_about)
        help_menu.addAction(about_action)
    
    def create_toolbar(self):
        toolbar = self.addToolBar('主要工具')
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        
        add_files_action = QAction('添加文件', self)
        add_files_action.triggered.connect(self.on_add_files)
        toolbar.addAction(add_files_action)
        
        add_folder_action = QAction('添加文件夹', self)
        add_folder_action.triggered.connect(self.on_add_folder)
        toolbar.addAction(add_folder_action)
        
        toolbar.addSeparator()
        
        save_action = QAction('保存', self)
        save_action.triggered.connect(self.on_save_selected)
        toolbar.addAction(save_action)
        
        save_all_action = QAction('保存全部', self)
        save_all_action.triggered.connect(self.on_save_all)
        toolbar.addAction(save_all_action)
        
        toolbar.addSeparator()
        
        regex_action = QAction('正则提取', self)
        regex_action.triggered.connect(self.on_regex_tool)
        toolbar.addAction(regex_action)
        
        batch_edit_action = QAction('批量编辑', self)
        batch_edit_action.triggered.connect(self.on_batch_edit)
        toolbar.addAction(batch_edit_action)
    
    def create_central_widget(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        splitter = QSplitter(Qt.Horizontal)
        
        self.file_list_widget = FileListWidget(self.audio_manager)
        splitter.addWidget(self.file_list_widget)
        
        self.tag_editor_widget = TagEditorWidget()
        splitter.addWidget(self.tag_editor_widget)
        
        splitter.setSizes([600, 400])
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        
        layout.addWidget(splitter)
    
    def create_statusbar(self):
        self.statusbar = self.statusBar()
        
        self.file_count_label = QLabel('已加载 0 个文件')
        self.statusbar.addWidget(self.file_count_label)
        
        self.statusbar.addPermanentWidget(QLabel('就绪'))
    
    def connect_signals(self):
        self.file_list_widget.file_view.files_dropped.connect(self.on_files_dropped)
        self.file_list_widget.file_view.selection_changed.connect(self.on_selection_changed)
        
        self.tag_editor_widget.tag_changed.connect(self.on_tag_changed)
        self.tag_editor_widget.cover_changed.connect(self.on_cover_changed)
        
        self.tag_editor_widget.batch_edit_btn.clicked.connect(self.on_batch_edit)
        self.tag_editor_widget.batch_clear_btn.clicked.connect(self.on_batch_clear)
        self.tag_editor_widget.batch_cover_btn.clicked.connect(self.on_batch_cover)
    
    def on_files_dropped(self, file_paths):
        if self.file_list_widget.is_loading():
            QMessageBox.information(self, '提示', '正在加载中，请稍候...')
            return
        
        import os
        from pathlib import Path
        
        valid_paths = []
        for path in file_paths:
            p = Path(path)
            if p.exists():
                valid_paths.append(str(p))
        
        if valid_paths:
            self.file_list_widget.add_files(valid_paths)
            self.update_status()
    
    def on_selection_changed(self, selected_rows):
        old_selection = self._current_selection
        self._current_selection = selected_rows
        
        if len(selected_rows) == 1:
            audio_file = self.audio_manager.get_file(selected_rows[0])
            self.tag_editor_widget.load_file(audio_file, selected_rows[0])
        elif len(selected_rows) > 1:
            self.tag_editor_widget.clear_ui()
            self.tag_editor_widget.cover_label.setText(f'已选择 {len(selected_rows)} 个文件\n使用批量操作功能')
        else:
            self.tag_editor_widget.clear_ui()
        
        if hasattr(self.audio_manager, 'release_unused_covers'):
            self.audio_manager.release_unused_covers(selected_rows)
        
        self.update_status()
    
    def on_tag_changed(self, index, field_name, value):
        if index >= 0:
            self.file_list_widget.update_row(index)
            self.file_list_widget.update_status()
            self.update_status()
    
    def on_cover_changed(self, index):
        if index >= 0:
            self.file_list_widget.update_row(index)
            self.file_list_widget.update_status()
            self.update_status()
    
    def on_add_files(self):
        self.file_list_widget.on_add_files()
        self.update_status()
    
    def on_add_folder(self):
        self.file_list_widget.on_add_folder()
        self.update_status()
    
    def on_save_selected(self):
        selected = self._current_selection
        if not selected:
            QMessageBox.information(self, '提示', '请先选择要保存的文件')
            return
        
        modified = [i for i in selected if self.audio_manager.get_file(i).modified]
        if not modified:
            QMessageBox.information(self, '提示', '选中的文件没有未保存的更改')
            return
        
        count = self.audio_manager.save_files(modified)
        
        for i in modified:
            self.file_list_widget.update_row(i)
        
        self.file_list_widget.update_status()
        self.update_status()
        
        QMessageBox.information(self, '完成', f'成功保存 {count} 个文件')
    
    def on_save_all(self):
        if not self.audio_manager.has_modified_files():
            QMessageBox.information(self, '提示', '没有未保存的更改')
            return
        
        modified_count = self.audio_manager.get_modified_count()
        
        count = self.audio_manager.save_files()
        
        for i in range(self.audio_manager.file_count()):
            self.file_list_widget.update_row(i)
        
        self.file_list_widget.update_status()
        self.update_status()
        
        QMessageBox.information(self, '完成', f'成功保存 {count} 个文件')
    
    def on_clear_list(self):
        self.file_list_widget.on_clear_all()
        self.tag_editor_widget.clear_ui()
        self._current_selection = []
        self.update_status()
    
    def on_remove_selected(self):
        self.file_list_widget.on_remove_selected()
        self.update_status()
    
    def on_batch_edit(self):
        selected = self._current_selection
        if not selected:
            QMessageBox.information(self, '提示', '请先选择要编辑的文件')
            return
        
        audio_files = self.audio_manager.get_files(selected)
        
        dialog = BatchTagEditDialog(audio_files, self)
        if dialog.exec_() == QDialog.Accepted:
            field_name = dialog.get_field_name()
            value = dialog.get_value()
            
            count = 0
            for af in audio_files:
                old_value = af.get_tag(field_name, '')
                if old_value != value:
                    af.set_tag(field_name, value)
                    count += 1
            
            for i in selected:
                self.file_list_widget.update_row(i)
            
            self.file_list_widget.update_status()
            self.update_status()
            
            if count > 0:
                QMessageBox.information(self, '完成', f'成功更新 {count} 个文件')
            else:
                QMessageBox.information(self, '完成', '没有文件需要更新')
    
    def on_batch_clear(self):
        selected = self._current_selection
        if not selected:
            QMessageBox.information(self, '提示', '请先选择要清除的文件')
            return
        
        reply = QMessageBox.question(
            self,
            '确认清除',
            f'确定要清除选中的 {len(selected)} 个文件的所有标签和封面吗？\n此操作可以通过不保存来撤销。',
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.audio_manager.batch_clear_tags(selected)
            
            for i in selected:
                self.file_list_widget.update_row(i)
            
            self.file_list_widget.update_status()
            self.update_status()
            
            if len(selected) == 1:
                audio_file = self.audio_manager.get_file(selected[0])
                self.tag_editor_widget.load_file(audio_file, selected[0])
            
            QMessageBox.information(self, '完成', f'已清除 {len(selected)} 个文件的标签')
    
    def on_batch_cover(self):
        selected = self._current_selection
        if not selected:
            QMessageBox.information(self, '提示', '请先选择要设置封面的文件')
            return
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            '选择封面图片',
            '',
            '图片文件 (*.jpg *.jpeg *.png *.bmp *.gif);;所有文件 (*.*)'
        )
        
        if file_path:
            count = self.audio_manager.batch_set_cover(file_path, selected)
            
            for i in selected:
                self.file_list_widget.update_row(i)
            
            self.file_list_widget.update_status()
            self.update_status()
            
            QMessageBox.information(self, '完成', f'成功设置 {count} 个文件的封面')
    
    def on_batch_clear_cover(self):
        selected = self._current_selection
        if not selected:
            QMessageBox.information(self, '提示', '请先选择要清除封面的文件')
            return
        
        reply = QMessageBox.question(
            self,
            '确认清除',
            f'确定要清除选中的 {len(selected)} 个文件的封面吗？',
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.audio_manager.batch_clear_cover(selected)
            
            for i in selected:
                self.file_list_widget.update_row(i)
            
            self.file_list_widget.update_status()
            self.update_status()
            
            if len(selected) == 1:
                audio_file = self.audio_manager.get_file(selected[0])
                self.tag_editor_widget.load_file(audio_file, selected[0])
            
            QMessageBox.information(self, '完成', f'已清除 {len(selected)} 个文件的封面')
    
    def on_regex_tool(self):
        selected = self._current_selection
        if not selected:
            if self.audio_manager.file_count() == 0:
                QMessageBox.information(self, '提示', '请先添加音频文件')
                return
            else:
                reply = QMessageBox.question(
                    self,
                    '应用范围',
                    '没有选择文件，是否应用到所有文件？',
                    QMessageBox.Yes | QMessageBox.No
                )
                if reply == QMessageBox.No:
                    return
                selected = list(range(self.audio_manager.file_count()))
        
        audio_files = self.audio_manager.get_files(selected)
        
        dialog = RegexDialog(audio_files, self)
        if dialog.exec_() == RegexDialog.Accepted:
            for i in selected:
                self.file_list_widget.update_row(i)
            
            self.file_list_widget.update_status()
            self.update_status()
            
            if len(selected) == 1:
                audio_file = self.audio_manager.get_file(selected[0])
                self.tag_editor_widget.load_file(audio_file, selected[0])
    
    def on_about(self):
        QMessageBox.about(
            self,
            '关于 音乐标签批量修改工具',
            '''<h3>音乐标签批量修改工具</h3>
            <p>版本: 1.0.0</p>
            <p>一个功能强大的本地音乐标签批量修改工具</p>
            <p><b>支持格式:</b> MP3, FLAC</p>
            <p><b>核心功能:</b></p>
            <ul>
                <li>读取和编辑ID3标签</li>
                <li>封面图片管理</li>
                <li>正则表达式智能提取</li>
                <li>批量操作功能</li>
                <li>拖拽导入文件</li>
            </ul>
            <p><b>技术栈:</b> Python + PyQt5 + mutagen</p>
            '''
        )
    
    def update_status(self):
        count = self.audio_manager.file_count()
        modified = self.audio_manager.get_modified_count()
        selected = len(self._current_selection)
        
        if modified > 0:
            self.file_count_label.setText(f'已加载 {count} 个文件，{modified} 个已修改，已选择 {selected} 个')
        else:
            self.file_count_label.setText(f'已加载 {count} 个文件，已选择 {selected} 个')
    
    def closeEvent(self, event):
        if self.audio_manager.has_modified_files():
            modified_count = self.audio_manager.get_modified_count()
            reply = QMessageBox.question(
                self,
                '未保存的更改',
                f'有 {modified_count} 个文件的更改未保存，确定要退出吗？',
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
            )
            
            if reply == QMessageBox.Save:
                self.on_save_all()
                event.accept()
            elif reply == QMessageBox.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


from PyQt5.QtWidgets import QDialog
