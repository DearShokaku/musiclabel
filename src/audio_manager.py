import os
import io
from pathlib import Path
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import QThread, pyqtSignal, QObject
from PIL import Image

try:
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3, TIT2, TPE1, TALB, TCON, TYER, TRCK, TPE2, TCOM, APIC
    from mutagen.flac import FLAC, Picture
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False

from .utils.helpers import (
    get_file_extension, is_supported_audio, scan_directory_for_audio,
    safe_str, get_track_number, format_duration
)
from .utils.constants import (
    TAG_FIELDS, COVER_MAX_DISPLAY_SIZE, COVER_MAX_SAVE_SIZE, COVER_SAVE_QUALITY
)


class AudioFile:
    def __init__(self, file_path, load_cover_lazy=True):
        self.file_path = str(file_path)
        self.file_name = os.path.basename(self.file_path)
        self.file_type = get_file_extension(self.file_path).lstrip('.')
        self.tags = {}
        self.cover_data = None
        self.cover_mime_type = None
        self.duration = None
        self.modified = False
        self._original_tags = {}
        self._original_cover = None
        
        self._cover_loaded = False
        self._has_cover_flag = None
        self._load_cover_lazy = load_cover_lazy
        
        self._init_tags()
        self.load_tags()
    
    def _init_tags(self):
        for field_name, _, _, _ in TAG_FIELDS:
            self.tags[field_name] = ''
    
    def load_tags(self):
        if not MUTAGEN_AVAILABLE:
            return
        
        try:
            if self.file_type == 'mp3':
                self._load_mp3_tags()
            elif self.file_type == 'flac':
                self._load_flac_tags()
            
            self._original_tags = self.tags.copy()
            self._original_cover = self.cover_data
            self.modified = False
        except Exception as e:
            print(f"加载标签失败 {self.file_path}: {e}")
    
    def _load_mp3_tags(self):
        try:
            audio = MP3(self.file_path, ID3=ID3)
            self.duration = audio.info.length
            
            if audio.tags is None:
                self._has_cover_flag = False
                return
            
            for field_name, _, id3_tag, _ in TAG_FIELDS:
                if id3_tag in audio.tags:
                    tag_value = audio.tags[id3_tag]
                    if hasattr(tag_value, 'text') and tag_value.text:
                        self.tags[field_name] = safe_str(tag_value.text[0])
            
            if self._load_cover_lazy:
                self._has_cover_flag = any(isinstance(tag, APIC) for tag in audio.tags.values())
            else:
                for tag in audio.tags.values():
                    if isinstance(tag, APIC):
                        self.cover_data = tag.data
                        self.cover_mime_type = tag.mime
                        self._has_cover_flag = True
                        self._cover_loaded = True
                        break
                else:
                    self._has_cover_flag = False
        except Exception as e:
            print(f"读取MP3标签失败: {e}")
    
    def _load_flac_tags(self):
        try:
            audio = FLAC(self.file_path)
            self.duration = audio.info.length
            
            for field_name, _, _, flac_tag in TAG_FIELDS:
                if flac_tag in audio:
                    values = audio[flac_tag]
                    if values:
                        self.tags[field_name] = safe_str(values[0])
            
            if self._load_cover_lazy:
                self._has_cover_flag = len(audio.pictures) > 0
            else:
                if audio.pictures:
                    pic = audio.pictures[0]
                    self.cover_data = pic.data
                    self.cover_mime_type = pic.mime
                    self._has_cover_flag = True
                    self._cover_loaded = True
                else:
                    self._has_cover_flag = False
        except Exception as e:
            print(f"读取FLAC标签失败: {e}")
    
    def _load_cover(self):
        if self._cover_loaded:
            return
        
        if not MUTAGEN_AVAILABLE:
            self._cover_loaded = True
            return
        
        try:
            if self.file_type == 'mp3':
                self._load_mp3_cover()
            elif self.file_type == 'flac':
                self._load_flac_cover()
            
            self._cover_loaded = True
            self._original_cover = self.cover_data
        except Exception as e:
            print(f"加载封面失败 {self.file_path}: {e}")
            self._cover_loaded = True
    
    def _load_mp3_cover(self):
        try:
            audio = MP3(self.file_path, ID3=ID3)
            if audio.tags:
                for tag in audio.tags.values():
                    if isinstance(tag, APIC):
                        self.cover_data = tag.data
                        self.cover_mime_type = tag.mime
                        return
        except Exception as e:
            print(f"读取MP3封面失败: {e}")
    
    def _load_flac_cover(self):
        try:
            audio = FLAC(self.file_path)
            if audio.pictures:
                pic = audio.pictures[0]
                self.cover_data = pic.data
                self.cover_mime_type = pic.mime
        except Exception as e:
            print(f"读取FLAC封面失败: {e}")
    
    def save_tags(self):
        if not MUTAGEN_AVAILABLE:
            return False
        
        try:
            if self.file_type == 'mp3':
                self._save_mp3_tags()
            elif self.file_type == 'flac':
                self._save_flac_tags()
            
            self._original_tags = self.tags.copy()
            self._original_cover = self.cover_data
            self.modified = False
            
            if self.cover_data is not None:
                self._has_cover_flag = True
            elif self.modified:
                self._has_cover_flag = False
            
            return True
        except Exception as e:
            print(f"保存标签失败 {self.file_path}: {e}")
            return False
    
    def _save_mp3_tags(self):
        try:
            audio = MP3(self.file_path, ID3=ID3)
            
            if audio.tags is None:
                audio.add_tags()
            
            for field_name, _, id3_tag, _ in TAG_FIELDS:
                value = self.tags.get(field_name, '')
                tag_class = self._get_id3_tag_class(id3_tag)
                if tag_class:
                    audio.tags[id3_tag] = tag_class(encoding=3, text=value)
            
            if self.cover_data is not None:
                audio.tags['APIC'] = APIC(
                    encoding=3,
                    mime=self.cover_mime_type or 'image/jpeg',
                    type=3,
                    desc='Cover',
                    data=self.cover_data
                )
            elif self.modified:
                if 'APIC' in audio.tags:
                    del audio.tags['APIC']
            
            audio.save()
        except Exception as e:
            raise e
    
    def _get_id3_tag_class(self, tag_name):
        tag_classes = {
            'TIT2': TIT2,
            'TPE1': TPE1,
            'TALB': TALB,
            'TCON': TCON,
            'TYER': TYER,
            'TRCK': TRCK,
            'TPE2': TPE2,
            'TCOM': TCOM,
        }
        return tag_classes.get(tag_name)
    
    def _save_flac_tags(self):
        try:
            audio = FLAC(self.file_path)
            
            for field_name, _, _, flac_tag in TAG_FIELDS:
                value = self.tags.get(field_name, '')
                if value:
                    audio[flac_tag] = value
                else:
                    if flac_tag in audio:
                        del audio[flac_tag]
            
            if self.cover_data is not None:
                audio.clear_pictures()
                pic = Picture()
                pic.data = self.cover_data
                pic.mime = self.cover_mime_type or 'image/jpeg'
                pic.type = 3
                pic.desc = 'Cover'
                audio.add_picture(pic)
            elif self.modified:
                audio.clear_pictures()
            
            audio.save()
        except Exception as e:
            raise e
    
    def get_tag(self, tag_name, default=''):
        return self.tags.get(tag_name, default)
    
    def set_tag(self, tag_name, value):
        if tag_name in self.tags:
            old_value = self.tags[tag_name]
            self.tags[tag_name] = str(value) if value else ''
            if old_value != self.tags[tag_name]:
                self.modified = True
    
    def set_cover_from_file(self, image_path):
        try:
            with Image.open(image_path) as img:
                if img.width > COVER_MAX_SAVE_SIZE or img.height > COVER_MAX_SAVE_SIZE:
                    img.thumbnail((COVER_MAX_SAVE_SIZE, COVER_MAX_SAVE_SIZE), Image.Resampling.LANCZOS)
                
                output = io.BytesIO()
                
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    mask = img.split()[3] if img.mode == 'RGBA' else None
                    background.paste(img, mask=mask)
                    background.save(output, format='JPEG', quality=COVER_SAVE_QUALITY)
                else:
                    img.save(output, format='JPEG', quality=COVER_SAVE_QUALITY)
                
                self.cover_data = output.getvalue()
                self.cover_mime_type = 'image/jpeg'
                self._cover_loaded = True
                self._has_cover_flag = True
                self.modified = True
            
            return True
        except Exception as e:
            print(f"设置封面失败: {e}")
            return False
    
    def clear_cover(self):
        if self._cover_loaded:
            if self.cover_data:
                self.cover_data = None
                self.cover_mime_type = None
                self._has_cover_flag = False
                self.modified = True
        else:
            if self._has_cover_flag:
                self.cover_data = None
                self.cover_mime_type = None
                self._cover_loaded = True
                self._has_cover_flag = False
                self.modified = True
    
    def get_cover_pixmap(self, max_size=COVER_MAX_DISPLAY_SIZE):
        if not self._cover_loaded:
            self._load_cover()
        
        if not self.cover_data:
            return None
        
        try:
            image = Image.open(io.BytesIO(self.cover_data))
            
            if image.mode != 'RGB':
                if image.mode == 'RGBA':
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    background.paste(image, mask=image.split()[3])
                    image = background
                else:
                    image = image.convert('RGB')
            
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            data = io.BytesIO()
            image.save(data, format='JPEG')
            data.seek(0)
            
            qimage = QImage()
            qimage.loadFromData(data.getvalue())
            
            return QPixmap.fromImage(qimage)
        except Exception as e:
            print(f"封面加载错误: {e}")
            return None
    
    def get_formatted_duration(self):
        return format_duration(self.duration)
    
    def has_cover(self):
        if self._cover_loaded:
            return self.cover_data is not None
        else:
            if self._has_cover_flag is not None:
                return self._has_cover_flag
            return False
    
    def is_cover_loaded(self):
        return self._cover_loaded
    
    def release_cover(self):
        if not self.modified:
            self.cover_data = None
            self.cover_mime_type = None
            self._cover_loaded = False
    
    def undo_changes(self):
        self.tags = self._original_tags.copy()
        self.cover_data = self._original_cover
        self._cover_loaded = self._original_cover is not None
        self.modified = False
        
        if self._original_cover is not None:
            self._has_cover_flag = True
        else:
            self._has_cover_flag = False


class FileLoaderSignals(QObject):
    started = pyqtSignal(int)
    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(int, int, list)
    error = pyqtSignal(str)
    cancelled = pyqtSignal()


class FileLoaderThread(QThread):
    def __init__(self, file_paths, load_cover_lazy=True):
        super().__init__()
        self.file_paths = file_paths
        self.load_cover_lazy = load_cover_lazy
        self.signals = FileLoaderSignals()
        self._is_cancelled = False
        self._loaded_files = []
    
    def run(self):
        total = len(self.file_paths)
        self.signals.started.emit(total)
        
        success_count = 0
        failed_count = 0
        self._loaded_files = []
        
        for i, file_path in enumerate(self.file_paths):
            if self._is_cancelled:
                self.signals.cancelled.emit()
                return
            
            try:
                self.signals.progress.emit(i + 1, total, os.path.basename(file_path))
                
                audio_file = AudioFile(file_path, load_cover_lazy=self.load_cover_lazy)
                self._loaded_files.append(audio_file)
                success_count += 1
                
                self.msleep(1)
            except Exception as e:
                print(f"加载文件失败 {file_path}: {e}")
                failed_count += 1
        
        self.signals.finished.emit(success_count, failed_count, self._loaded_files)
    
    def cancel(self):
        self._is_cancelled = True
    
    def get_loaded_files(self):
        return self._loaded_files


class DirectoryScannerSignals(QObject):
    started = pyqtSignal()
    scanning = pyqtSignal(str)
    found = pyqtSignal(int)
    finished = pyqtSignal(list)
    error = pyqtSignal(str)
    cancelled = pyqtSignal()


class DirectoryScannerThread(QThread):
    def __init__(self, directory, recursive=True):
        super().__init__()
        self.directory = directory
        self.recursive = recursive
        self.signals = DirectoryScannerSignals()
        self._is_cancelled = False
        self._found_files = []
    
    def run(self):
        self.signals.started.emit()
        
        try:
            self._found_files = []
            
            if self.recursive:
                for root, dirs, files in os.walk(self.directory):
                    if self._is_cancelled:
                        self.signals.cancelled.emit()
                        return
                    
                    self.signals.scanning.emit(root)
                    
                    for file in files:
                        if is_supported_audio(file):
                            full_path = os.path.join(root, file)
                            self._found_files.append(full_path)
                            self.signals.found.emit(len(self._found_files))
            else:
                self.signals.scanning.emit(self.directory)
                for entry in os.scandir(self.directory):
                    if self._is_cancelled:
                        self.signals.cancelled.emit()
                        return
                    
                    if entry.is_file() and is_supported_audio(entry.name):
                        self._found_files.append(entry.path)
                        self.signals.found.emit(len(self._found_files))
            
            self.signals.finished.emit(self._found_files)
        except Exception as e:
            self.signals.error.emit(str(e))
    
    def cancel(self):
        self._is_cancelled = True
    
    def get_found_files(self):
        return self._found_files


class ImportWorkerSignals(QObject):
    started = pyqtSignal(str)
    scanning = pyqtSignal(str)
    preparing = pyqtSignal(str)
    loading = pyqtSignal(int, int, str)
    finished = pyqtSignal(int, int, list)
    skipped = pyqtSignal(int, str)
    error = pyqtSignal(str)
    cancelled = pyqtSignal()


class ImportWorkerThread(QThread):
    STAGE_SCANNING = 0
    STAGE_FILTERING = 1
    STAGE_DEDUP = 2
    STAGE_LOADING = 3
    
    def __init__(self, input_paths, existing_file_paths=None, recursive=True, load_cover_lazy=True):
        super().__init__()
        self.input_paths = input_paths
        self.existing_file_paths = set(existing_file_paths) if existing_file_paths else set()
        self.recursive = recursive
        self.load_cover_lazy = load_cover_lazy
        self.signals = ImportWorkerSignals()
        self._is_cancelled = False
        self._loaded_files = []
        self._skipped_count = 0
        self._failed_count = 0
    
    def run(self):
        total = len(self.input_paths)
        self.signals.started.emit(f'准备处理 {total} 个路径...')
        
        try:
            self.signals.scanning.emit('正在扫描文件...')
            all_files = self._scan_all_paths()
            
            if self._is_cancelled:
                self.signals.cancelled.emit()
                return
            
            if not all_files:
                self.signals.finished.emit(0, 0, [])
                return
            
            self.signals.preparing.emit('正在过滤和去重...')
            valid_files = self._filter_and_dedup(all_files)
            
            if self._is_cancelled:
                self.signals.cancelled.emit()
                return
            
            if not valid_files:
                if self._skipped_count > 0:
                    self.signals.skipped.emit(self._skipped_count, '所有文件已在列表中')
                self.signals.finished.emit(0, 0, [])
                return
            
            self._loaded_files = []
            self._failed_count = 0
            total_to_load = len(valid_files)
            
            for i, file_path in enumerate(valid_files):
                if self._is_cancelled:
                    self.signals.cancelled.emit()
                    return
                
                try:
                    file_name = os.path.basename(file_path)
                    self.signals.loading.emit(i + 1, total_to_load, file_name)
                    
                    audio_file = AudioFile(file_path, load_cover_lazy=self.load_cover_lazy)
                    self._loaded_files.append(audio_file)
                    
                    self.msleep(1)
                except Exception as e:
                    print(f"加载文件失败 {file_path}: {e}")
                    self._failed_count += 1
            
            success_count = len(self._loaded_files)
            self.signals.finished.emit(success_count, self._failed_count, self._loaded_files)
            
        except Exception as e:
            self.signals.error.emit(str(e))
    
    def _scan_all_paths(self):
        all_files = []
        
        for path in self.input_paths:
            if self._is_cancelled:
                return []
            
            self.signals.scanning.emit(f'处理: {os.path.basename(path)}')
            
            path_obj = Path(path)
            if not path_obj.exists():
                continue
            
            if path_obj.is_file():
                if is_supported_audio(path_obj):
                    all_files.append(str(path_obj))
            elif path_obj.is_dir():
                files = self._scan_directory(path_obj)
                all_files.extend(files)
        
        return all_files
    
    def _scan_directory(self, directory):
        found_files = []
        
        if self.recursive:
            for root, dirs, files in os.walk(directory):
                if self._is_cancelled:
                    return []
                
                self.signals.scanning.emit(f'扫描: {root}')
                
                for file in files:
                    if is_supported_audio(file):
                        full_path = os.path.join(root, file)
                        found_files.append(full_path)
        else:
            self.signals.scanning.emit(f'扫描: {directory}')
            for entry in os.scandir(directory):
                if self._is_cancelled:
                    return []
                
                if entry.is_file() and is_supported_audio(entry.name):
                    found_files.append(entry.path)
        
        return found_files
    
    def _filter_and_dedup(self, files):
        valid_files = []
        seen = set()
        
        for file_path in files:
            if self._is_cancelled:
                return []
            
            if file_path in seen:
                continue
            seen.add(file_path)
            
            if file_path in self.existing_file_paths:
                self._skipped_count += 1
                continue
            
            valid_files.append(file_path)
        
        return valid_files
    
    def cancel(self):
        self._is_cancelled = True
    
    def get_loaded_files(self):
        return self._loaded_files
    
    def get_skipped_count(self):
        return self._skipped_count
    
    def get_failed_count(self):
        return self._failed_count


class AudioManager:
    def __init__(self):
        self.files = []
        self._loader_thread = None
        self._scanner_thread = None
    
    def load_file(self, file_path):
        if not is_supported_audio(file_path):
            return None
        
        for af in self.files:
            if af.file_path == file_path:
                return af
        
        try:
            audio_file = AudioFile(file_path)
            self.files.append(audio_file)
            return audio_file
        except Exception as e:
            print(f"加载文件失败 {file_path}: {e}")
            return None
    
    def load_files(self, file_paths):
        loaded = []
        for path in file_paths:
            af = self.load_file(path)
            if af:
                loaded.append(af)
        return loaded
    
    def add_loaded_files(self, audio_files):
        new_files = []
        for new_af in audio_files:
            exists = False
            for existing_af in self.files:
                if existing_af.file_path == new_af.file_path:
                    exists = True
                    break
            if not exists:
                self.files.append(new_af)
                new_files.append(new_af)
        return new_files
    
    def load_directory(self, dir_path, recursive=True):
        audio_files = scan_directory_for_audio(dir_path, recursive)
        return self.load_files(audio_files)
    
    def get_file(self, index):
        if 0 <= index < len(self.files):
            return self.files[index]
        return None
    
    def get_files(self, indices=None):
        if indices is None:
            return self.files
        return [self.files[i] for i in indices if 0 <= i < len(self.files)]
    
    def remove_file(self, index):
        if 0 <= index < len(self.files):
            af = self.files.pop(index)
            if hasattr(af, 'release_cover'):
                af.release_cover()
            return af
        return None
    
    def remove_files(self, indices):
        indices = sorted(indices, reverse=True)
        removed = []
        for i in indices:
            if 0 <= i < len(self.files):
                af = self.files.pop(i)
                if hasattr(af, 'release_cover'):
                    af.release_cover()
                removed.append(af)
        return removed
    
    def clear(self):
        for af in self.files:
            if hasattr(af, 'release_cover'):
                af.release_cover()
        self.files.clear()
    
    def save_file(self, index):
        if 0 <= index < len(self.files):
            return self.files[index].save_tags()
        return False
    
    def save_files(self, indices=None):
        if indices is None:
            indices = range(len(self.files))
        
        success_count = 0
        for i in indices:
            if 0 <= i < len(self.files):
                if self.files[i].save_tags():
                    success_count += 1
        
        return success_count
    
    def batch_edit_tag(self, tag_name, value, indices=None):
        files = self.get_files(indices)
        for af in files:
            af.set_tag(tag_name, value)
    
    def batch_clear_tags(self, indices=None):
        files = self.get_files(indices)
        for af in files:
            for tag_name in af.tags:
                af.set_tag(tag_name, '')
            af.clear_cover()
    
    def batch_set_cover(self, image_path, indices=None):
        files = self.get_files(indices)
        success_count = 0
        for af in files:
            if af.set_cover_from_file(image_path):
                success_count += 1
        return success_count
    
    def batch_clear_cover(self, indices=None):
        files = self.get_files(indices)
        for af in files:
            af.clear_cover()
    
    def get_modified_count(self):
        return sum(1 for af in self.files if af.modified)
    
    def has_modified_files(self):
        return self.get_modified_count() > 0
    
    def file_count(self):
        return len(self.files)
    
    def release_unused_covers(self, exclude_indices=None):
        exclude_set = set(exclude_indices) if exclude_indices else set()
        for i, af in enumerate(self.files):
            if i not in exclude_set:
                af.release_cover()
