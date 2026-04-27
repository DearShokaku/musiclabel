import os
from pathlib import Path
from .constants import SUPPORTED_EXTENSIONS


def get_file_extension(file_path):
    return Path(file_path).suffix.lower()


def is_supported_audio(file_path):
    return get_file_extension(file_path) in SUPPORTED_EXTENSIONS


def scan_directory_for_audio(directory, recursive=True):
    audio_files = []
    directory = Path(directory)
    
    if recursive:
        for root, _, files in os.walk(directory):
            for file in files:
                file_path = Path(root) / file
                if is_supported_audio(file_path):
                    audio_files.append(str(file_path))
    else:
        for file in directory.iterdir():
            if file.is_file() and is_supported_audio(file):
                audio_files.append(str(file))
    
    return audio_files


def format_duration(seconds):
    if seconds is None:
        return '--:--'
    minutes = int(seconds // 60)
    seconds = int(seconds % 60)
    return f'{minutes}:{seconds:02d}'


def safe_str(value, default=''):
    if value is None:
        return default
    if isinstance(value, list):
        return str(value[0]) if value else default
    return str(value)


def get_track_number(track_str):
    if not track_str:
        return ''
    track_str = str(track_str)
    if '/' in track_str:
        track_str = track_str.split('/')[0]
    return track_str.strip()


def is_valid_regex(pattern):
    import re
    try:
        re.compile(pattern)
        return True, None
    except re.error as e:
        return False, str(e)
