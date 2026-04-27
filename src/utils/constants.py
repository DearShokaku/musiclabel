SUPPORTED_EXTENSIONS = {'.mp3', '.flac'}

TAG_FIELDS = [
    ('title', '曲名', 'TIT2', 'TITLE'),
    ('artist', '歌手', 'TPE1', 'ARTIST'),
    ('album', '专辑', 'TALB', 'ALBUM'),
    ('genre', '流派', 'TCON', 'GENRE'),
    ('year', '年份', 'TYER', 'DATE'),
    ('track', '曲目', 'TRCK', 'TRACKNUMBER'),
    ('album_artist', '专辑歌手', 'TPE2', 'ALBUMARTIST'),
    ('composer', '作曲家', 'TCOM', 'COMPOSER'),
]

PRESET_REGEX_PATTERNS = [
    (
        r'^(?P<artist>.*?)\s*-\s*(?P<title>.*)$',
        '歌手 - 曲名',
        '例如：周杰伦 - 晴天'
    ),
    (
        r'^(?P<title>.*?)\s*-\s*(?P<artist>.*)$',
        '曲名 - 歌手',
        '例如：晴天 - 周杰伦'
    ),
    (
        r'^(?P<track>\d+)\.\s*(?P<artist>.*?)\s*-\s*(?P<title>.*)$',
        '曲目. 歌手 - 曲名',
        '例如：01. 周杰伦 - 晴天'
    ),
    (
        r'^(?P<track>\d+)\s+(?P<artist>.*?)\s*-\s*(?P<title>.*)$',
        '曲目 歌手 - 曲名',
        '例如：01 周杰伦 - 晴天'
    ),
    (
        r'^\[(?P<artist>.*?)\]\s*(?P<title>.*)$',
        '[歌手] 曲名',
        '例如：[周杰伦] 晴天'
    ),
    (
        r'^(?P<album>.*?)\s*-\s*(?P<track>\d+)\s*-\s*(?P<artist>.*?)\s*-\s*(?P<title>.*)$',
        '专辑 - 曲目 - 歌手 - 曲名',
        '例如：范特西 - 01 - 周杰伦 - 爱在西元前'
    ),
    (
        r'^(?P<artist>.*?)\s*-\s*(?P<album>.*?)\s*-\s*(?P<track>\d+)\s*-\s*(?P<title>.*)$',
        '歌手 - 专辑 - 曲目 - 曲名',
        '例如：周杰伦 - 范特西 - 01 - 爱在西元前'
    ),
]

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}

WINDOW_TITLE = '音乐标签批量修改工具'
WINDOW_SIZE = (1200, 800)
MIN_WINDOW_SIZE = (900, 600)

COVER_MAX_DISPLAY_SIZE = 300
COVER_MAX_SAVE_SIZE = 1000
COVER_SAVE_QUALITY = 85
