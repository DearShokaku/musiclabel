from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QPushButton, QTextEdit,
    QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QCheckBox, QMessageBox, QSplitter, QFrame
)

from .regex_tool import RegexTool
from .utils.constants import PRESET_REGEX_PATTERNS, TAG_FIELDS


class RegexDialog(QDialog):
    applied = pyqtSignal(list)
    
    def __init__(self, audio_files, parent=None):
        super().__init__(parent)
        self.audio_files = audio_files
        self.regex_tool = RegexTool()
        self.preview_results = []
        
        self.setWindowTitle('正则表达式提取工具')
        self.setMinimumSize(700, 600)
        self.resize(800, 650)
        
        self.init_ui()
        self.load_presets()
    
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        
        preset_group = QGroupBox('预设模式')
        preset_layout = QHBoxLayout(preset_group)
        
        preset_layout.addWidget(QLabel('选择预设:'))
        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(400)
        self.preset_combo.currentIndexChanged.connect(self.on_preset_selected)
        preset_layout.addWidget(self.preset_combo)
        preset_layout.addStretch()
        
        main_layout.addWidget(preset_group)
        
        pattern_group = QGroupBox('正则表达式')
        pattern_layout = QVBoxLayout(pattern_group)
        
        help_label = QLabel(
            '使用命名组语法: <b>(?P&lt;字段名&gt;正则)</b><br>'
            '支持的字段: title(曲名), artist(歌手), album(专辑), track(曲目), year(年份), genre(流派)<br>'
            '示例: <span style="font-family: monospace;">^(?P&lt;artist&gt;.*?) - (?P&lt;title&gt;.*)$</span>'
        )
        help_label.setStyleSheet('color: #666666; font-size: 11px;')
        pattern_layout.addWidget(help_label)
        
        self.pattern_edit = QLineEdit()
        self.pattern_edit.setPlaceholderText('输入正则表达式...')
        self.pattern_edit.textChanged.connect(self.on_pattern_changed)
        pattern_layout.addWidget(self.pattern_edit)
        
        test_layout = QHBoxLayout()
        test_layout.addWidget(QLabel('测试文件名:'))
        self.test_filename_edit = QLineEdit()
        self.test_filename_edit.setPlaceholderText('例如: 周杰伦 - 晴天.mp3')
        self.test_filename_edit.setText('周杰伦 - 晴天.mp3')
        self.test_filename_edit.textChanged.connect(self.run_test)
        test_layout.addWidget(self.test_filename_edit)
        
        self.test_btn = QPushButton('测试')
        self.test_btn.clicked.connect(self.run_test)
        test_layout.addWidget(self.test_btn)
        
        pattern_layout.addLayout(test_layout)
        
        self.test_result_label = QLabel('')
        self.test_result_label.setStyleSheet('font-family: monospace; padding: 5px;')
        pattern_layout.addWidget(self.test_result_label)
        
        main_layout.addWidget(pattern_group)
        
        preview_group = QGroupBox('预览')
        preview_layout = QVBoxLayout(preview_group)
        
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(4)
        self.preview_table.setHorizontalHeaderLabels(['文件名', '提取曲名', '提取歌手', '提取专辑'])
        self.preview_table.horizontalHeader().setStretchLastSection(True)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.preview_table.setColumnWidth(0, 250)
        self.preview_table.setColumnWidth(1, 150)
        self.preview_table.setColumnWidth(2, 120)
        self.preview_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.preview_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.preview_table.setAlternatingRowColors(True)
        
        preview_layout.addWidget(self.preview_table)
        
        main_layout.addWidget(preview_group)
        
        btn_layout = QHBoxLayout()
        
        self.apply_to_selected_check = QCheckBox('仅应用到预览表中勾选的行')
        self.apply_to_selected_check.setChecked(False)
        btn_layout.addWidget(self.apply_to_selected_check)
        
        btn_layout.addStretch()
        
        self.preview_btn = QPushButton('预览应用')
        self.preview_btn.clicked.connect(self.run_preview)
        
        self.apply_btn = QPushButton('应用')
        self.apply_btn.clicked.connect(self.on_apply)
        
        self.cancel_btn = QPushButton('取消')
        self.cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.preview_btn)
        btn_layout.addWidget(self.apply_btn)
        btn_layout.addWidget(self.cancel_btn)
        
        main_layout.addLayout(btn_layout)
    
    def load_presets(self):
        self.preset_combo.clear()
        self.preset_combo.addItem('自定义...', '')
        
        for pattern, name, example in PRESET_REGEX_PATTERNS:
            display_text = f'{name} ({example})'
            self.preset_combo.addItem(display_text, pattern)
    
    def on_preset_selected(self, index):
        pattern = self.preset_combo.currentData()
        if pattern:
            self.pattern_edit.setText(pattern)
    
    def on_pattern_changed(self, text):
        if text and self.preset_combo.currentIndex() != 0:
            for i in range(1, self.preset_combo.count()):
                if self.preset_combo.itemData(i) == text:
                    self.preset_combo.setCurrentIndex(i)
                    return
            self.preset_combo.setCurrentIndex(0)
        
        self.run_test()
    
    def run_test(self):
        pattern = self.pattern_edit.text().strip()
        filename = self.test_filename_edit.text().strip()
        
        if not pattern or not filename:
            self.test_result_label.setText('')
            self.test_result_label.setStyleSheet('')
            return
        
        result = self.regex_tool.test_pattern(pattern, filename)
        
        if result['success']:
            matches = result['matches']
            if matches:
                text = '✅ 匹配成功！<br>'
                for field, value in matches.items():
                    text += f'&nbsp;&nbsp;<b>{field}:</b> {value}<br>'
            else:
                text = '✅ 匹配成功！（无命名字段）'
            self.test_result_label.setText(text)
            self.test_result_label.setStyleSheet(
                'font-family: monospace; padding: 5px; background-color: #e8f5e9; color: #2e7d32;'
            )
        else:
            message = result.get('message', '匹配失败')
            self.test_result_label.setText(f'❌ {message}')
            self.test_result_label.setStyleSheet(
                'font-family: monospace; padding: 5px; background-color: #ffebee; color: #c62828;'
            )
    
    def run_preview(self):
        pattern = self.pattern_edit.text().strip()
        if not pattern:
            QMessageBox.warning(self, '提示', '请输入正则表达式')
            return
        
        is_valid, error = self.regex_tool.test_pattern(pattern, 'test.mp3')
        if error and '正则表达式错误' in error:
            QMessageBox.warning(self, '正则表达式错误', error)
            return
        
        self.preview_results = self.regex_tool.test_pattern_on_files(pattern, self.audio_files)
        
        self.preview_table.setRowCount(len(self.preview_results))
        
        success_count = 0
        for row, item in enumerate(self.preview_results):
            result = item['result']
            filename = item['filename']
            
            filename_item = QTableWidgetItem(filename)
            self.preview_table.setItem(row, 0, filename_item)
            
            if result['success'] and result['matches']:
                matches = result['matches']
                
                title_item = QTableWidgetItem(matches.get('title', ''))
                artist_item = QTableWidgetItem(matches.get('artist', ''))
                album_item = QTableWidgetItem(matches.get('album', ''))
                
                self.preview_table.setItem(row, 1, title_item)
                self.preview_table.setItem(row, 2, artist_item)
                self.preview_table.setItem(row, 3, album_item)
                
                success_count += 1
            else:
                for col in range(1, 4):
                    item = QTableWidgetItem('(未匹配)')
                    from PyQt5.QtGui import QColor
                    item.setForeground(QColor(Qt.gray))
                    self.preview_table.setItem(row, col, item)
        
        self.preview_table.resizeColumnsToContents()
        
        QMessageBox.information(
            self,
            '预览完成',
            f'共 {len(self.preview_results)} 个文件，{success_count} 个匹配成功'
        )
    
    def on_apply(self):
        pattern = self.pattern_edit.text().strip()
        if not pattern:
            QMessageBox.warning(self, '提示', '请输入正则表达式')
            return
        
        if not self.preview_results:
            reply = QMessageBox.question(
                self,
                '确认',
                '还未进行预览，确定要直接应用吗？\n建议先点击"预览应用"查看效果。',
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
            
            result = self.regex_tool.apply_pattern_to_files(pattern, self.audio_files)
            success_count = result['success']
        else:
            success_count = 0
            for i, item in enumerate(self.preview_results):
                result = item['result']
                if result['success'] and result['matches']:
                    matches = result['matches']
                    audio_file = item['file']
                    
                    for field_name, value in matches.items():
                        if field_name in audio_file.tags:
                            audio_file.set_tag(field_name, value)
                    
                    success_count += 1
        
        QMessageBox.information(
            self,
            '应用完成',
            f'成功应用到 {success_count} 个文件'
        )
        
        self.accept()
        self.applied.emit([i for i, _ in enumerate(self.audio_files)])


class BatchTagEditDialog(QDialog):
    def __init__(self, audio_files, parent=None):
        super().__init__(parent)
        self.audio_files = audio_files
        self.setWindowTitle('批量编辑标签')
        self.setMinimumWidth(400)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        grid = QGridLayout()
        
        grid.addWidget(QLabel('选择字段:'), 0, 0)
        self.field_combo = QComboBox()
        
        for field_name, display_name, _, _ in TAG_FIELDS:
            self.field_combo.addItem(display_name, field_name)
        
        grid.addWidget(self.field_combo, 0, 1)
        
        grid.addWidget(QLabel('设置值:'), 1, 0)
        self.value_edit = QLineEdit()
        grid.addWidget(self.value_edit, 1, 1)
        
        layout.addLayout(grid)
        
        info_label = QLabel(f'将应用到选中的 {len(self.audio_files)} 个文件')
        info_label.setStyleSheet('color: #666666;')
        layout.addWidget(info_label)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.ok_btn = QPushButton('确定')
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton('取消')
        self.cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)
    
    def get_field_name(self):
        return self.field_combo.currentData()
    
    def get_value(self):
        return self.value_edit.text()
