---
name: "music-label-editor"
description: "创建和维护基于Python的本地音乐标签批量修改工具，使用PyQt5 GUI和mutagen库。当用户需要开发、修改或扩展音乐标签编辑功能时调用此技能。"
---

# 音乐标签批量修改工具

此技能帮助创建和维护一个功能完整的本地音乐标签批量修改工具，使用Python、PyQt5和mutagen库。

## 核心功能

### 1. 支持的音频格式
- MP3文件（ID3v2标签）
- FLAC文件（Vorbis标签）

### 2. 标签编辑功能
- **基本标签字段**：
  - 曲名（Title）
  - 歌手（Artist）
  - 专辑（Album）
  - 流派（Genre）
  - 年份（Year）
  - 曲目编号（Track Number）
  - 专辑歌手（Album Artist）
  - 作曲家（Composer）

- **封面图片管理**：
  - 读取现有封面
  - 添加/替换封面图片
  - 支持JPG/PNG格式
  - 预览功能

### 3. 正则表达式智能提取
- 从文件名自动提取标签信息
- 支持自定义正则表达式模式
- 预设常用模式（如"歌手 - 曲名"、"曲名 - 歌手"等）
- 测试模式功能，可实时预览匹配结果
- 支持批量应用

### 4. 列表拖拽导入
- 支持从文件资源管理器拖拽文件/文件夹到列表
- 支持通过"添加文件"和"添加文件夹"按钮导入
- 自动过滤非音频文件
- 支持递归扫描文件夹中的音频文件

### 5. 批量操作功能
- 批量修改相同字段值
- 批量清除标签
- 批量复制标签（如将曲名复制到文件名）
- 批量重命名文件（基于标签信息）
- 撤销/重做功能

### 6. 用户界面特性
- 主窗口分为三部分：
  - 左侧：文件列表（表格形式，显示关键标签信息）
  - 中间/右侧：标签编辑面板
  - 底部：状态栏和操作按钮
- 支持多窗口预览
- 深色/浅色主题支持
- 响应式布局，支持窗口大小调整

## 技术架构

### 依赖库
- **PyQt5**：GUI框架
  - `PyQt5.QtWidgets`：UI组件
  - `PyQt5.QtCore`：核心功能、信号槽、模型视图
  - `PyQt5.QtGui`：图形处理
- **mutagen**：音频元数据处理
  - `mutagen.mp3`：MP3文件处理
  - `mutagen.flac`：FLAC文件处理
  - `mutagen.id3`：ID3标签操作
- **Pillow (PIL)**：图片处理（封面图片预览）
- **re**：正则表达式处理
- **os**：文件系统操作
- **pathlib**：路径处理

### 项目结构
```
musiclabel/
├── main.py                 # 主程序入口
├── requirements.txt        # 依赖清单
├── src/
│   ├── __init__.py
│   ├── main_window.py      # 主窗口类
│   ├── audio_manager.py    # 音频文件管理类
│   ├── tag_editor.py       # 标签编辑面板
│   ├── regex_tool.py       # 正则表达式工具
│   ├── file_list.py        # 文件列表组件
│   ├── cover_manager.py    # 封面图片管理
│   └── utils/
│       ├── __init__.py
│       ├── constants.py    # 常量定义
│       └── helpers.py      # 辅助函数
└── icons/                  # 图标资源（可选）
```

## 核心类设计

### 1. AudioManager（音频文件管理器）
```python
class AudioManager:
    """管理音频文件的加载、保存和标签操作"""
    
    def __init__(self):
        self.files = []  # 存储AudioFile对象列表
        
    def load_file(self, file_path):
        """加载单个音频文件"""
        pass
        
    def load_directory(self, dir_path, recursive=True):
        """加载目录中的音频文件"""
        pass
        
    def save_tags(self, file_index):
        """保存指定文件的标签修改"""
        pass
        
    def save_all(self):
        """保存所有修改"""
        pass
        
    def batch_edit(self, field, value, indices=None):
        """批量编辑字段"""
        pass
```

### 2. AudioFile（音频文件类）
```python
class AudioFile:
    """表示单个音频文件及其标签信息"""
    
    def __init__(self, file_path):
        self.file_path = file_path
        self.file_type = None  # 'mp3' or 'flac'
        self.tags = {}
        self.cover_data = None
        self.cover_mime_type = None
        self.modified = False
        
    def load_tags(self):
        """从文件加载标签"""
        pass
        
    def save_tags(self):
        """保存标签到文件"""
        pass
        
    def get_tag(self, tag_name, default=''):
        """获取标签值"""
        pass
        
    def set_tag(self, tag_name, value):
        """设置标签值"""
        pass
        
    def set_cover(self, image_path):
        """设置封面图片"""
        pass
        
    def clear_cover(self):
        """清除封面图片"""
        pass
```

### 3. FileListModel（文件列表模型）
```python
class FileListModel(QtCore.QAbstractTableModel):
    """Qt表格模型，用于显示音频文件列表"""
    
    COLUMNS = ['文件名', '曲名', '歌手', '专辑', '时长', '格式']
    
    def __init__(self, audio_manager, parent=None):
        super().__init__(parent)
        self.audio_manager = audio_manager
        
    # 实现必要的模型方法：
    # rowCount, columnCount, data, headerData, flags
    # setData (用于编辑)
```

### 4. RegexTool（正则表达式工具）
```python
class RegexTool:
    """从文件名提取标签信息的正则表达式工具"""
    
    PRESET_PATTERNS = [
        (r'^(?P<artist>.*?) - (?P<title>.*)$', '歌手 - 曲名'),
        (r'^(?P<title>.*?) - (?P<artist>.*)$', '曲名 - 歌手'),
        (r'^(?P<track>\d+)\.\s*(?P<artist>.*?) - (?P<title>.*)$', '曲目. 歌手 - 曲名'),
        (r'^\[(?P<artist>.*?)\]\s*(?P<title>.*)$', '[歌手] 曲名'),
    ]
    
    def __init__(self):
        self.custom_pattern = ''
        
    def test_pattern(self, pattern, filename):
        """测试正则表达式匹配"""
        pass
        
    def apply_pattern(self, pattern, audio_files, preview=True):
        """应用正则表达式到文件列表"""
        pass
        
    def generate_filename(self, pattern, audio_file):
        """根据标签信息生成文件名"""
        pass
```

### 5. MainWindow（主窗口）
```python
class MainWindow(QtWidgets.QMainWindow):
    """应用程序主窗口"""
    
    def __init__(self):
        super().__init__()
        self.audio_manager = AudioManager()
        self.regex_tool = RegexTool()
        self.init_ui()
        self.connect_signals()
        
    def init_ui(self):
        """初始化用户界面"""
        # 设置窗口属性
        # 创建菜单栏、工具栏
        # 创建中心部件（分割器）
        # 左侧：文件列表
        # 右侧：标签编辑面板
        pass
        
    def connect_signals(self):
        """连接信号槽"""
        pass
        
    def dragEnterEvent(self, event):
        """处理拖拽进入事件"""
        pass
        
    def dropEvent(self, event):
        """处理拖拽放下事件"""
        pass
```

## 关键功能实现指南

### 1. 拖拽导入实现
```python
# 在MainWindow或FileList组件中启用拖拽
self.setAcceptDrops(True)

def dragEnterEvent(self, event):
    if event.mimeData().hasUrls():
        event.acceptProposedAction()

def dropEvent(self, event):
    urls = event.mimeData().urls()
    for url in urls:
        file_path = url.toLocalFile()
        if os.path.isfile(file_path):
            self.audio_manager.load_file(file_path)
        elif os.path.isdir(file_path):
            self.audio_manager.load_directory(file_path)
    self.update_file_list()
```

### 2. MP3标签处理（使用mutagen）
```python
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TPE1, TALB, TCON, TYER, TRCK, TPE2, TCOM, APIC

def load_mp3_tags(self):
    audio = MP3(self.file_path, ID3=ID3)
    
    # 读取基本标签
    self.tags['title'] = str(audio.get('TIT2', [''])[0])
    self.tags['artist'] = str(audio.get('TPE1', [''])[0])
    self.tags['album'] = str(audio.get('TALB', [''])[0])
    self.tags['genre'] = str(audio.get('TCON', [''])[0])
    self.tags['year'] = str(audio.get('TYER', [''])[0])
    self.tags['track'] = str(audio.get('TRCK', [''])[0])
    self.tags['album_artist'] = str(audio.get('TPE2', [''])[0])
    self.tags['composer'] = str(audio.get('TCOM', [''])[0])
    
    # 读取封面
    for tag in audio.tags.values():
        if isinstance(tag, APIC):
            self.cover_data = tag.data
            self.cover_mime_type = tag.mime
            break

def save_mp3_tags(self):
    audio = MP3(self.file_path, ID3=ID3)
    
    # 清除现有标签（可选，或只更新）
    # audio.tags.clear()
    
    # 设置标签
    audio['TIT2'] = TIT2(encoding=3, text=self.tags.get('title', ''))
    audio['TPE1'] = TPE1(encoding=3, text=self.tags.get('artist', ''))
    audio['TALB'] = TALB(encoding=3, text=self.tags.get('album', ''))
    audio['TCON'] = TCON(encoding=3, text=self.tags.get('genre', ''))
    audio['TYER'] = TYER(encoding=3, text=self.tags.get('year', ''))
    audio['TRCK'] = TRCK(encoding=3, text=self.tags.get('track', ''))
    audio['TPE2'] = TPE2(encoding=3, text=self.tags.get('album_artist', ''))
    audio['TCOM'] = TCOM(encoding=3, text=self.tags.get('composer', ''))
    
    # 设置封面
    if self.cover_data:
        audio['APIC'] = APIC(
            encoding=3,
            mime=self.cover_mime_type,
            type=3,  # 封面（front）
            desc='Cover',
            data=self.cover_data
        )
    
    audio.save()
```

### 3. FLAC标签处理（使用mutagen）
```python
from mutagen.flac import FLAC, Picture

def load_flac_tags(self):
    audio = FLAC(self.file_path)
    
    # 读取基本标签
    self.tags['title'] = audio.get('TITLE', [''])[0]
    self.tags['artist'] = audio.get('ARTIST', [''])[0]
    self.tags['album'] = audio.get('ALBUM', [''])[0]
    self.tags['genre'] = audio.get('GENRE', [''])[0]
    self.tags['year'] = audio.get('DATE', [''])[0]
    self.tags['track'] = audio.get('TRACKNUMBER', [''])[0]
    self.tags['album_artist'] = audio.get('ALBUMARTIST', [''])[0]
    self.tags['composer'] = audio.get('COMPOSER', [''])[0]
    
    # 读取封面
    if audio.pictures:
        pic = audio.pictures[0]
        self.cover_data = pic.data
        self.cover_mime_type = pic.mime

def save_flac_tags(self):
    audio = FLAC(self.file_path)
    
    # 设置标签
    audio['TITLE'] = self.tags.get('title', '')
    audio['ARTIST'] = self.tags.get('artist', '')
    audio['ALBUM'] = self.tags.get('album', '')
    audio['GENRE'] = self.tags.get('genre', '')
    audio['DATE'] = self.tags.get('year', '')
    audio['TRACKNUMBER'] = self.tags.get('track', '')
    audio['ALBUMARTIST'] = self.tags.get('album_artist', '')
    audio['COMPOSER'] = self.tags.get('composer', '')
    
    # 设置封面
    audio.clear_pictures()
    if self.cover_data:
        pic = Picture()
        pic.data = self.cover_data
        pic.mime = self.cover_mime_type
        pic.type = 3  # 封面（front）
        pic.desc = 'Cover'
        audio.add_picture(pic)
    
    audio.save()
```

### 4. 正则表达式提取实现
```python
import re

def test_pattern(self, pattern, filename):
    """测试正则表达式匹配，返回提取的标签字典"""
    try:
        # 去除文件扩展名
        name_without_ext = os.path.splitext(filename)[0]
        
        match = re.match(pattern, name_without_ext)
        if match:
            # 获取命名组
            groups = match.groupdict()
            return {
                'success': True,
                'matches': groups,
                'full_match': match.group(0)
            }
        else:
            return {
                'success': False,
                'matches': {},
                'message': '正则表达式不匹配'
            }
    except re.error as e:
        return {
            'success': False,
            'matches': {},
            'message': f'正则表达式错误: {str(e)}'
        }

def apply_pattern_to_file(self, pattern, audio_file):
    """将正则表达式应用到单个音频文件"""
    filename = os.path.basename(audio_file.file_path)
    result = self.test_pattern(pattern, filename)
    
    if result['success']:
        matches = result['matches']
        
        # 映射命名组到标签字段
        field_mapping = {
            'title': 'title',
            'song': 'title',
            'name': 'title',
            'artist': 'artist',
            'singer': 'artist',
            'album': 'album',
            'genre': 'genre',
            'year': 'year',
            'track': 'track',
            'number': 'track'
        }
        
        for group_name, value in matches.items():
            if group_name in field_mapping and value:
                tag_field = field_mapping[group_name]
                audio_file.set_tag(tag_field, value.strip())
        
        return True
    return False
```

### 5. 封面图片处理
```python
from PyQt5.QtGui import QPixmap, QImage
from PIL import Image
import io

def load_cover_to_pixmap(self, max_size=300):
    """将封面数据转换为QPixmap用于显示"""
    if not self.cover_data:
        return None
    
    try:
        # 使用PIL打开图片
        image = Image.open(io.BytesIO(self.cover_data))
        
        # 转换为RGB模式（如果是RGBA或其他模式）
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # 等比例缩放
        image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        
        # 转换为Qt格式
        data = io.BytesIO()
        image.save(data, format='JPEG')
        data.seek(0)
        
        qimage = QImage()
        qimage.loadFromData(data.getvalue())
        
        return QPixmap.fromImage(qimage)
    except Exception as e:
        print(f"封面加载错误: {e}")
        return None

def set_cover_from_file(self, image_path):
    """从文件设置封面"""
    try:
        # 读取图片并压缩（防止太大）
        with Image.open(image_path) as img:
            # 限制最大尺寸
            max_dimension = 1000
            if img.width > max_dimension or img.height > max_dimension:
                img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
            
            # 转换为JPEG格式数据
            output = io.BytesIO()
            
            # 保存为JPEG（统一格式）
            if img.mode in ('RGBA', 'LA', 'P'):
                # 处理透明背景
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[3] if img.mode == 'RGBA' else None)
                background.save(output, format='JPEG', quality=85)
            else:
                img.save(output, format='JPEG', quality=85)
            
            self.cover_data = output.getvalue()
            self.cover_mime_type = 'image/jpeg'
            self.modified = True
            
        return True
    except Exception as e:
        print(f"设置封面错误: {e}")
        return False
```

## UI组件详细设计

### 主窗口布局
```
┌─────────────────────────────────────────────────────────────────┐
│  菜单栏: 文件 | 编辑 | 工具 | 帮助                                 │
├─────────────────────────────────────────────────────────────────┤
│  工具栏: [添加文件] [添加文件夹] [保存] [撤销] [批量编辑] [正则工具]  │
├──────────────────────────────────────┬──────────────────────────┤
│                                      │                          │
│  文件列表（表格）                      │  标签编辑面板              │
│  ┌────────────────────────────────┐  │  ┌────────────────────┐  │
│  │ 文件名 │ 曲名 │ 歌手 │ 专辑 │... │  │  基本信息            │  │
│  ├────────────────────────────────┤  │  曲名: [__________]   │  │
│  │ 01 song.mp3 │ Title │ Artist │  │  歌手: [__________]   │  │
│  │ 02 song.mp3 │ Title │ Artist │  │  专辑: [__________]   │  │
│  │ ...                            │  │  ...                  │  │
│  └────────────────────────────────┘  │  └────────────────────┘  │
│                                      │                          │
│                                      │  ┌────────────────────┐  │
│                                      │  │  封面图片           │  │
│                                      │  │  ┌──────────────┐  │  │
│                                      │  │  │              │  │  │
│                                      │  │  │   [封面]     │  │  │
│                                      │  │  │              │  │  │
│                                      │  │  └──────────────┘  │  │
│                                      │  │  [添加封面] [清除]   │  │
│                                      │  └────────────────────┘  │
│                                      │                          │
├──────────────────────────────────────┴──────────────────────────┤
│  状态栏: 已加载 X 个文件 | 已修改 Y 个文件 | 就绪                │
└─────────────────────────────────────────────────────────────────┘
```

### 正则表达式工具对话框
```
┌─────────────────────────────────────────────────────┐
│  正则表达式提取工具                                    │
├─────────────────────────────────────────────────────┤
│  预设模式: [下拉选择框 ▼]                             │
│  ─────────────────────────────────────────────────  │
│  自定义正则表达式:                                     │
│  [_______________________________________________]   │
│  说明: 使用命名组 (?P<name>...) 来提取字段            │
│  支持的字段名: title, artist, album, track, year     │
│  示例: ^(?P<artist>.*?) - (?P<title>.*)$            │
│  ─────────────────────────────────────────────────  │
│  测试文件名:                                          │
│  [周杰伦 - 晴天.mp3________________________] [测试]  │
│  匹配结果:                                            │
│  ✅ artist: 周杰伦                                    │
│  ✅ title: 晴天                                       │
│  ─────────────────────────────────────────────────  │
│  预览应用到选中文件:                                   │
│  [ ] 应用到所有选中文件                                │
│  [文件列表预览，显示提取后的标签值]                    │
│  ─────────────────────────────────────────────────  │
│                              [取消] [应用]             │
└─────────────────────────────────────────────────────┘
```

## 实现步骤建议

### 阶段1：基础框架搭建
1. 创建项目结构和依赖文件（requirements.txt）
2. 实现基础的AudioFile和AudioManager类
3. 实现主窗口框架和基本UI
4. 实现文件列表显示（不包含编辑功能）

### 阶段2：核心标签功能
1. 实现MP3文件的标签读取和保存
2. 实现FLAC文件的标签读取和保存
3. 实现标签编辑面板UI
4. 连接标签编辑与文件列表的交互

### 阶段3：高级功能
1. 实现封面图片的读取、显示和修改
2. 实现拖拽导入功能
3. 实现批量编辑功能
4. 实现撤销/重做功能

### 阶段4：正则表达式工具
1. 实现正则表达式测试功能
2. 实现预设模式功能
3. 实现应用到文件的功能
4. 添加预览和确认机制

### 阶段5：优化和测试
1. 完善错误处理和用户提示
2. 添加进度条（处理大量文件时）
3. 优化性能（缓存、延迟加载）
4. 测试各种边界情况

## 依赖清单

在 requirements.txt 中添加：
```
PyQt5>=5.15.0
mutagen>=1.45.0
Pillow>=9.0.0
```

## 使用示例

### 启动应用程序
```python
import sys
from PyQt5.QtWidgets import QApplication
from src.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
```

### 典型工作流程
1. 启动应用程序
2. 拖拽音乐文件/文件夹到窗口，或使用"添加文件"按钮
3. 在文件列表中选择要编辑的文件
4. 在右侧面板修改标签字段
5. （可选）使用正则表达式工具从文件名提取信息
6. （可选）添加或修改封面图片
7. 点击"保存"按钮保存修改

## 注意事项

1. **编码问题**：处理中文文件名和标签时，确保使用UTF-8编码
2. **文件备份**：在保存修改前，考虑自动创建备份（可选功能）
3. **大文件处理**：处理大量文件时，使用多线程或显示进度条
4. **异常处理**：所有文件操作都应有异常捕获和用户提示
5. **内存管理**：封面图片数据可能较大，注意及时释放
6. **兼容性**：不同音频软件对标签的支持可能有差异，测试多种场景
7. **正则表达式**：提供清晰的错误提示，帮助用户编写正确的正则表达式

## 扩展功能建议（可选）

1. **更多格式支持**：添加对M4A、OGG、WAV等格式的支持
2. **网络功能**：从互联网自动获取标签信息（如豆瓣、MusicBrainz）
3. **歌词管理**：支持嵌入和编辑歌词
4. **格式转换**：集成音频格式转换功能
5. **播放预览**：集成简单的音频播放器预览
6. **主题定制**：支持自定义主题和配色方案
7. **快捷键支持**：添加常用操作的快捷键
8. **命令行模式**：支持无GUI的命令行批量操作
