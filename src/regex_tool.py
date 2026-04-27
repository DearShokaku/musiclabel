import re
import os
from .utils.constants import PRESET_REGEX_PATTERNS
from .utils.helpers import is_valid_regex


class RegexTool:
    FIELD_MAPPING = {
        'title': 'title',
        'song': 'title',
        'name': 'title',
        'artist': 'artist',
        'singer': 'artist',
        'album': 'album',
        'genre': 'genre',
        'year': 'year',
        'track': 'track',
        'number': 'track',
        'album_artist': 'album_artist',
        'albumartist': 'album_artist',
        'composer': 'composer',
    }
    
    def __init__(self):
        self.custom_pattern = ''
    
    @staticmethod
    def get_preset_patterns():
        return PRESET_REGEX_PATTERNS
    
    @staticmethod
    def get_preset_pattern(index):
        if 0 <= index < len(PRESET_REGEX_PATTERNS):
            return PRESET_REGEX_PATTERNS[index]
        return None
    
    def test_pattern(self, pattern, filename):
        try:
            name_without_ext = os.path.splitext(filename)[0]
            
            is_valid, error = is_valid_regex(pattern)
            if not is_valid:
                return {
                    'success': False,
                    'matches': {},
                    'message': f'正则表达式错误: {error}'
                }
            
            match = re.match(pattern, name_without_ext)
            if match:
                groups = match.groupdict()
                matched_fields = {}
                for group_name, value in groups.items():
                    mapped_field = self.FIELD_MAPPING.get(group_name.lower(), group_name)
                    if value:
                        matched_fields[mapped_field] = value.strip()
                
                return {
                    'success': True,
                    'matches': matched_fields,
                    'full_match': match.group(0),
                    'groups': groups
                }
            else:
                return {
                    'success': False,
                    'matches': {},
                    'message': '正则表达式不匹配',
                    'filename': filename
                }
        except Exception as e:
            return {
                'success': False,
                'matches': {},
                'message': f'匹配错误: {str(e)}'
            }
    
    def test_pattern_on_files(self, pattern, audio_files):
        results = []
        for af in audio_files:
            filename = os.path.basename(af.file_path)
            result = self.test_pattern(pattern, filename)
            results.append({
                'file': af,
                'filename': filename,
                'result': result
            })
        return results
    
    def apply_pattern_to_file(self, pattern, audio_file, preview=False):
        filename = os.path.basename(audio_file.file_path)
        result = self.test_pattern(pattern, filename)
        
        if result['success']:
            matches = result['matches']
            
            applied_fields = []
            for field_name, value in matches.items():
                if field_name in audio_file.tags:
                    if preview:
                        applied_fields.append({
                            'field': field_name,
                            'old_value': audio_file.get_tag(field_name),
                            'new_value': value
                        })
                    else:
                        audio_file.set_tag(field_name, value)
                        applied_fields.append(field_name)
            
            return {
                'success': True,
                'applied_fields': applied_fields,
                'matches': matches
            }
        
        return {
            'success': False,
            'message': result.get('message', '匹配失败')
        }
    
    def apply_pattern_to_files(self, pattern, audio_files, preview=False):
        results = []
        success_count = 0
        
        for af in audio_files:
            result = self.apply_pattern_to_file(pattern, af, preview)
            results.append({
                'file': af,
                'result': result
            })
            if result['success']:
                success_count += 1
        
        return {
            'total': len(audio_files),
            'success': success_count,
            'failed': len(audio_files) - success_count,
            'results': results
        }
    
    def generate_filename_from_pattern(self, pattern, audio_file):
        try:
            tags = audio_file.tags.copy()
            tags['filename'] = os.path.splitext(os.path.basename(audio_file.file_path))[0]
            
            def replace_field(match):
                field_name = match.group(1)
                return tags.get(field_name, '')
            
            result = re.sub(r'\{(\w+)\}', replace_field, pattern)
            
            result = re.sub(r'[\\/:*?"<>|]', '_', result)
            result = result.strip()
            
            if not result:
                return None
            
            ext = os.path.splitext(audio_file.file_path)[1]
            return result + ext
        except Exception as e:
            print(f"生成文件名错误: {e}")
            return None
    
    @staticmethod
    def get_field_name_mapping():
        return RegexTool.FIELD_MAPPING
    
    @staticmethod
    def get_supported_fields():
        return list(set(RegexTool.FIELD_MAPPING.values()))
