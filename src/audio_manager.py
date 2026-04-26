import os
import io
from pathlib import Path
from PyQt5.QtGui import QPixmap, QImage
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
    def __init__(self, file_path):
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
                return
            
            for field_name, _, id3_tag, _ in TAG_FIELDS:
                if id3_tag in audio.tags:
                    tag_value = audio.tags[id3_tag]
                    if hasattr(tag_value, 'text') and tag_value.text:
                        self.tags[field_name] = safe_str(tag_value.text[0])
            
            for tag in audio.tags.values():
                if isinstance(tag, APIC):
                    self.cover_data = tag.data
                    self.cover_mime_type = tag.mime
                    break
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
            
            if audio.pictures:
                pic = audio.pictures[0]
                self.cover_data = pic.data
                self.cover_mime_type = pic.mime
        except Exception as e:
            print(f"读取FLAC标签失败: {e}")
    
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
            
            if self.cover_data:
                audio.tags['APIC'] = APIC(
                    encoding=3,
                    mime=self.cover_mime_type or 'image/jpeg',
                    type=3,
                    desc='Cover',
                    data=self.cover_data
                )
            else:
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
            
            audio.clear_pictures()
            if self.cover_data:
                pic = Picture()
                pic.data = self.cover_data
                pic.mime = self.cover_mime_type or 'image/jpeg'
                pic.type = 3
                pic.desc = 'Cover'
                audio.add_picture(pic)
            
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
                self.modified = True
            
            return True
        except Exception as e:
            print(f"设置封面失败: {e}")
            return False
    
    def clear_cover(self):
        if self.cover_data:
            self.cover_data = None
            self.cover_mime_type = None
            self.modified = True
    
    def get_cover_pixmap(self, max_size=COVER_MAX_DISPLAY_SIZE):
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
        return self.cover_data is not None
    
    def undo_changes(self):
        self.tags = self._original_tags.copy()
        self.cover_data = self._original_cover
        self.modified = False


class AudioManager:
    def __init__(self):
        self.files = []
    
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
            return self.files.pop(index)
        return None
    
    def remove_files(self, indices):
        indices = sorted(indices, reverse=True)
        removed = []
        for i in indices:
            if 0 <= i < len(self.files):
                removed.append(self.files.pop(i))
        return removed
    
    def clear(self):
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
