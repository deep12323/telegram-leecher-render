import os, time, subprocess, json, re, shutil

def apply_all_patches():
    # 0. __init__.py (Python 3.12+ uvloop event loop fix)
    init_file = '/content/Telegram-Leecher/colab_leecher/__init__.py'
    if os.path.exists(init_file):
        with open(init_file, 'r') as fp:
            init_code = fp.read()
        if 'asyncio.set_event_loop' not in init_code:
            init_code = init_code.replace(
                'install()',
                '''import asyncio\ninstall()\nloop = asyncio.new_event_loop()\nasyncio.set_event_loop(loop)'''
            )
            with open(init_file, 'w') as fp:
                fp.write(init_code)

    # 1. helper.py
    h_file = '/content/Telegram-Leecher/colab_leecher/utility/helper.py'
    if os.path.exists(h_file):
        subprocess.run("cd /content/Telegram-Leecher && git checkout -- colab_leecher/utility/helper.py", shell=True)
        with open(h_file, 'r') as fp:
            h_src = fp.read()

        if 'import urllib.request' not in h_src:
            h_src = h_src.replace('import subprocess\n', 'import subprocess\nimport urllib.request\n')
        if 'import re' not in h_src:
            h_src = h_src.replace('import os\n', 'import os\nimport re\nimport subprocess\n')

        if 'def clean_filename(' not in h_src:
            helper_addons = r"""
CUSTOM_THUMB = '/content/custom_thumb.jpg'

def clean_filename(filename: str) -> str:
    base, ext = ospath.splitext(filename)
    base = re.sub(r'^(?:https?://)?(?:www\.)?[a-zA-Z0-9.\-_]+\.(?:com|org|net|me|in|to|mx|vip|yt|cz|pw|cc|tv)\s*[-_–]\s*', '', base, flags=re.IGNORECASE)
    patterns = [
        r'\[\s*(?:MkvKing|TorrentCounter|YTS(?:\.MX)?|rarbg|EZTV|TG|PSA|TamilRockers|TamilBlasters|1TamilMV|HDHub4u|VegaMovies|BollyFlix|KatmovieHD|Moviesverse|AllMoviesHub|CineVood|HubCloud|ExtraMovies)[^\]]*\]',
        r'\(\s*(?:MkvKing|TorrentCounter|YTS(?:\.MX)?|rarbg|EZTV|TG|PSA|TamilRockers|TamilBlasters|1TamilMV|HDHub4u|VegaMovies|BollyFlix|KatmovieHD|Moviesverse|AllMoviesHub|CineVood|HubCloud|ExtraMovies)[^\)]*\)',
        r'[-_\s]*(?:HDHub4u|VegaMovies|BollyFlix|KatmovieHD|Moviesverse|AllMoviesHub|CineVood|HubCloud|ExtraMovies)(?=[._\s-]|$)',
        r'\[(?:[a-zA-Z0-9_\-\.]+)\.(?:com|net|org|to|mx|in|vip|yt|cz)\]',
        r'@\w+',
    ]
    for pat in patterns:
        base = re.sub(pat, '', base, flags=re.IGNORECASE)
    base = re.sub(r'[\s_]+', ' ', base).strip(' .-_')
    base = re.sub(r'\.{2,}', '.', base)
    if not base:
        base, _ = ospath.splitext(filename)
    return base + ext

def resolve_ddl(link: str) -> str:
    if not link:
        return link
    link = link.strip()
    if re.match(r'^(?:https?://)?(?:www\.)?(?:pixeldrain\.(?:com|net|dev|org)|pixeldra\.in|cdn\d*\.pixeldrain\.eu\.cc)/', link):
        if not link.startswith(('http://', 'https://')):
            link = 'https://' + link

        # Pixeldrain bypass via cdn.pixeldrain.eu.cc (bypasses hotlink & bandwidth limits)
        # 1. Album / list: /l/<id> -> https://cdn.pixeldrain.eu.cc/zip/<id>
        px_album = re.search(r'pixeldrain\.[^/]+/l/([a-zA-Z0-9_-]+)', link)
        if px_album:
            return f'https://cdn.pixeldrain.eu.cc/zip/{px_album.group(1)}'

        # 2. Folder / dir: /d/<id> -> https://cdn.pixeldrain.eu.cc/dzip/<id>
        px_dir = re.search(r'pixeldrain\.[^/]+/d/([a-zA-Z0-9_-]+)', link)
        if px_dir:
            return f'https://cdn.pixeldrain.eu.cc/dzip/{px_dir.group(1)}'

        # 3. Direct file: /u/<id> or /api/file/<id> -> https://cdn.pixeldrain.eu.cc/<id>?download
        px_match = re.search(r'pixeldrain\.[^/]+/(?:u|api/file)/([a-zA-Z0-9_-]+)', link)
        if px_match:
            return f'https://cdn.pixeldrain.eu.cc/{px_match.group(1)}?download'

        # 4. If cdn.pixeldrain.eu.cc/<id> without ?download
        cdn_match = re.search(r'cdn\d*\.pixeldrain\.eu\.cc/([a-zA-Z0-9_-]+)(?:\?.*)?$', link)
        if cdn_match and not link.endswith('?download') and 'zip/' not in link and 'dzip/' not in link and 'api/' not in link:
            return f'https://cdn.pixeldrain.eu.cc/{cdn_match.group(1)}?download'

    if 'mediafire.com/file/' in link:
        try:
            req = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                html = resp.read().decode('utf-8', errors='ignore')
            m = re.search(r'https?://download\d*\.mediafire\.com/[^\s"\'<>]+', html)
            if m:
                return m.group(0)
        except Exception:
            pass
    return link

def make_progress_bar(percentage, length=12):
    try:
        percentage = float(percentage)
    except Exception:
        percentage = 0.0
    percentage = max(0.0, min(100.0, percentage))
    total_steps = length * 4
    step = int(round(percentage / 100.0 * total_steps))
    full = step // 4
    rem = step % 4
    chars = ['○', '◔', '◑', '◕']
    res = '⬤' * min(full, length)
    if full < length:
        res += chars[rem]
        res += '○' * (length - full - 1)
    return res[:length]
"""
            h_src = helper_addons + '\n' + h_src

        old_sfn = 'basename, ext = ospath.splitext(filename)\n            basename = basename[: 60 - len(ext)]\n            filename = basename + ext'
        new_sfn = 'part_match = re.search(r"(\\.part\\d+|\\.\\d{3})(\\.[a-zA-Z0-9]+)?$", filename)\n            if part_match:\n                suffix = part_match.group(0)\n                prefix = filename[:part_match.start()]\n                allowed_len = max(20, 120 - len(suffix))\n                filename = prefix[:allowed_len] + suffix\n            else:\n                basename, ext = ospath.splitext(filename)\n                basename = basename[: 120 - len(ext)]\n                filename = basename + ext'
        h_src = h_src.replace(old_sfn, new_sfn)
        h_src = h_src.replace('if len(dirname) > 60:\n            dirname = dirname[:60]', 'if len(dirname) > 120:\n            dirname = dirname[:120]')
        h_src = h_src.replace('if len(path) > 60:\n            path = path[:60]', 'if len(path) > 120:\n            path = path[:120]')

        new_islink = r"""def isLink(_, __, update):
    import re
    if update.text:
        text = update.text.strip()
        if re.match(r'^/[a-zA-Z0-9_]+(?:\s|$|@)', text):
            return False
        low = text.lower()
        if 'magnet:?' in low or low.startswith('bc://bt/'):
            return True
        first_line = text.splitlines()[0].strip()
        first_tok = first_line.split()[0] if first_line.split() else ''
        if first_tok.lower().split('?', 1)[0].endswith('.torrent'):
            return True
        if re.match(r'^[0-9a-fA-F]{40}$', first_tok):
            return True
        if re.match(r'^(?:https?://)?(?:www\.)?(?:pixeldrain\.(?:com|net|dev|org)|pixeldra\.in|cdn\d*\.pixeldrain\.eu\.cc)/', first_tok):
            return True
        parsed = urlparse(first_tok)
        if parsed.scheme in ('http', 'https') and parsed.netloc:
            return True
    return False"""
        if 'def isLink(' in h_src:
            h_src = re.sub(r'def isLink\([^)]+\):.*?(?=\ndef [a-zA-Z_]|\Z)', lambda m: new_islink + '\n\n', h_src, flags=re.DOTALL)

        new_thumb = """def thumbMaintainer(file_path):
    duration = 0
    try:
        cmd = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration,tags:format=duration,tags', '-of', 'json', file_path]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=12)
        if r.returncode == 0 and r.stdout:
            data = json.loads(r.stdout)
            s_list = data.get('streams', [])
            if s_list:
                for k in ['duration', 'DURATION']:
                    val = s_list[0].get(k) or s_list[0].get('tags', {}).get(k)
                    if val:
                        s_val = str(val).strip()
                        if ':' in s_val:
                            p = s_val.split(':')
                            if len(p) == 3: duration = int(float(p[0])*3600 + float(p[1])*60 + float(p[2]))
                        else:
                            try: duration = int(float(s_val))
                            except Exception: pass
                        if duration > 0: break
            if duration <= 0:
                fmt = data.get('format', {})
                for k in ['duration', 'DURATION']:
                    val = fmt.get(k) or fmt.get('tags', {}).get(k)
                    if val:
                        s_val = str(val).strip()
                        if ':' in s_val:
                            p = s_val.split(':')
                            if len(p) == 3: duration = int(float(p[0])*3600 + float(p[1])*60 + float(p[2]))
                        else:
                            try: duration = int(float(s_val))
                            except Exception: pass
                        if duration > 0: break
    except Exception:
        pass
    if duration <= 0 and ospath.exists(file_path):
        duration = max(60, int(ospath.getsize(file_path) / (800 * 1024)))

    if ospath.exists(CUSTOM_THUMB):
        return CUSTOM_THUMB, duration
    if ospath.exists(Paths.THMB_PATH):
        return Paths.THMB_PATH, duration
    os.makedirs(Paths.WORK_PATH, exist_ok=True)
    if ospath.exists(Paths.VIDEO_FRAME):
        try: os.remove(Paths.VIDEO_FRAME)
        except Exception: pass

    try:
        from PIL import Image, ImageStat
        cands = [int(duration * 0.25), int(duration * 0.40), int(duration * 0.15), int(duration * 0.60)] if duration > 120 else [max(3, int(duration * 0.3))]
        cands = [max(60, min(duration - 30, c)) for c in cands] if duration > 120 else cands
        best_cand = None
        best_score = -1.0
        for s in cands:
            tf = f'{Paths.WORK_PATH}/cand_{s}.jpg'
            r = subprocess.run(['ffmpeg', '-y', '-ss', str(s), '-i', file_path, '-vframes', '1', '-q:v', '2', tf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
            if r.returncode == 0 and ospath.exists(tf) and ospath.getsize(tf) > 0:
                try:
                    with Image.open(tf) as im:
                        st = ImageStat.Stat(im.convert('L'))
                        if st.mean[0] >= 30 and st.var[0] >= 100:
                            best_cand = tf
                            break
                        elif st.var[0] > best_score:
                            best_score = st.var[0]
                            best_cand = tf
                except Exception: pass
        if best_cand and ospath.exists(best_cand):
            with Image.open(best_cand) as im:
                rgb = im.convert('RGB')
                rgb.thumbnail((320, 320))
                rgb.save(Paths.VIDEO_FRAME, 'JPEG', quality=92)
            return Paths.VIDEO_FRAME, duration
    except Exception as e:
        logging.warning(f'Thmb Gen ERROR: {e}')
    return None, duration"""
        if 'def thumbMaintainer(' in h_src:
            h_src = re.sub(r'def thumbMaintainer\(file_path\):.*?(?=\n(?:async\s+)?def [a-zA-Z_]|\Z)', lambda m: new_thumb + '\n\n', h_src, flags=re.DOTALL)

        with open(h_file, 'w') as fp:
            fp.write(h_src)

    # 2. converters.py
    c_file = '/content/Telegram-Leecher/colab_leecher/utility/converters.py'
    if os.path.exists(c_file):
        subprocess.run("cd /content/Telegram-Leecher && git checkout -- colab_leecher/utility/converters.py", shell=True)
        with open(c_file, 'r') as fp:
            c_src = fp.read()
        if 'clean_filename,' not in c_src:
            c_src = c_src.replace('from colab_leecher.utility.helper import (', 'from colab_leecher.utility.helper import (\n    clean_filename,')
        new_archive = """async def archive(path, is_split, remove: bool):
    global BOT, Messages
    import shlex
    dir_p, p_name = ospath.split(path)
    split = "-v1980m" if is_split else ""
    if len(BOT.Options.custom_name) != 0:
        name = clean_filename(BOT.Options.custom_name)
    elif ospath.isfile(path):
        base_n, _ = ospath.splitext(ospath.basename(path))
        name = clean_filename(base_n)
    else:
        name = clean_filename(Messages.download_name or ospath.basename(path))
    Messages.status_head = f"<b>📦 ZIPPING » </b>\\n\\n<code>{name}</code>\\n"
    Messages.download_name = f"{name}.zip"
    BotTimes.task_start = datetime.now()

    pswd = f"-p{shlex.quote(BOT.Options.zip_pswd)}" if len(BOT.Options.zip_pswd) != 0 else ""
    out_archive = ospath.join(Paths.temp_zpath, f"{name}.zip")
    cmd = f'cd {shlex.quote(dir_p)} && 7z a -mx=0 -tzip {pswd} {split} {shlex.quote(out_archive)} {shlex.quote(p_name)}'
    proc = subprocess.Popen(cmd, shell=True)
    while proc.poll() is None:
        await sleep(1)

    if remove and proc.poll() == 0:
        if ospath.isfile(path):
            os.remove(path)
        else:
            shutil.rmtree(path)
"""
        c_src = re.sub(r'async def archive\(.*?(?=\nasync def extract\()', lambda m: new_archive + '\n', c_src, flags=re.DOTALL)
        new_times_calc = """    bytes_per_sec = total_size / total_duration
    part_dur = (1980 * 1024 * 1024) / bytes_per_sec
    split_points = []
    curr = part_dur
    while curr < total_duration - 15:
        split_points.append(str(round(curr, 2)))
        curr += part_dur
    if not split_points:
        split_points = [str(round(total_duration / 2, 2))]
    times_str = ','.join(split_points)"""
        c_src = re.sub(r"part_duration = total_duration / num_parts\s*\n\s*split_points = .*?\n\s*times_str = \x27,\x27\.join\(split_points\)", new_times_calc, c_src)
        new_split_cmd = """    cmd = [
        'ffmpeg', '-y',
        '-i', file_path,
        '-map', '0:v?',
        '-map', '0:a?',
        '-map', '0:s?',
        '-map', '0:t?',
        '-c', 'copy',
        '-map_metadata', '0',
        '-metadata', 'title=',
        '-f', 'segment',
        '-segment_start_number', '1',
        '-segment_times', times_str,
        '-reset_timestamps', '1',
        output_pattern
    ]"""
        c_src = re.sub(r"cmd\s*=\s*\[\s*'ffmpeg',\s*'-y',\s*'-i',\s*file_path,\s*'-c',\s*'copy',\s*'-f',\s*'segment'.*?output_pattern\s*\]", new_split_cmd, c_src, flags=re.DOTALL)
        with open(c_file, 'w') as fp:
            fp.write(c_src)

    # 3. aria2.py
    a_file = '/content/Telegram-Leecher/colab_leecher/downlader/aria2.py'
    new_aria2 = r"""# copyright 2024 © Xron Trix | https://github.com/Xrontrix10

import re, os, logging, subprocess, urllib.request
from datetime import datetime
from colab_leecher.utility.helper import sizeUnit, isTimeOver, clean_filename
from colab_leecher.utility.variables import BOT, Aria2c, Paths, Messages, BotTimes, MSG

TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.demonii.com:1337/announce",
    "http://tracker.qu.ax:6969/announce",
    "udp://tracker.skynetcloud.site:6969/announce",
    "udp://tracker.ducks.party:1984/announce",
    "udp://tracker-udp.gbitt.info:80/announce",
    "udp://tracker.tryhackx.org:6969/announce",
    "udp://tracker.nyaa.vc:6969/announce",
    "udp://tracker.corpscorp.online:80/announce",
    "udp://explodie.org:6969/announce",
    "udp://tracker.bittor.pw:1337/announce",
    "udp://tracker.gmi.gd:6969/announce",
    "udp://tracker.dler.org:6969/announce",
    "udp://tracker2.dler.org:80/announce",
    "http://tracker.dler.com:6969/announce",
    "http://tracker.renfei.net:8080/announce",
    "udp://tracker.farted.net:6969/announce",
    "udp://tracker.peerfect.org:6969/announce",
    "udp://open.tracker.cl:1337/announce",
    "udp://tracker.openbittorrent.com:6969/announce",
    "udp://opentracker.i2p.rocks:6969/announce",
    "http://tracker.openbittorrent.com:80/announce",
    "udp://tracker.tiny-vps.com:6969/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://bt1.archive.org:6969/announce",
    "udp://bt2.archive.org:6969/announce",
    "udp://p4p.arenabg.com:1337/announce"
]

def get_Aria2c_Name(link):
    if len(BOT.Options.custom_name) != 0:
        return clean_filename(BOT.Options.custom_name)
    if 'magnet:' in link.lower():
        import urllib.parse
        try:
            parsed = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
            if 'dn' in parsed and parsed['dn']:
                return clean_filename(urllib.parse.unquote_plus(parsed['dn'][0]))
            if 'xt' in parsed and parsed['xt']:
                return 'Torrent-' + parsed['xt'][0].split(':')[-1][:12]
        except Exception:
            pass
        return 'Torrent-Download'
    if 'pixeldrain' in link.lower():
        px = re.search(r'(?:cdn\d*\.pixeldrain\.eu\.cc/(?:zip/|dzip/)?|pixeldrain\.[^/]+/(?:u|api/file|d|l)/)([a-zA-Z0-9_-]+)', link)
        if px:
            fid = px.group(1)
            try:
                req = urllib.request.Request(f'https://pixeldrain.com/api/file/{fid}/info', headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=1.2) as resp:
                    import json
                    info = json.loads(resp.read().decode('utf-8'))
                    if info.get('name'):
                        return clean_filename(info['name'])
            except Exception:
                pass
            return f'Pixeldrain-{fid}'
    try:
        import urllib.parse
        path_name = os.path.basename(urllib.parse.urlsplit(link).path)
        if path_name and '.' in path_name:
            return clean_filename(urllib.parse.unquote(path_name))
    except Exception:
        pass
    return 'UNKNOWN DOWNLOAD NAME'
"""
    if os.path.exists(a_file):
        with open(a_file, 'w') as fp:
            fp.write(new_aria2)

    # 4. utility/task_manager.py
    tm_file = '/content/Telegram-Leecher/colab_leecher/utility/task_manager.py'
    if os.path.exists(tm_file):
        with open(tm_file, 'r') as fp:
            tm_code = fp.read()
        tm_code = re.sub(r'system\(f"aria2c -d.*Hero\.jpg.*"\)', 'pass', tm_code)
        with open(tm_file, 'w') as fp:
            fp.write(tm_code)

    # 5. uploader/telegram.py
    tg_file = '/content/Telegram-Leecher/colab_leecher/uploader/telegram.py'
    if os.path.exists(tg_file):
        subprocess.run("cd /content/Telegram-Leecher && git checkout -- colab_leecher/uploader/telegram.py", shell=True)
        with open(tg_file, 'r') as fp:
            tg_code = fp.read()
        safe_upload_def = """async def safe_send_media(send_func, *args, **kwargs):
    target = kwargs.get('chat_id', DUMP_ID)
    try:
        return await send_func(*args, **kwargs)
    except Exception as e:
        if target != OWNER:
            logging.error(f'Dump channel delivery failed: {e}. Falling back to OWNER.')
            kwargs['chat_id'] = OWNER
            return await send_func(*args, **kwargs)
        raise e
"""
        tg_code = safe_upload_def + '\n' + tg_code
        tg_code = tg_code.replace('from colab_leecher.utility.variables', 'from colab_leecher import colab_bot, DUMP_ID, OWNER\nfrom colab_leecher.utility.variables')
        tg_code = tg_code.replace('from colab_leecher.utility.helper import', 'from colab_leecher.utility.helper import clean_filename, ')
        tg_code = tg_code.replace('caption = f"🎬 <b>{file_name}</b>\\n📦 <code>{sizeUnit(ospath.getsize(file_path))}</code>"', 'caption = f"🎬 <b>{clean_filename(file_name).replace(\"&\", \"&amp;\").replace(\"<\", \"&lt;\").replace(\">\", \"&gt;\")}</b>\\n📦 <code>{sizeUnit(ospath.getsize(file_path))}</code>"')
        tg_code = tg_code.replace('reply_video(', 'reply_video(file_name=clean_filename(real_name), ')
        tg_code = tg_code.replace('reply_document(', 'reply_document(file_name=clean_filename(real_name), ')
        with open(tg_file, 'w') as fp:
            fp.write(tg_code)

    # 6. __main__.py — Multi-Task Concurrent Downloader & Uploader Engine with WZML-X Downloader Zone UI
    m_file = '/content/Telegram-Leecher/colab_leecher/__main__.py'
    new_main = r"""# copyright 2024 © Xron Trix | WZML-X Multi-Task Downloader Zone Edition

import os
import re
import sys
import time
import math
import json
import signal
import shutil
import logging
import psutil
import asyncio
import uuid
import subprocess
import urllib.request
from datetime import datetime
from natsort import natsorted
from pyrogram import filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from colab_leecher import colab_bot, OWNER, DUMP_ID
from colab_leecher.utility.variables import BOT, MSG, BotTimes, Paths, Aria2c
from colab_leecher.utility.helper import (
    isLink, setThumbnail, send_settings, clean_filename, resolve_ddl,
    sizeUnit, getTime, fileType, CUSTOM_THUMB, thumbMaintainer, make_progress_bar
)

BOT_START_TIME = time.time()
ACTIVE_TASKS = {}
TASK_QUEUE = []
MAX_CONCURRENT_TASKS = 4
STATUS_MSG = None
COMPLETED_MSG = None
OWNER_FILTER = filters.user(OWNER)
BOT_SETTINGS_PATH = "/content/bot_settings.json"


def save_bot_settings():
    try:
        data = {
            "stream_upload": BOT.Setting.stream_upload,
            "split_video": BOT.Setting.split_video,
            "is_split": bool(BOT.Options.is_split),
            "convert_video": bool(BOT.Options.convert_video),
            "convert_video_label": BOT.Setting.convert_video,
            "video_out": BOT.Options.video_out,
            "convert_quality": bool(BOT.Options.convert_quality),
            "convert_quality_label": BOT.Setting.convert_quality,
            "caption": BOT.Setting.caption,
            "caption_tag": BOT.Options.caption,
            "prefix": BOT.Setting.prefix,
            "suffix": BOT.Setting.suffix,
            "custom_name": BOT.Options.custom_name,
            "zip_pswd": BOT.Options.zip_pswd,
            "unzip_pswd": BOT.Options.unzip_pswd,
        }
        with open(BOT_SETTINGS_PATH, "w", encoding="utf-8") as sf:
            json.dump(data, sf, indent=2)
    except Exception as e:
        logging.warning(f"Failed saving bot_settings.json: {e}")


def _parse_bool_setting(data: dict, *keys, true_labels=(), false_labels=()):
    for k in keys:
        if k not in data:
            continue
        val = data[k]
        if isinstance(val, bool):
            return val
        if isinstance(val, (int, float)):
            return bool(val)
        if isinstance(val, str):
            low = val.strip().lower()
            if low in ("true", "1", "yes", "on") or low in tuple(t.lower() for t in true_labels):
                return True
            if low in ("false", "0", "no", "off") or low in tuple(f.lower() for f in false_labels):
                return False
    return None


def load_bot_settings():
    try:
        if not os.path.exists(BOT_SETTINGS_PATH):
            return
        with open(BOT_SETTINGS_PATH, "r", encoding="utf-8") as sf:
            data = json.load(sf)
        if not isinstance(data, dict):
            return
        stream_val = data.get("stream_upload")
        stream_opt = _parse_bool_setting(data, "stream_upload_opt", true_labels=("Media",), false_labels=("Document",))
        if stream_val in ("Media", "Document"):
            BOT.Setting.stream_upload = stream_val
            BOT.Options.stream_upload = (stream_val == "Media")
        elif stream_opt is not None:
            BOT.Options.stream_upload = stream_opt
            BOT.Setting.stream_upload = "Media" if stream_opt else "Document"

        is_split = _parse_bool_setting(
            data, "is_split", "is_split_opt", "split_video",
            true_labels=("Split Videos",), false_labels=("Zip Videos",),
        )
        if is_split is not None:
            BOT.Options.is_split = is_split
            BOT.Setting.split_video = "Split Videos" if is_split else "Zip Videos"

        convert_video = _parse_bool_setting(
            data, "convert_video", "convert_video_opt", "convert_video_label",
            true_labels=("Yes",), false_labels=("No",),
        )
        if convert_video is not None:
            BOT.Options.convert_video = convert_video
            BOT.Setting.convert_video = "Yes" if convert_video else "No"

        video_out = data.get("video_out") or data.get("video_out_opt")
        if video_out in ("mp4", "mkv"):
            BOT.Options.video_out = video_out

        convert_quality = _parse_bool_setting(
            data, "convert_quality", "convert_quality_opt", "convert_quality_label",
            true_labels=("High",), false_labels=("Low",),
        )
        if convert_quality is not None:
            BOT.Options.convert_quality = convert_quality
            BOT.Setting.convert_quality = "High" if convert_quality else "Low"

        if data.get("caption"):
            BOT.Setting.caption = str(data["caption"])
        caption_tag = data.get("caption_tag") or data.get("caption_opt")
        if caption_tag:
            BOT.Options.caption = str(caption_tag)
        if "prefix" in data:
            BOT.Setting.prefix = str(data["prefix"])
        if "suffix" in data:
            BOT.Setting.suffix = str(data["suffix"])
        if "custom_name" in data:
            BOT.Options.custom_name = str(data["custom_name"])
        if "zip_pswd" in data:
            BOT.Options.zip_pswd = str(data["zip_pswd"])
        if "unzip_pswd" in data:
            BOT.Options.unzip_pswd = str(data["unzip_pswd"])
    except Exception as e:
        logging.warning(f"Failed loading bot_settings.json: {e}")


def _kill_task_proc(task):
    if task.proc:
        try:
            os.killpg(task.proc.pid, signal.SIGKILL)
        except Exception:
            try:
                task.proc.kill()
            except Exception:
                pass

TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.demonii.com:1337/announce",
    "http://tracker.qu.ax:6969/announce",
    "udp://tracker.skynetcloud.site:6969/announce",
    "udp://tracker.ducks.party:1984/announce",
    "udp://tracker-udp.gbitt.info:80/announce",
    "udp://tracker.tryhackx.org:6969/announce",
    "udp://tracker.nyaa.vc:6969/announce",
    "udp://tracker.corpscorp.online:80/announce",
    "udp://explodie.org:6969/announce",
    "udp://tracker.bittor.pw:1337/announce",
    "udp://tracker.gmi.gd:6969/announce",
    "udp://tracker.dler.org:6969/announce",
    "udp://tracker2.dler.org:80/announce",
    "http://tracker.dler.com:6969/announce",
    "http://tracker.renfei.net:8080/announce",
    "udp://tracker.farted.net:6969/announce",
    "udp://tracker.peerfect.org:6969/announce",
    "udp://open.tracker.cl:1337/announce",
    "udp://tracker.openbittorrent.com:6969/announce",
    "udp://opentracker.i2p.rocks:6969/announce",
    "http://tracker.openbittorrent.com:80/announce",
    "udp://tracker.tiny-vps.com:6969/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://bt1.archive.org:6969/announce",
    "udp://bt2.archive.org:6969/announce",
    "udp://p4p.arenabg.com:1337/announce"
]

def format_time(seconds):
    if seconds is None or seconds < 0:
        return '0s'
    seconds = int(seconds)
    d = seconds // 86400
    h = (seconds % 86400) // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if d > 0:
        return f'{d}d{h}h{m}m{s}s'
    elif h > 0:
        return f'{h}h{m}m{s}s'
    elif m > 0:
        return f'{m}m{s}s'
    else:
        return f'{s}s'

def format_size(num_bytes):
    if num_bytes is None:
        return '0B'
    try:
        num_bytes = float(num_bytes)
    except Exception:
        return '0B'
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if num_bytes < 1024.0 or unit == 'TB':
            return f'{num_bytes:.2f}{unit}' if unit != 'B' else f'{int(num_bytes)}B'
        num_bytes /= 1024.0

def get_progress_bar_str(percentage, length=12):
    try:
        percentage = float(percentage)
    except Exception:
        percentage = 0.0
    percentage = max(0.0, min(100.0, percentage))
    total_steps = length * 4
    step = int(round(percentage / 100.0 * total_steps))
    full = step // 4
    rem = step % 4
    chars = ['○', '◔', '◑', '◕']
    res = '⬤' * min(full, length)
    if full < length:
        res += chars[rem]
        res += '○' * (length - full - 1)
    return res[:length]

def get_task_preview_name(link: str) -> str:
    if 'magnet:' in link.lower():
        import urllib.parse
        try:
            parsed = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
            if 'dn' in parsed and parsed['dn']:
                return clean_filename(urllib.parse.unquote_plus(parsed['dn'][0]))
            if 'xt' in parsed and parsed['xt']:
                return 'Torrent-' + parsed['xt'][0].split(':')[-1][:12]
        except Exception:
            pass
        return 'Torrent Download'
    if 'pixeldrain' in link.lower():
        px = re.search(r'(?:cdn\d*\.pixeldrain\.eu\.cc/(?:zip/|dzip/)?|pixeldrain\.[^/]+/(?:u|api/file|d|l)/)([a-zA-Z0-9_-]+)', link)
        if px:
            fid = px.group(1)
            try:
                req = urllib.request.Request(f'https://pixeldrain.com/api/file/{fid}/info', headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=1.2) as resp:
                    import json
                    info = json.loads(resp.read().decode('utf-8'))
                    if info.get('name'):
                        return clean_filename(info['name'])
            except Exception:
                pass
            return f'Pixeldrain-{fid}'
    try:
        import urllib.parse
        path_name = os.path.basename(urllib.parse.urlsplit(link).path)
        if path_name and '.' in path_name:
            return clean_filename(urllib.parse.unquote(path_name))
    except Exception:
        pass
    return clean_filename(os.path.basename(link.rstrip('/')) or link[:40])

def escape_html(text: str) -> str:
    if not text:
        return ""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def parse_duration_val(val):
    if not val:
        return 0
    s = str(val).strip()
    if ':' in s:
        parts = s.split(':')
        if len(parts) == 3:
            try: return int(float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2]))
            except Exception: pass
        elif len(parts) == 2:
            try: return int(float(parts[0]) * 60 + float(parts[1]))
            except Exception: pass
    try: return int(float(s))
    except Exception: return 0

def get_video_metadata(fpath):
    width, height, duration = 1280, 720, 0
    try:
        cmd = [
            'ffprobe', '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,duration,tags:format=duration,tags',
            '-of', 'json', fpath
        ]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
        if r.returncode == 0 and r.stdout:
            data = json.loads(r.stdout)
            streams = data.get('streams', [])
            if streams:
                w = streams[0].get('width')
                h = streams[0].get('height')
                if w and int(w) > 0: width = int(w)
                if h and int(h) > 0: height = int(h)
                d = parse_duration_val(streams[0].get('duration'))
                if d > 0: duration = d
                if duration <= 0:
                    tags = streams[0].get('tags', {})
                    for k in ['DURATION', 'DURATION-eng', 'duration', 'Duration']:
                        if k in tags:
                            d = parse_duration_val(tags[k])
                            if d > 0:
                                duration = d
                                break
            if duration <= 0:
                fmt = data.get('format', {})
                d = parse_duration_val(fmt.get('duration'))
                if d > 0: duration = d
                else:
                    tags = fmt.get('tags', {})
                    for k in ['DURATION', 'DURATION-eng', 'duration', 'Duration']:
                        if k in tags:
                            d = parse_duration_val(tags[k])
                            if d > 0:
                                duration = d
                                break
    except Exception as e:
        logging.warning(f"Metadata probe error for {fpath}: {e}")

    if duration <= 0 and os.path.exists(fpath):
        fsize = os.path.getsize(fpath)
        duration = max(60, int(fsize / (800 * 1024)))

    return width, height, duration

def get_video_duration(fpath):
    _, _, duration = get_video_metadata(fpath)
    return duration

def generate_thumbnail(video_path, work_dir, duration=0, vid_width=1280, vid_height=720):
    try:
        os.makedirs(work_dir, exist_ok=True)
        thumb_out = os.path.join(work_dir, f"thumb_{uuid.uuid4().hex[:8]}.jpg")

        # 1. Custom thumbnail check
        source_thumb = None
        if os.path.exists(CUSTOM_THUMB) and os.path.getsize(CUSTOM_THUMB) > 0:
            source_thumb = CUSTOM_THUMB
        elif os.path.exists(Paths.THMB_PATH) and os.path.getsize(Paths.THMB_PATH) > 0:
            source_thumb = Paths.THMB_PATH

        if source_thumb:
            try:
                from PIL import Image
                with Image.open(source_thumb) as img:
                    img = img.convert("RGB")
                    img.thumbnail((320, 320))
                    img.save(thumb_out, "JPEG", quality=92)
                if os.path.exists(thumb_out) and os.path.getsize(thumb_out) > 0:
                    return thumb_out
            except Exception as e:
                logging.warning(f"Custom thumbnail processing error: {e}")

        # 2. Smart scene poster extraction (avoiding black opening frames)
        if duration <= 0:
            fsize = os.path.getsize(video_path) if os.path.exists(video_path) else 0
            duration = max(180, int(fsize / (800 * 1024)))

        # Candidate seek ratios deep into the movie
        if duration > 120:
            candidates = [
                int(duration * 0.25),
                int(duration * 0.40),
                int(duration * 0.15),
                int(duration * 0.60),
                int(duration * 0.30)
            ]
            candidates = [max(60, min(duration - 30, c)) for c in candidates]
        else:
            candidates = [max(3, int(duration * r)) for r in [0.25, 0.50, 0.75, 0.10]]

        from PIL import Image, ImageStat
        best_candidate_path = None
        best_score = -1.0

        for seek_sec in candidates:
            tmp_frame = os.path.join(work_dir, f"cand_{seek_sec}_{uuid.uuid4().hex[:6]}.jpg")
            cmd = ['ffmpeg', '-y', '-ss', str(seek_sec), '-i', video_path, '-vframes', '1', '-q:v', '2', tmp_frame]
            r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            if r.returncode == 0 and os.path.exists(tmp_frame) and os.path.getsize(tmp_frame) > 0:
                try:
                    with Image.open(tmp_frame) as im:
                        im_gray = im.convert('L')
                        stat = ImageStat.Stat(im_gray)
                        mean_b = stat.mean[0]
                        var_b = stat.var[0]
                        score = var_b if mean_b >= 25 else 0.0

                        if mean_b >= 30 and var_b >= 100:
                            best_candidate_path = tmp_frame
                            break
                        elif score > best_score:
                            best_score = score
                            best_candidate_path = tmp_frame
                except Exception:
                    pass

        if not best_candidate_path or not os.path.exists(best_candidate_path):
            safe_seek = max(10, min(120, int(duration * 0.2)))
            cmd_fb = ['ffmpeg', '-y', '-ss', str(safe_seek), '-i', video_path, '-vframes', '1', '-q:v', '2', thumb_out]
            subprocess.run(cmd_fb, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            if os.path.exists(thumb_out) and os.path.getsize(thumb_out) > 0:
                best_candidate_path = thumb_out

        if best_candidate_path and os.path.exists(best_candidate_path):
            try:
                from PIL import Image
                with Image.open(best_candidate_path) as img:
                    img = img.convert("RGB")
                    img.thumbnail((320, 320))
                    img.save(thumb_out, "JPEG", quality=92)
                return thumb_out
            except Exception as e:
                logging.warning(f"Poster optimization error: {e}")
                return best_candidate_path

    except Exception as e:
        logging.warning(f"generate_thumbnail error: {e}")
    return None

async def auto_delete_msg(m, delay=4):
    try:
        await asyncio.sleep(delay)
        await m.delete()
    except Exception:
        pass

async def auto_delete_completed_msg(m, delay=60):
    global COMPLETED_MSG
    try:
        await asyncio.sleep(delay)
        await m.delete()
    except Exception:
        pass
    finally:
        if COMPLETED_MSG == m:
            COMPLETED_MSG = None

async def safe_send_media(send_func, *args, **kwargs):
    target = kwargs.get('chat_id', DUMP_ID)
    try:
        return await send_func(*args, **kwargs)
    except Exception as e:
        if target != OWNER:
            logging.error(f'Dump channel delivery failed: {e}. Falling back to OWNER.')
            kwargs['chat_id'] = OWNER
            return await send_func(*args, **kwargs)
        raise e

class Task:
    def __init__(self, task_id, source, mode="leech", task_type="normal", custom_name="", zip_pswd="", unzip_pswd="", select_files="", user_name="User", user_id=None):
        self.id = task_id
        self.source = source
        self.mode = mode
        self.task_type = task_type
        self.custom_name = custom_name
        self.zip_pswd = zip_pswd
        self.unzip_pswd = unzip_pswd
        self.select_files = select_files
        self.batch_info = ""
        self.user_name = user_name
        self.user_id = user_id

        self.name = custom_name or get_task_preview_name(source)
        self.status = "Download"
        self.done = "0B"
        self.total = "0B"
        self.speed = "0B/s"
        self.eta = "-"
        self.percentage = 0.0
        self.start_time = datetime.now()

        is_tor = is_torrent_source(source)
        self.is_torrent = is_tor
        self.engine = "qBit v5.2.4" if is_tor else "Aria2c"
        self.seeders = None
        self.leechers = None

        self.work_dir = f"/content/Telegram-Leecher/WORK_{self.id}"
        self.meta_dir = f"{self.work_dir}/meta"
        self.down_dir = f"{self.work_dir}/Downloads"
        self.temp_zpath = f"{self.work_dir}/Leeched_Files"
        self.temp_unzip = f"{self.work_dir}/Unzipped_Files"

        self.proc = None
        self.async_task = None
        self.cancelled = False
        self.upload_start = None
        self.error = ""

def format_task_entry(idx, task):
    pbar = get_progress_bar_str(task.percentage, 12)
    past = format_time((datetime.now() - task.start_time).total_seconds())
    mode_tag = "#Leech"
    if task.task_type == "zip":
        mode_tag = "#Zip"
    elif task.task_type == "unzip":
        mode_tag = "#Unzip"

    lines = [
        f"{idx}. {escape_html(task.name)}",
        f"╭ Task By {escape_html(task.user_name)}" + (f" ( #ID{task.user_id} )" if task.user_id else ""),
        f"┊ [{pbar}] {task.percentage:.2f}%",
        f"┊ Status   : {task.status}",
    ]
    if task.batch_info:
        lines.append(f"┊ Batch    : {escape_html(task.batch_info)}")
    lines.extend([
        f"┊ Done     : {task.done}",
        f"┊ Total    : {task.total}",
        f"┊ Speed    : {task.speed}",
        f"┊ ETA      : {task.eta}",
        f"┊ Past     : {past}"
    ])
    if task.status in ("Metadata", "Download") and (task.is_torrent or task.seeders is not None):
        s = task.seeders if task.seeders is not None else 0
        l = task.leechers if task.leechers is not None else 0
        lines.append(f"┊ Seeders  : {s}")
        lines.append(f"┊ Leechers : {l}")
    lines.append(f"┊ Engine   : {task.engine}")
    lines.append(f"╰ Mode     : {mode_tag}")
    lines.append(f"⋗ Stop : /c4_{task.id}")
    return "\n".join(lines)

def format_bot_stats():
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/content')
    uptime_sec = int(time.time() - BOT_START_TIME)
    up_str = format_time(uptime_sec)
    return (
        "⌬ <b>𝗕𝗢𝗧 𝗦𝗧𝗔𝗧𝗦</b>\n"
        f"╭ CPU  : {cpu}%\n"
        f"┊ RAM  : {mem.percent}%\n"
        f"┊ FREE : {format_size(disk.free)}\n"
        f"╰ UP   : {up_str}"
    )


def is_torrent_source(src: str) -> bool:
    if not src:
        return False
    s = src.strip()
    low = s.lower()
    if "magnet:" in low or low.startswith("bc://bt/"):
        return True
    path_part = low.split("?", 1)[0].split("#", 1)[0]
    if path_part.endswith(".torrent"):
        return True
    if os.path.isfile(s) and low.endswith(".torrent"):
        return True
    return False

def extract_select_option(text: str):
    if not text:
        return "", ""
    pat = re.compile(r'(?:^|\s)(?:-s|--select(?:-file)?)(?:=|\s+)([0-9]+(?:\s*,\s*[0-9]+|\s*-\s*[0-9]+)*)(?=\s|$)', re.IGNORECASE)
    found = ""
    def _repl(m):
        nonlocal found
        found = re.sub(r'\s+', '', m.group(1))
        return " " if m.group(0).startswith((" ", "\t")) else ""
    cleaned_lines = []
    for line in text.splitlines():
        nl = pat.sub(_repl, line).strip()
        if nl:
            cleaned_lines.append(nl)
    return "\n".join(cleaned_lines), found

def parse_select_spec(spec: str, valid_indices: set):
    if not spec or not valid_indices:
        return sorted(valid_indices)
    selected = []
    seen = set()
    max_idx = max(valid_indices)
    for token in spec.split(','):
        token = token.strip()
        if not token:
            continue
        if '-' in token:
            parts = token.split('-', 1)
            try:
                a, b = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            lo, hi = min(a, b), max(a, b)
            lo = max(1, lo)
            hi = min(max_idx, hi)
            for idx in range(lo, hi + 1):
                if idx in valid_indices and idx not in seen:
                    seen.add(idx)
                    selected.append(idx)
        else:
            try:
                idx = int(token)
            except ValueError:
                continue
            if idx in valid_indices and idx not in seen:
                seen.add(idx)
                selected.append(idx)
    return selected

def format_select_ranges(indices) -> str:
    if not indices:
        return ""
    nums = sorted(set(int(i) for i in indices))
    ranges = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
        else:
            ranges.append(f"{start}-{prev}" if start != prev else str(start))
            start = prev = n
    ranges.append(f"{start}-{prev}" if start != prev else str(start))
    return ",".join(ranges)

def inject_trackers_into_magnet(link, trackers):
    if not link or not link.lower().startswith("magnet:?"):
        return link
    import urllib.parse
    existing = set(re.findall(r'tr=([^&]+)', link, re.IGNORECASE))
    extra = []
    for tr in trackers:
        encoded = urllib.parse.quote(tr, safe='')
        if encoded not in existing and tr not in existing:
            extra.append(f"tr={encoded}")
    if extra:
        sep = "&" if "?" in link else "?"
        return link + sep + "&".join(extra)
    return link

def build_aria2_torrent_flags():
    trackers_arg = f"--bt-tracker={','.join(TRACKERS)}"
    return [
        '--seed-time=0',
        '--bt-stop-timeout=300',
        '--bt-tracker-connect-timeout=5',
        '--bt-tracker-timeout=5',
        '--bt-tracker-interval=30',
        '--enable-dht=true',
        '--enable-dht6=true',
        '--dht-listen-port=6881-6999',
        '--dht-entry-point=dht.transmissionbt.com:6881',
        '--dht-entry-point=router.bittorrent.com:6881',
        '--dht-entry-point=router.utorrent.com:6881',
        '--dht-file-path=/content/dht.dat',
        '--dht-file-path6=/content/dht6.dat',
        '--enable-peer-exchange=true',
        '--bt-enable-lpd=true',
        '--bt-max-peers=256',
        '--bt-request-peer-speed-limit=0',
        '--bt-min-crypto-level=plain',
        '--bt-require-crypto=false',
        '--peer-id-prefix=-qB4520-',
        '--user-agent=qBittorrent/4.5.2',
        '--listen-port=6881-6999',
        '--bt-max-open-files=1000',
        trackers_arg,
    ]

async def run_aria2_cmd(task, cmd, is_tor=True):
    task.proc = proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT
    )

    err_lines = []
    while True:
        if task.cancelled:
            try:
                proc.kill()
            except Exception:
                pass
            try:
                await proc.wait()
            except Exception:
                pass
            return False

        line = await proc.stdout.readline()
        if not line:
            break

        line_text = line.decode('utf-8', errors='ignore').strip()
        if not line_text:
            continue

        if any(w in line_text.lower() for w in ["error", "exception", "status:", "failed"]):
            err_lines.append(line_text)
            if len(err_lines) > 5:
                err_lines.pop(0)

        size_match = re.search(r'(\d+(?:\.\d+)?[a-zA-Z]+)/(\d+(?:\.\d+)?[a-zA-Z]+)(?:\((\d+)%\))?', line_text)
        speed_match = re.search(r'DL:(\S+)', line_text)
        eta_match = re.search(r'ETA:(\S+)', line_text)
        seeds_match = re.search(r'SD:(\d+)', line_text)
        conns_match = re.search(r'CN:(\d+)', line_text)

        if size_match:
            task.done = size_match.group(1).replace('i', '')
            task.total = size_match.group(2).replace('i', '')
            pct_str = size_match.group(3)
            if pct_str:
                task.percentage = float(pct_str)
        if speed_match:
            sp = speed_match.group(1).replace('i', '')
            task.speed = sp if sp.endswith('/s') else sp + '/s'
        if eta_match:
            task.eta = eta_match.group(1)
        if seeds_match:
            task.seeders = int(seeds_match.group(1))
        if conns_match:
            task.leechers = int(conns_match.group(1))

    await proc.wait()
    if proc.returncode != 0:
        err_str = " ".join(err_lines)
        if re.search(r'(?i)(?:status[:=\s]+|http(?:/\d\.\d)?\s+)403\b|errorcode=22\b', err_str):
            if "pixeldrain" in task.source.lower():
                task.error = "Pixeldrain rate-limited / captcha required for this file (hotlinking restricted)."
            else:
                task.error = "Server returned HTTP 403 Forbidden (access denied or rate limit exceeded)."
        elif re.search(r'(?i)(?:status[:=\s]+|http(?:/\d\.\d)?\s+)404\b', err_str):
            task.error = "Server returned HTTP 404 Not Found (link broken or file deleted)."
        elif "errorcode=9" in err_str.lower():
            task.error = "Disk full / insufficient storage on VM."
        elif "errorcode=7" in err_str.lower() and is_tor:
            task.error = "Torrent download timed out (0 seeders / dead swarm)."
        elif err_lines:
            task.error = err_lines[-1][:120]
        else:
            task.error = f"Download failed (aria2c exit code {proc.returncode})."
        return False

    return True

async def fetch_torrent_metadata(task, meta_dir):
    os.makedirs(meta_dir, exist_ok=True)
    for fn in os.listdir(meta_dir):
        if fn.endswith(".torrent"):
            try:
                os.remove(os.path.join(meta_dir, fn))
            except Exception:
                pass

    src = task.source.strip()
    if os.path.isfile(src):
        dst = os.path.join(meta_dir, "source.torrent")
        shutil.copy2(src, dst)
        return dst

    if src.lower().startswith(("http://", "https://")):
        task.status = "Metadata"
        cmd = [
            'aria2c',
            '-x4', '-s4',
            '--max-tries=5',
            '--retry-wait=2',
            '--console-log-level=notice',
            '--allow-overwrite=true',
            '--auto-file-renaming=false',
            '--header=User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            '-d', meta_dir,
            '-o', 'source.torrent',
            src
        ]
        ok = await run_aria2_cmd(task, cmd, is_tor=False)
        if not ok:
            return None
        dst = os.path.join(meta_dir, "source.torrent")
        return dst if os.path.isfile(dst) and os.path.getsize(dst) > 0 else None

    task.status = "Metadata"
    link = inject_trackers_into_magnet(src, TRACKERS)
    cmd = [
        'aria2c',
        '--summary-interval=1',
        '--console-log-level=notice',
        '--allow-overwrite=true',
        '--auto-file-renaming=false',
        '--bt-metadata-only=true',
        '--bt-save-metadata=true',
        '-d', meta_dir,
    ] + build_aria2_torrent_flags() + [link]

    ok = await run_aria2_cmd(task, cmd, is_tor=True)
    if task.cancelled or not ok:
        return None

    torrents = [
        os.path.join(meta_dir, f)
        for f in os.listdir(meta_dir)
        if f.lower().endswith(".torrent") and os.path.isfile(os.path.join(meta_dir, f))
    ]
    if not torrents:
        task.error = task.error or "Torrent metadata could not be saved."
        return None
    return torrents[0]

async def parse_aria2_torrent_files(torrent_path):
    proc = await asyncio.create_subprocess_exec(
        'aria2c', '-S', torrent_path,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    out_b, _ = await proc.communicate()
    if proc.returncode != 0 or not out_b:
        return "", []
    text = out_b.decode('utf-8', errors='ignore')
    tor_name = ""
    files = []
    cur = None
    in_files = False
    for raw_line in text.splitlines():
        line = raw_line.rstrip("\r\n")
        if not in_files:
            if line.startswith("Name: "):
                tor_name = clean_filename(line[6:].strip())
            elif line.strip() == "Files:":
                in_files = True
            continue
        m_idx = re.match(r'^\s*(\d+)\|(.*)$', line)
        if m_idx:
            if cur is not None:
                files.append(cur)
            rel_p = os.path.normpath(m_idx.group(2).strip())
            cur = {"idx": int(m_idx.group(1)), "path": rel_p, "size": 0}
            continue
        if cur is not None:
            m_sz = re.match(r'^\s*\|\s*.*\(([0-9,]+)\)\s*$', line)
            if m_sz:
                try:
                    cur["size"] = int(m_sz.group(1).replace(",", ""))
                except ValueError:
                    pass
    if cur is not None:
        files.append(cur)

    real_files = []
    for f in files:
        norm_slash = f["path"].replace("\\", "/")
        parts = [p for p in norm_slash.split("/") if p]
        if any(p.startswith("____padding_file") or p == ".pad" for p in parts):
            continue
        real_files.append(f)
    return tor_name, real_files

def compute_batch_budget(free_bytes: int, task_type: str) -> int:
    ratio = 0.35 if task_type in ("zip", "unzip") else 0.45
    cap = 32 * (1024 ** 3) if task_type in ("zip", "unzip") else 45 * (1024 ** 3)
    return max(4 * (1024 ** 3), min(cap, int(free_bytes * ratio)))

async def task_download(task, source_override=None, select_spec=None):
    link = source_override or task.source
    is_tor = is_torrent_source(link)

    cmd = [
        'aria2c',
        '-x16',
        '-s16',
        '-j16',
        '--min-split-size=10M',
        '--summary-interval=1',
        '--max-tries=5',
        '--retry-wait=2',
        '--console-log-level=notice',
        '--disk-cache=64M',
        '--file-allocation=falloc',
        '--allow-overwrite=true',
        '--auto-file-renaming=false',
        '-d', task.down_dir
    ]

    if is_tor:
        link = inject_trackers_into_magnet(link, TRACKERS)
        cmd.extend(build_aria2_torrent_flags())
        if select_spec:
            cmd.extend([f'--select-file={select_spec}', '--bt-remove-unselected-file=true'])
    else:
        cmd.extend([
            '--max-connection-per-server=16',
            '--split=16',
            '--content-disposition-default-utf8=true',
            '--header=User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        ])

    cmd.append(link)
    return await run_aria2_cmd(task, cmd, is_tor=is_tor)

async def task_split_video(task, file_path):
    split_dir = os.path.join(task.temp_zpath, f"sp_{uuid.uuid4().hex[:6]}")
    os.makedirs(split_dir, exist_ok=True)
    filename = os.path.basename(file_path)
    just_name, extension = os.path.splitext(filename)
    total_size = os.path.getsize(file_path)
    MAX_TG_BYTES = 2097152000
    MIN_PART_BYTES = int(1.90 * 1024 * 1024 * 1024)
    TARGET_PART_BYTES = 1975 * 1024 * 1024
    MAX_SAFE_BYTES = 1990 * 1024 * 1024

    total_duration = float(await asyncio.to_thread(get_video_duration, file_path))
    if total_duration <= 0:
        total_duration = max(60.0, float(int((total_size * 8) / (3 * 1024 * 1024))))

    temp_pattern = os.path.join(split_dir, f"split.part%03d{extension}")

    def clear_temp_zpath():
        for f in os.listdir(split_dir):
            fp = os.path.join(split_dir, f)
            if os.path.isfile(fp):
                try: os.remove(fp)
                except Exception: pass

    def list_temp_files():
        return natsorted([
            os.path.join(split_dir, f)
            for f in os.listdir(split_dir)
            if os.path.isfile(os.path.join(split_dir, f))
        ])

    def get_avg_split_points(target_bytes):
        bytes_per_sec = total_size / total_duration
        part_dur = target_bytes / bytes_per_sec
        points = []
        curr = part_dur
        while curr < total_duration - 15:
            points.append(round(curr, 2))
            curr += part_dur
        if not points:
            points = [round(total_duration / 2, 2)]
        return points

    async def probe_keyframes():
        keyframes = []
        try:
            proc = await asyncio.create_subprocess_exec(
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "packet=pts_time,dts_time,pos,flags",
                "-of", "compact=p=0", file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL
            )
            while True:
                line = await proc.stdout.readline()
                if not line:
                    break
                kv = {}
                for item in line.decode("utf-8", "ignore").strip().split("|"):
                    if "=" in item:
                        k, v = item.split("=", 1)
                        kv[k] = v
                if "K" not in kv.get("flags", ""):
                    continue
                ts_s = kv.get("pts_time")
                if not ts_s or ts_s == "N/A":
                    ts_s = kv.get("dts_time")
                pos_s = kv.get("pos")
                if not ts_s or ts_s == "N/A" or not pos_s or pos_s == "N/A":
                    continue
                try:
                    ts_val = float(ts_s)
                    pos_val = int(pos_s)
                    if ts_val >= 0 and pos_val >= 0:
                        keyframes.append((ts_val, pos_val))
                except ValueError:
                    continue
            await proc.wait()
        except Exception:
            pass
        keyframes.sort(key=lambda x: x[0])
        return keyframes

    def get_vbr_split_points(keyframes, target_bytes, max_safe_bytes):
        if len(keyframes) < 10:
            return get_avg_split_points(target_bytes)
        points = []
        prev_pos = 0
        prev_kf = None
        for ts, pos in keyframes:
            if ts <= 1.0 or ts >= total_duration - 1.0:
                prev_kf = (ts, pos)
                continue
            if total_size - prev_pos <= max_safe_bytes:
                break
            if pos - prev_pos >= target_bytes:
                if pos - prev_pos > max_safe_bytes and prev_kf and prev_kf[1] > prev_pos and prev_kf[0] > 1.0:
                    chosen_ts, chosen_pos = prev_kf
                else:
                    chosen_ts, chosen_pos = ts, pos
                if not points or chosen_ts > points[-1] + 1.0:
                    points.append(round(chosen_ts, 3))
                    prev_pos = chosen_pos
            prev_kf = (ts, pos)
        if not points:
            return get_avg_split_points(target_bytes)
        return points

    def refine_split_points(prev_pts, sizes, keyframes, target_bytes):
        if len(sizes) != len(prev_pts) + 1 or total_duration <= 0:
            return None
        bounds = [0.0] + [float(t) for t in prev_pts] + [total_duration]
        segs = []
        cum = 0
        for i, sz in enumerate(sizes):
            t0, t1 = bounds[i], bounds[i + 1]
            if t1 > t0 and sz > 0:
                segs.append((t0, t1, cum, cum + sz))
                cum += sz
        if not segs or cum <= target_bytes:
            return None

        kf_times = [k[0] for k in keyframes] if keyframes else []

        def snap_kf(t_est, min_t):
            if not kf_times:
                return round(t_est, 3)
            best = min(kf_times, key=lambda kt: abs(kt - t_est))
            if best <= min_t + 1.0 or best >= total_duration - 1.0:
                return round(t_est, 3)
            return round(best, 3)

        new_pts = []
        last_cut_cum = 0
        next_target = target_bytes
        for t0, t1, c0, c1 in segs:
            while c1 >= next_target and (cum - last_cut_cum) > MAX_SAFE_BYTES:
                frac = (next_target - c0) / max(1, (c1 - c0))
                t_est = t0 + frac * (t1 - t0)
                min_t = new_pts[-1] if new_pts else 1.0
                chosen = snap_kf(t_est, min_t)
                if chosen > min_t + 1.0 and chosen < total_duration - 1.0:
                    new_pts.append(chosen)
                last_cut_cum = next_target
                next_target += target_bytes
        if not new_pts or new_pts == [round(float(x), 3) for x in prev_pts]:
            return None
        return new_pts

    async def run_mkvmerge_split():
        clear_temp_zpath()
        mkv_pattern = os.path.join(split_dir, f"split.part{extension}")
        cmd = [
            "mkvmerge", "-q",
            "--title", "",
            "--split", "size:1975m",
            "-o", mkv_pattern,
            file_path
        ]
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, start_new_session=True)
        task.proc = proc
        await proc.wait()
        files = list_temp_files()
        ok = (
            proc.returncode in (0, 1)
            and len(files) > 1
            and all(0 < os.path.getsize(f) <= MAX_TG_BYTES for f in files)
        )
        return ok, files, proc.returncode

    async def run_segment_split(split_pts, mode="all"):
        clear_temp_zpath()
        times_str = ",".join(str(p) for p in split_pts)

        cmd = ["ffmpeg", "-y", "-i", file_path]
        if mode == "all":
            cmd.extend(["-map", "0:v?", "-map", "0:a?", "-map", "0:s?", "-map", "0:t?"])
            cmd.extend(["-c", "copy"])
        elif mode == "mp4_movtext":
            cmd.extend(["-map", "0:v?", "-map", "0:a?", "-map", "0:s?"])
            cmd.extend(["-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text"])
        else:
            cmd.extend(["-map", "0:v?", "-map", "0:a?"])
            cmd.extend(["-c", "copy"])

        cmd.extend([
            "-map_metadata", "0",
            "-metadata", "title=",
            "-f", "segment",
            "-segment_start_number", "1",
            "-segment_times", times_str,
            "-reset_timestamps", "1",
            temp_pattern
        ])
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, start_new_session=True)
        task.proc = proc
        await proc.wait()

        files = list_temp_files()
        ok = (proc.returncode == 0 and len(files) > 1 and all(0 < os.path.getsize(f) <= MAX_TG_BYTES for f in files))
        return ok, files, proc.returncode

    success = False
    split_files = []
    retcode = -1
    primary_pts = None

    # 1. Exact byte-size Matroska splitting via mkvmerge (guarantees ~1.93 GB per full part)
    if extension.lower() == ".mkv" and shutil.which("mkvmerge"):
        success, split_files, retcode = await run_mkvmerge_split()

    # 2. VBR keyframe-position FFmpeg splitting with iterative size refinement
    if not success:
        keyframes = await probe_keyframes()
        primary_pts = get_vbr_split_points(keyframes, TARGET_PART_BYTES, MAX_SAFE_BYTES)
        success, split_files, retcode = await run_segment_split(primary_pts, mode="all")

        # Refine if any part overshot MAX_TG_BYTES or any non-final part is below 1.90 GB
        cur_pts = primary_pts
        for _ in range(2):
            if retcode != 0 or not split_files:
                break
            sizes = [os.path.getsize(f) for f in split_files]
            oversized = any(s > MAX_TG_BYTES for s in sizes)
            undersized = len(sizes) > 1 and any(s < MIN_PART_BYTES for s in sizes[:-1])
            if not oversized and not undersized:
                break
            adj_target = 1955 * 1024 * 1024 if oversized else TARGET_PART_BYTES
            next_pts = refine_split_points(cur_pts, sizes, keyframes, adj_target)
            if not next_pts:
                break
            cur_pts = next_pts
            success, split_files, retcode = await run_segment_split(cur_pts, mode="all")

        # 3. If VBR or attachment overhead still caused a segment > MAX_TG_BYTES, step down safely
        if not success and retcode == 0 and split_files and any(os.path.getsize(f) > MAX_TG_BYTES for f in split_files):
            for step_target in (1946 * 1024 * 1024, 1900 * 1024 * 1024):
                step_pts = get_vbr_split_points(keyframes, step_target, step_target + 15 * 1024 * 1024)
                success, split_files, retcode = await run_segment_split(step_pts, mode="all")
                if success:
                    break

        # 4. Last-resort equal division if keyframes/attachments prevented byte-targeted slicing
        if not success and retcode == 0 and split_files and any(os.path.getsize(f) > MAX_TG_BYTES for f in split_files):
            num_parts = max(2, math.ceil(total_size / (1900 * 1024 * 1024))) + 1
            part_dur = total_duration / num_parts
            eq_pts = [round(part_dur * i, 2) for i in range(1, num_parts)]
            success, split_files, retcode = await run_segment_split(eq_pts, mode="all")

        # 5. Subtitle codec compatibility fallbacks
        if not success and retcode != 0 and extension.lower() == ".mp4":
            success, split_files, retcode = await run_segment_split(primary_pts, mode="mp4_movtext")

        if not success and retcode != 0:
            success, split_files, retcode = await run_segment_split(primary_pts, mode="no_subs")

    # 6. Final fallback to streaming binary chunk splitting at 1975 MB (bounded 8 MB RAM buffer)
    if not success:
        clear_temp_zpath()
        chunk_size = TARGET_PART_BYTES
        buf_size = 8 * 1024 * 1024
        with open(file_path, "rb") as f_in:
            idx = 1
            while True:
                c_path = os.path.join(split_dir, f"{just_name}.part{idx:03d}{extension}")
                written = 0
                with open(c_path, "wb") as f_out:
                    while written < chunk_size:
                        to_read = min(buf_size, chunk_size - written)
                        buf = f_in.read(to_read)
                        if not buf:
                            break
                        f_out.write(buf)
                        written += len(buf)
                if written == 0:
                    try:
                        os.remove(c_path)
                    except Exception:
                        pass
                    break
                idx += 1
        split_files = list_temp_files()

    # Rename split.partNNN.ext (ffmpeg) or split.part-NNN.ext (mkvmerge) -> {just_name}.partNNN.ext
    for sf in split_files:
        bn = os.path.basename(sf)
        m_mkv = re.match(r'^split\.part-(\d+)(\.[^.]+)?$', bn)
        if m_mkv:
            part_num = int(m_mkv.group(1))
            part_ext = m_mkv.group(2) or extension
            bn = f"{just_name}.part{part_num:03d}{part_ext}"
        elif bn.startswith("split.part"):
            bn = f"{just_name}{bn[len('split'):]}"
        sf_name = clean_filename(bn)
        target_sf = os.path.join(split_dir, sf_name)
        if sf != target_sf:
            try:
                os.rename(sf, target_sf)
                sf = target_sf
            except Exception:
                pass
        if sf.lower().endswith(".mkv"):
            try:
                await asyncio.to_thread(
                    subprocess.run,
                    ["mkvpropedit", sf, "--edit", "info", "--set", f"title={sf_name}"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                pass

    split_files = list_temp_files()

    try:
        os.remove(file_path)
    except Exception:
        pass
    return split_files

def _extract_7z_error(stdout_b: bytes, stderr_b: bytes, max_len: int = 220) -> str:
    combined = (stderr_b or b"").decode("utf-8", errors="ignore") + "\n" + (stdout_b or b"").decode("utf-8", errors="ignore")
    lines = [
        ln.strip()
        for ln in combined.splitlines()
        if ln.strip() and not ln.strip().startswith(("7-Zip", "p7zip", "Copyright", "Scanning", "Creating archive", "Add new data"))
    ]
    if not lines:
        return ""
    msg = " | ".join(lines[-3:])
    return msg[:max_len]

def _clear_dir_files(dir_path: str):
    try:
        for f in os.listdir(dir_path):
            fp = os.path.join(dir_path, f)
            if os.path.isfile(fp) or os.path.islink(fp):
                try:
                    os.remove(fp)
                except Exception:
                    pass
    except Exception:
        pass

async def _run_7z_archive(task, fmt: str, out_archive: str, files: list, password: str = "", volume: str = "1980m"):
    cmd = ["7z", "a", "-mx=0", f"-t{fmt}"]
    if password:
        cmd.append(f"-p{password}")
    if volume:
        cmd.append(f"-v{volume}")
    cmd.append("--")
    cmd.append(out_archive)
    cmd.extend(files)

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )
    task.proc = proc
    stdout_b, stderr_b = await proc.communicate()
    err_detail = _extract_7z_error(stdout_b, stderr_b)
    return proc.returncode, err_detail

class _SplitVolumeWriter:
    def __init__(self, base_path: str, max_part_bytes: int):
        self.base_path = base_path
        self.max_part_bytes = max_part_bytes
        self.part_idx = 0
        self.part_written = 0
        self.total_written = 0
        self.fh = None
        self.parts = []
        self._open_next()

    def _open_next(self):
        if self.fh is not None:
            self.fh.close()
        self.part_idx += 1
        part_path = f"{self.base_path}.{self.part_idx:03d}"
        self.fh = open(part_path, "wb")
        self.parts.append(part_path)
        self.part_written = 0

    def tell(self) -> int:
        return self.total_written

    def write(self, data: bytes):
        if not data:
            return
        mv = memoryview(data)
        pos = 0
        n = len(mv)
        while pos < n:
            if self.part_written >= self.max_part_bytes:
                self._open_next()
            space = self.max_part_bytes - self.part_written
            chunk = mv[pos:pos + space]
            self.fh.write(chunk)
            clen = len(chunk)
            self.part_written += clen
            self.total_written += clen
            pos += clen

    def close(self):
        if self.fh is not None:
            self.fh.close()
            self.fh = None

def _write_split_zip_stored(files: list, zip_dir: str, out_name: str, part_bytes: int = 1980 * 1024 * 1024, cancel_cb=None) -> list:
    import struct, zlib, time as _time
    ZIP64_LIMIT = 0xFFFFFFFF
    CHUNK = 8 * 1024 * 1024
    base_zip = os.path.join(zip_dir, f"{out_name}.zip")
    writer = _SplitVolumeWriter(base_zip, part_bytes)
    cd_entries = []
    try:
        for fp in files:
            if cancel_cb and cancel_cb():
                raise RuntimeError("Task cancelled")
            fsize = os.path.getsize(fp)
            crc = 0
            with open(fp, "rb") as rf:
                while True:
                    if cancel_cb and cancel_cb():
                        raise RuntimeError("Task cancelled")
                    buf = rf.read(CHUNK)
                    if not buf:
                        break
                    crc = zlib.crc32(buf, crc)
            crc &= 0xFFFFFFFF

            lt = _time.localtime(os.path.getmtime(fp))
            dos_year = max(1980, lt.tm_year)
            dos_time = (lt.tm_hour << 11) | (lt.tm_min << 5) | (lt.tm_sec // 2)
            dos_date = ((dos_year - 1980) << 9) | (lt.tm_mon << 5) | lt.tm_mday

            entry_name = os.path.basename(fp).encode("utf-8")
            local_offset = writer.tell()
            need_zip64_size = fsize >= ZIP64_LIMIT
            need_zip64_offset = local_offset >= ZIP64_LIMIT
            ver_needed = 45 if (need_zip64_size or need_zip64_offset) else 20
            flag = 0x0800  # UTF-8 filename, exact sizes & CRC in local header

            if need_zip64_size:
                lfh_extra = struct.pack("<HHQQ", 0x0001, 16, fsize, fsize)
                lfh_csize = ZIP64_LIMIT
                lfh_usize = ZIP64_LIMIT
            else:
                lfh_extra = b""
                lfh_csize = fsize
                lfh_usize = fsize

            lfh = struct.pack(
                "<IHHHHHIIIHH",
                0x04034B50, ver_needed, flag, 0,
                dos_time, dos_date, crc, lfh_csize, lfh_usize,
                len(entry_name), len(lfh_extra),
            )
            writer.write(lfh)
            writer.write(entry_name)
            writer.write(lfh_extra)

            with open(fp, "rb") as rf:
                while True:
                    if cancel_cb and cancel_cb():
                        raise RuntimeError("Task cancelled")
                    buf = rf.read(CHUNK)
                    if not buf:
                        break
                    writer.write(buf)

            cd_entries.append((entry_name, ver_needed, flag, dos_time, dos_date, crc, fsize, local_offset))

        cd_offset = writer.tell()
        cd_size = 0
        for entry_name, ver_needed, flag, dos_time, dos_date, crc, fsize, local_offset in cd_entries:
            z64_fields = []
            if fsize >= ZIP64_LIMIT:
                z64_fields.append(fsize)
                z64_fields.append(fsize)
                cd_csize = ZIP64_LIMIT
                cd_usize = ZIP64_LIMIT
            else:
                cd_csize = fsize
                cd_usize = fsize
            if local_offset >= ZIP64_LIMIT:
                z64_fields.append(local_offset)
                cd_loff = ZIP64_LIMIT
            else:
                cd_loff = local_offset

            if z64_fields:
                cd_extra = struct.pack("<HH", 0x0001, 8 * len(z64_fields)) + b"".join(struct.pack("<Q", v) for v in z64_fields)
            else:
                cd_extra = b""

            cdh = struct.pack(
                "<IHHHHHHIIIHHHHHII",
                0x02014B50, 45, ver_needed, flag, 0,
                dos_time, dos_date, crc, cd_csize, cd_usize,
                len(entry_name), len(cd_extra), 0, 0, 0, 0, cd_loff,
            )
            writer.write(cdh)
            writer.write(entry_name)
            writer.write(cd_extra)
            cd_size += len(cdh) + len(entry_name) + len(cd_extra)

        num_entries = len(cd_entries)
        need_zip64_eocd = (
            num_entries >= 0xFFFF
            or cd_size >= ZIP64_LIMIT
            or cd_offset >= ZIP64_LIMIT
        )
        if need_zip64_eocd:
            z64_eocd_offset = writer.tell()
            z64_eocd = struct.pack(
                "<IQHHIIQQQQ",
                0x06064B50, 44, 45, 45, 0, 0,
                num_entries, num_entries, cd_size, cd_offset,
            )
            z64_loc = struct.pack("<IIQI", 0x07064B50, 0, z64_eocd_offset, 1)
            writer.write(z64_eocd)
            writer.write(z64_loc)

        eocd = struct.pack(
            "<IHHHHIIH",
            0x06054B50, 0, 0,
            min(num_entries, 0xFFFF), min(num_entries, 0xFFFF),
            min(cd_size, ZIP64_LIMIT), min(cd_offset, ZIP64_LIMIT), 0,
        )
        writer.write(eocd)
        writer.close()
        return writer.parts
    except Exception:
        writer.close()
        _clear_dir_files(zip_dir)
        raise

async def task_archive_zip(task, files):
    existing_files = [f for f in (files or []) if os.path.isfile(f)]
    if not existing_files:
        task.error = "No files available to archive."
        return []
    zip_dir = os.path.join(task.temp_zpath, f"zip_{uuid.uuid4().hex[:6]}")
    os.makedirs(zip_dir, exist_ok=True)
    first_name = os.path.splitext(os.path.basename(existing_files[0]))[0]
    out_name = (task.custom_name or BOT.Options.custom_name or first_name).strip().rstrip(".") or "archive"
    effective_pswd = task.zip_pswd or BOT.Options.zip_pswd

    total_bytes = sum(os.path.getsize(f) for f in existing_files)
    try:
        free_bytes = shutil.disk_usage(zip_dir).free
    except Exception:
        free_bytes = 0
    if free_bytes and free_bytes < total_bytes + (256 * 1024 * 1024):
        task.error = f"Insufficient disk space to archive ({format_size(free_bytes)} free, need ~{format_size(total_bytes)})."
        logging.error(task.error)
        return []

    # Unencrypted: use pure-Python streaming ZIP64 STORE splitter directly.
    # Guarantees uncompressed .zip.001, .zip.002, ... parts that stream natively in Teleflix
    # and avoids p7zip-full's multi-volume -tzip exit code 2 bug on large files.
    if not effective_pswd:
        try:
            task.engine = "Zip64-Store"
            split_files = await asyncio.to_thread(
                _write_split_zip_stored,
                existing_files,
                zip_dir,
                out_name,
                1980 * 1024 * 1024,
                lambda: task.cancelled,
            )
            if task.cancelled:
                return []
            if split_files:
                for f in existing_files:
                    try:
                        os.remove(f)
                    except Exception:
                        pass
                return natsorted(split_files)
        except Exception as e:
            if task.cancelled:
                return []
            logging.warning(f"Streaming Zip64-Store failed for '{out_name}' ({e}); falling back to 7z...")
            _clear_dir_files(zip_dir)

    attempts = [
        ("zip", os.path.join(zip_dir, f"{out_name}.zip")),
        ("7z", os.path.join(zip_dir, f"{out_name}.7z")),
    ]
    last_rc = None
    last_err = ""
    zip_err = ""

    for fmt, out_archive in attempts:
        if task.cancelled:
            return []
        _clear_dir_files(zip_dir)
        rc, err_detail = await _run_7z_archive(task, fmt, out_archive, existing_files, password=effective_pswd, volume="1980m")
        if task.cancelled:
            return []
        split_files = [
            os.path.join(zip_dir, f)
            for f in os.listdir(zip_dir)
            if os.path.isfile(os.path.join(zip_dir, f))
        ]
        if rc == 0 and split_files:
            if fmt != "zip":
                logging.warning(f"7z -tzip failed ({zip_err}); succeeded with -t7z fallback ({len(split_files)} part(s)).")
            for f in existing_files:
                try:
                    os.remove(f)
                except Exception:
                    pass
            return natsorted(split_files)
        last_rc = rc
        last_err = err_detail or "no error output"
        if fmt == "zip":
            zip_err = f"rc={rc}: {last_err}"
            logging.warning(f"7z -tzip failed for '{out_name}' ({zip_err}); retrying with -t7z...")
        else:
            logging.error(f"7z -t7z fallback failed for '{out_name}' (rc={rc}: {last_err})")

    free_txt = f", free disk={format_size(free_bytes)}" if free_bytes else ""
    task.error = f"7z archive failed (exit code {last_rc}{free_txt}): {last_err}"
    return []

async def task_extract(task, files):
    os.makedirs(task.temp_unzip, exist_ok=True)
    effective_pswd = task.unzip_pswd or BOT.Options.unzip_pswd
    failed = False
    for f in files:
        cmd = ["7z", "x", "-y"]
        if effective_pswd:
            cmd.append(f"-p{effective_pswd}")
        cmd.extend([f"-o{task.temp_unzip}", f])
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
        task.proc = proc
        stdout_b, stderr_b = await proc.communicate()
        if proc.returncode != 0:
            failed = True
            err_detail = _extract_7z_error(stdout_b, stderr_b)
            suffix = f": {err_detail}" if err_detail else " (wrong password or corrupt archive?)"
            task.error = f"7z extract failed for '{os.path.basename(f)}' (exit code {proc.returncode}){suffix}"
            logging.error(task.error)
            continue
        try: os.remove(f)
        except Exception: pass
    extracted = []
    for root, _, f_list in os.walk(task.temp_unzip):
        for f in f_list:
            extracted.append(os.path.join(root, f))
    if not extracted and failed:
        return []
    return natsorted(extracted)

def _compose_upload_name(filename: str, pref: str, suff: str) -> str:
    cleaned = clean_filename(os.path.basename(filename))
    if not pref and not suff:
        return cleaned
    # Keep split suffixes (.part001.mkv, .zip.001, .7z.001, .001) intact at the end
    m_split = re.search(r'(\.part\d+(?:\.[^.]+)?|\.(?:zip|7z|rar)\.\d{3}|\.\d{3})$', cleaned, flags=re.IGNORECASE)
    if m_split:
        stem = cleaned[:m_split.start()]
        tail = m_split.group(1)
        return clean_filename(f"{pref}{stem}{suff}{tail}")
    raw_base, raw_ext = os.path.splitext(cleaned)
    composed = f"{pref}{raw_base}{suff}{raw_ext}"
    return clean_filename(composed) if composed else cleaned

async def task_upload(task, files):
    for f in natsorted(files):
        if task.cancelled:
            return
        pref = (BOT.Setting.prefix or "").strip()
        suff = (BOT.Setting.suffix or "").strip()
        fname = _compose_upload_name(f, pref, suff)
        target_f = os.path.join(os.path.dirname(f), fname)
        if f != target_f:
            try:
                os.rename(f, target_f)
                f = target_f
            except Exception:
                pass

        if f.lower().endswith('.mkv'):
            try:
                await asyncio.to_thread(
                    subprocess.run,
                    ['mkvpropedit', f, '--edit', 'info', '--set', f'title={fname}'],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                pass
        fsize = os.path.getsize(f)
        task.total = format_size(fsize)
        task.done = "0B"
        task.percentage = 0.0
        task.upload_start = time.time()

        def upload_progress(current, total):
            now = time.time()
            elapsed = max(1.0, now - task.upload_start)
            speed_bps = current / elapsed
            rem = max(0, total - current)
            task.done = format_size(current)
            task.total = format_size(total)
            task.speed = format_size(speed_bps) + "/s"
            task.percentage = (current / total) * 100.0 if total > 0 else 0.0
            task.eta = format_time(int(rem / speed_bps)) if speed_bps > 0 else "-"

        safe_fname = escape_html(fname)
        cap_tag = (BOT.Options.caption or "b").lower()
        if cap_tag in ("code", "b", "i", "u"):
            styled_name = f"<{cap_tag}>{safe_fname}</{cap_tag}>"
        else:
            styled_name = safe_fname
        caption = f"🎬 {styled_name}\n📦 <code>{format_size(fsize)}</code>"
        ext = os.path.splitext(f)[1].lower()
        VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".ts", ".m4v", ".flv", ".wmv", ".m2ts", ".mpg", ".mpeg"}
        is_vid = (fileType(f) == "video" or ext in VIDEO_EXTS) and (BOT.Setting.stream_upload == "Media")
        target_chat = DUMP_ID if DUMP_ID else OWNER

        thmb_path = None
        if is_vid:
            width, height, duration = await asyncio.to_thread(get_video_metadata, f)
            thmb_path = await asyncio.to_thread(generate_thumbnail, f, task.work_dir, duration, width, height)
            try:
                await safe_send_media(
                    colab_bot.send_video,
                    chat_id=target_chat,
                    video=f,
                    caption=caption,
                    file_name=fname,
                    thumb=thmb_path,
                    duration=duration,
                    width=width,
                    height=height,
                    supports_streaming=True,
                    progress=upload_progress
                )
            except Exception as e:
                logging.warning(f"send_video failed ({e}). Fallback to send_document.")
                await safe_send_media(
                    colab_bot.send_document,
                    chat_id=target_chat,
                    document=f,
                    caption=caption,
                    file_name=fname,
                    thumb=thmb_path,
                    progress=upload_progress
                )
        else:
            if os.path.exists(CUSTOM_THUMB) and os.path.getsize(CUSTOM_THUMB) > 0:
                thmb_path = CUSTOM_THUMB
            elif os.path.exists(Paths.THMB_PATH) and os.path.getsize(Paths.THMB_PATH) > 0:
                thmb_path = Paths.THMB_PATH
            await safe_send_media(
                colab_bot.send_document,
                chat_id=target_chat,
                document=f,
                caption=caption,
                file_name=fname,
                thumb=thmb_path,
                progress=upload_progress
            )

        # Immediately reclaim disk space after each uploaded file inside task.work_dir
        try:
            if f.startswith(task.work_dir) and os.path.exists(f):
                os.remove(f)
        except Exception:
            pass
        try:
            if thmb_path and thmb_path.startswith(task.work_dir) and os.path.exists(thmb_path):
                os.remove(thmb_path)
        except Exception:
            pass

def _collect_downloaded_files(down_dir, expected_rel_paths=None):
    all_files = []
    for root, _, files in os.walk(down_dir):
        norm_root = root.replace("\\", "/")
        if "____padding_file" in norm_root or "/.pad" in norm_root:
            continue
        for fn in files:
            if fn.endswith(".aria2"):
                continue
            fp = os.path.join(root, fn)
            if os.path.isfile(fp):
                all_files.append(fp)

    if expected_rel_paths:
        expected_set = {os.path.normpath(p) for p in expected_rel_paths}
        matched = [
            fp for fp in all_files
            if os.path.normpath(os.path.relpath(fp, down_dir)) in expected_set
        ]
        if matched:
            return natsorted(matched)
    return natsorted(all_files)

def _reset_batch_dirs(task):
    for d in (task.down_dir, task.temp_zpath, task.temp_unzip):
        try:
            if os.path.exists(d):
                shutil.rmtree(d, ignore_errors=True)
        except Exception:
            pass
        os.makedirs(d, exist_ok=True)

async def _process_and_upload_downloaded(task, downloaded_files, keep_torrent_name=False):
    if not downloaded_files:
        logging.error(f"No files downloaded for task {task.name}")
        err_msg = task.error or "No files were downloaded (empty payload or dead transfer)."
        try:
            fail_txt = f"❌ <b>Download Failed:</b> <code>{escape_html(task.name)}</code>\n\n⚠️ <b>Reason:</b> {escape_html(err_msg)}"
            await colab_bot.send_message(
                chat_id=task.user_id or OWNER,
                text=fail_txt,
                disable_web_page_preview=True
            )
        except Exception:
            pass
        return False

    if not task.custom_name and not keep_torrent_name:
        main_f = os.path.basename(downloaded_files[0])
        task.name = clean_filename(main_f)

    renamed_files = []
    for fp in downloaded_files:
        fn = os.path.basename(fp)
        cfn = clean_filename(fn)
        nfp = os.path.join(os.path.dirname(fp), cfn)
        if fp != nfp and cfn and not os.path.exists(nfp):
            try:
                os.rename(fp, nfp)
                renamed_files.append(nfp)
            except Exception:
                renamed_files.append(fp)
        else:
            renamed_files.append(fp)
    downloaded_files = renamed_files

    files_to_upload = []
    MAX_TG_BYTES = 2097152000
    if task.task_type == "zip":
        task.status = "Zipping"
        task.engine = "7z"
        files_to_upload = await task_archive_zip(task, downloaded_files)
    else:
        if task.task_type == "unzip":
            task.status = "Extracting"
            task.engine = "7z"
            candidate_files = await task_extract(task, downloaded_files)
        else:
            candidate_files = downloaded_files

        for fp in candidate_files:
            if task.cancelled:
                return False
            if not os.path.exists(fp):
                continue
            fsize = os.path.getsize(fp)
            ftype = fileType(fp)
            if fsize > MAX_TG_BYTES:
                if ftype == "video" and BOT.Options.is_split:
                    task.status = "Splitting"
                    task.engine = "FFmpeg"
                    splits = await task_split_video(task, fp)
                    files_to_upload.extend(splits)
                else:
                    # "Zip Videos" mode (is_split=False) or non-video > 2000 MiB:
                    # archive into -v1980m .zip.001, .zip.002, ... parts.
                    task.status = "Zipping"
                    task.engine = "7z"
                    splits = await task_archive_zip(task, [fp])
                    files_to_upload.extend(splits)
            else:
                files_to_upload.append(fp)

    if task.cancelled:
        return False

    if not files_to_upload:
        await _notify_task_failure(task, task.error or "Processing produced no uploadable files.")
        return False

    task.status = "Upload"
    task.engine = "DzGram v2.3.36"
    await task_upload(task, files_to_upload)
    return True

async def _notify_task_failure(task, err_msg):
    try:
        fail_txt = f"❌ <b>Download Failed:</b> <code>{escape_html(task.name)}</code>\n\n⚠️ <b>Reason:</b> {escape_html(err_msg)}"
        await colab_bot.send_message(
            chat_id=task.user_id or OWNER,
            text=fail_txt,
            disable_web_page_preview=True
        )
    except Exception:
        pass

async def process_task(task):
    try:
        os.makedirs(task.meta_dir, exist_ok=True)
        _reset_batch_dirs(task)

        if task.is_torrent:
            torrent_path = await fetch_torrent_metadata(task, task.meta_dir)
            if task.cancelled:
                return
            if torrent_path:
                tor_name, all_files = await parse_aria2_torrent_files(torrent_path)
                if all_files:
                    if not task.custom_name and tor_name:
                        task.name = tor_name

                    target_files = all_files
                    if task.select_files:
                        valid_set = {f["idx"] for f in all_files}
                        chosen = parse_select_spec(task.select_files, valid_set)
                        if not chosen:
                            await _notify_task_failure(
                                task,
                                f"No torrent files matched selection '{task.select_files}' (torrent has {len(all_files)} files)."
                            )
                            return
                        chosen_set = set(chosen)
                        target_files = [f for f in all_files if f["idx"] in chosen_set]

                    total_target_bytes = sum(f["size"] for f in target_files)
                    free_bytes = shutil.disk_usage('/content').free
                    needs_batching = len(target_files) > 1 and total_target_bytes > int(free_bytes * 0.60)

                    if needs_batching:
                        init_budget = compute_batch_budget(free_bytes, task.task_type)
                        est_batches = max(2, math.ceil(total_target_bytes / max(1, init_budget)))
                        try:
                            info_txt = (
                                "📦 <b>Auto-Batch Torrent Mode Active</b>\n\n"
                                f"🎬 <b>Torrent »</b> <code>{escape_html(task.name)}</code>\n"
                                f"📁 <b>Selected Files »</b> <code>{len(target_files)} files ({format_size(total_target_bytes)})</code>\n"
                                f"💾 <b>VM Free Space »</b> <code>{format_size(free_bytes)}</code>\n"
                                f"🔄 <b>Batch Plan »</b> <code>~{est_batches} batches (≤ {format_size(init_budget)}/batch)</code>\n\n"
                                "<i>Each batch downloads, uploads to Telegram, then clears disk before starting the next.</i>"
                            )
                            info_msg = await colab_bot.send_message(
                                chat_id=task.user_id or OWNER,
                                text=info_txt,
                                disable_web_page_preview=True
                            )
                            asyncio.create_task(auto_delete_msg(info_msg, 10))
                        except Exception:
                            pass

                        remaining = list(target_files)
                        batch_num = 0
                        while remaining:
                            if task.cancelled:
                                return

                            free_now = shutil.disk_usage('/content').free
                            wait_cycles = 0
                            while free_now < 6 * (1024 ** 3) and len(ACTIVE_TASKS) > 1 and wait_cycles < 36:
                                if task.cancelled:
                                    return
                                task.status = "Waiting Disk"
                                await asyncio.sleep(5)
                                free_now = shutil.disk_usage('/content').free
                                wait_cycles += 1

                            if free_now < 2 * (1024 ** 3):
                                await _notify_task_failure(task, f"Insufficient VM free space ({format_size(free_now)}) to continue torrent batching.")
                                return

                            budget = compute_batch_budget(free_now, task.task_type)
                            batch = []
                            batch_bytes = 0
                            for item in remaining:
                                if not batch:
                                    if item["size"] > free_now - 2 * (1024 ** 3):
                                        await _notify_task_failure(
                                            task,
                                            f"Single file '{os.path.basename(item['path'])}' ({format_size(item['size'])}) exceeds VM free space ({format_size(free_now)})."
                                        )
                                        return
                                    batch.append(item)
                                    batch_bytes += item["size"]
                                elif batch_bytes + item["size"] <= budget:
                                    batch.append(item)
                                    batch_bytes += item["size"]
                                else:
                                    break

                            rem_total = sum(x["size"] for x in remaining)
                            rem_batches = max(1, math.ceil(rem_total / max(1, budget)))
                            batch_num += 1
                            total_est = max(batch_num, batch_num - 1 + rem_batches)

                            task.batch_info = f"Batch {batch_num}/{total_est} ({len(batch)} files, {format_size(batch_bytes)})"
                            task.status = "Download"
                            task.engine = "qBit v5.2.4"
                            task.done = "0B"
                            task.total = format_size(batch_bytes)
                            task.speed = "0B/s"
                            task.eta = "-"
                            task.percentage = 0.0
                            task.seeders = None
                            task.leechers = None

                            _reset_batch_dirs(task)
                            select_arg = format_select_ranges([x["idx"] for x in batch])
                            success = await task_download(task, source_override=torrent_path, select_spec=select_arg)
                            if task.cancelled:
                                return
                            if not success:
                                err_msg = task.error or f"Torrent download failed during {task.batch_info}."
                                await _notify_task_failure(task, err_msg)
                                return

                            batch_files = _collect_downloaded_files(task.down_dir, [x["path"] for x in batch])
                            ok_up = await _process_and_upload_downloaded(task, batch_files, keep_torrent_name=True)
                            if task.cancelled or not ok_up:
                                return

                            _reset_batch_dirs(task)
                            remaining = remaining[len(batch):]

                        return

                    # Single-batch torrent (fits safely on disk, optionally with -s selection)
                    select_arg = format_select_ranges([x["idx"] for x in target_files]) if task.select_files else None
                    if select_arg:
                        task.batch_info = f"Selected {len(target_files)}/{len(all_files)} files ({format_size(total_target_bytes)})"
                    task.status = "Download"
                    task.engine = "qBit v5.2.4"
                    task.done = "0B"
                    task.total = format_size(total_target_bytes)
                    task.percentage = 0.0
                    success = await task_download(task, source_override=torrent_path, select_spec=select_arg)
                    if task.cancelled:
                        return
                    if not success:
                        await _notify_task_failure(task, task.error or "Torrent download failed.")
                        return

                    expected_rels = [x["path"] for x in target_files] if select_arg else None
                    downloaded_files = _collect_downloaded_files(task.down_dir, expected_rels)
                    await _process_and_upload_downloaded(task, downloaded_files, keep_torrent_name=(len(target_files) > 1))
                    return
            else:
                await _notify_task_failure(task, task.error or "Failed to fetch torrent metadata (0 seeders / invalid link).")
                return

        # Standard non-torrent or metadata-parse fallback path
        task.status = "Download"
        success = await task_download(task)
        if task.cancelled:
            return
        if not success:
            err_msg = task.error or "Server error (HTTP 403 Forbidden / 404 Not Found / Rate limit)."
            await _notify_task_failure(task, err_msg)
            return

        downloaded_files = _collect_downloaded_files(task.down_dir)
        await _process_and_upload_downloaded(task, downloaded_files, keep_torrent_name=False)

    except Exception as e:
        logging.error(f"Error in task {task.name}: {e}")
        try:
            err_desc = str(e)[:150]
            err_txt = f"❌ <b>Task Error:</b> <code>{escape_html(task.name)}</code>\n\n⚠️ <b>Details:</b> <code>{escape_html(err_desc)}</code>"
            await colab_bot.send_message(
                chat_id=task.user_id or OWNER,
                text=err_txt,
                disable_web_page_preview=True
            )
        except Exception:
            pass
    finally:
        try:
            if os.path.exists(task.work_dir):
                shutil.rmtree(task.work_dir, ignore_errors=True)
        except Exception:
            pass
        try:
            if isinstance(task.source, str) and task.source.startswith("/content/Telegram-Leecher/torrents/") and os.path.exists(task.source):
                os.remove(task.source)
        except Exception:
            pass
        ACTIVE_TASKS.pop(task.id, None)
        await check_and_start_next_task()

async def run_task_wrapper(task):
    try:
        await process_task(task)
    except Exception as e:
        logging.error(f"Task wrapper error: {e}")
    finally:
        if task.id in ACTIVE_TASKS:
            del ACTIVE_TASKS[task.id]
        try:
            if os.path.exists(task.work_dir):
                shutil.rmtree(task.work_dir, ignore_errors=True)
        except Exception:
            pass
        await check_and_start_next_task()

async def check_and_start_next_task():
    while len(ACTIVE_TASKS) < MAX_CONCURRENT_TASKS and TASK_QUEUE:
        next_t = TASK_QUEUE.pop(0)
        ACTIVE_TASKS[next_t.id] = next_t
        next_t.async_task = asyncio.create_task(run_task_wrapper(next_t))

async def enqueue_or_start(task):
    ensure_status_loop()
    if len(ACTIVE_TASKS) < MAX_CONCURRENT_TASKS:
        ACTIVE_TASKS[task.id] = task
        task.async_task = asyncio.create_task(run_task_wrapper(task))
    else:
        TASK_QUEUE.append(task)

async def status_updater_loop():
    global STATUS_MSG, COMPLETED_MSG
    last_text = ""
    while True:
        try:
            await asyncio.sleep(3.5)
            if not ACTIVE_TASKS:
                if STATUS_MSG:
                    old_status = STATUS_MSG
                    STATUS_MSG = None
                    COMPLETED_MSG = old_status
                    last_text = ""
                    try:
                        await old_status.edit_text("✅ <b>All download and upload tasks completed!</b>", reply_markup=None)
                        asyncio.create_task(auto_delete_completed_msg(old_status, 60))
                    except Exception:
                        pass
                continue

            if COMPLETED_MSG:
                try:
                    await COMPLETED_MSG.delete()
                except Exception:
                    pass
                COMPLETED_MSG = None

            text = "<b>Powered By Downloader Zone</b>\n\n"
            entries = []
            for idx, task in enumerate(list(ACTIVE_TASKS.values()), 1):
                entries.append(format_task_entry(idx, task))
            text += "\n\n".join(entries)

            if TASK_QUEUE:
                text += f"\n\n⏳ <b>Queued Tasks ({len(TASK_QUEUE)}):</b>"
                for idx, q in enumerate(TASK_QUEUE[:4], 1):
                    text += f"\n{idx}. <code>{escape_html(q.name[:45])}</code>"
                if len(TASK_QUEUE) > 4:
                    text += f"\n<i>...and {len(TASK_QUEUE) - 4} more waiting</i>"

            text += "\n\n" + format_bot_stats()

            if text == last_text:
                continue

            kb = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🛑 Stop All Tasks", callback_data="cancel_all"),
                    InlineKeyboardButton("📈 Stats", callback_data="stats_menu")
                ]
            ])

            if STATUS_MSG is None:
                STATUS_MSG = await colab_bot.send_message(
                    chat_id=OWNER,
                    text=text,
                    reply_markup=kb,
                    disable_web_page_preview=True
                )
                last_text = text
            else:
                try:
                    await STATUS_MSG.edit_text(
                        text=text,
                        reply_markup=kb,
                        disable_web_page_preview=True
                    )
                    last_text = text
                except Exception as e:
                    err_str = str(e)
                    if "MESSAGE_NOT_MODIFIED" in err_str:
                        last_text = text
                    elif "FloodWait" in err_str or "FLOOD_WAIT" in err_str:
                        wait_sec = getattr(e, "value", 4)
                        await asyncio.sleep(float(wait_sec) + 1.0)
                    elif "Message to edit not found" in err_str or "MESSAGE_ID_INVALID" in err_str:
                        STATUS_MSG = await colab_bot.send_message(
                            chat_id=OWNER,
                            text=text,
                            reply_markup=kb,
                            disable_web_page_preview=True
                        )
                        last_text = text
        except Exception as ex:
            logging.error(f"Status loop exception: {ex}")

HELP_TEXT = (
    "🤖 <b>Google Colab Telegram-Leecher (Downloader Zone Edition)</b>\n\n"
    "⚡ <b>Concurrent Leech & Download:</b>\n"
    "• <code>/leech &lt;link&gt;</code> — Download & upload media to Telegram\n"
    "• <code>/leech &lt;link&gt; -s 1-60</code> — Select specific torrent file indices\n"
    "• <code>/zip &lt;link&gt;</code> — Download & compress into a Zip archive\n"
    "• <code>/unzip &lt;link&gt;</code> — Download & extract archive contents\n"
    "• <i>Auto-Batch Torrents</i> — Torrents larger than free disk auto-download & upload in safe batches!\n"
    "• <i>Direct Link</i> — Simply paste any magnet, .torrent file/URL, or direct link!\n"
    "• <i>Simultaneous Downloads</i> — Send multiple links together; up to 4 run concurrently!\n\n"
    "⚙️ <b>Task Control:</b>\n"
    "• <code>/c4_&lt;id&gt;</code> or <code>/cancel &lt;id&gt;</code> — Stop specific active task\n"
    "• <code>/cancel</code> — Stop active task or choose from active menu\n"
    "• <code>/cancelall</code> — Cancel all active and queued tasks\n"
    "• <code>/status</code> — View real-time status of all tasks\n\n"
    "🖼️ <b>Custom Thumbnail:</b>\n"
    "• <code>/setthumb</code> — Reply to a photo to set video thumbnail\n"
    "• <code>/showthumb</code> — View currently active thumbnail\n"
    "• <code>/clearthumb</code> — Revert to automatic video keyframe\n\n"
    "📈 <b>Diagnostics:</b>\n"
    "• <code>/stats</code> — Colab VM CPU, RAM, & Disk usage\n"
    "• <code>/ping</code> — Bot latency check"
)

HELP_KEYBOARD = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu"),
        InlineKeyboardButton("📈 VM Stats", callback_data="stats_menu"),
    ],
    [
        InlineKeyboardButton("🏓 Ping", callback_data="ping_menu"),
        InlineKeyboardButton("❌ Close", callback_data="close"),
    ]
])

@colab_bot.on_message(filters.command("start") & filters.private & OWNER_FILTER)
async def start(client, message):
    try:
        await message.delete()
    except Exception:
        pass
    text = (
        "<b>Hey There! 👋🏼 Google Colab Telegram-Leecher</b>\n\n"
        "⚡ <b>Simultaneous Cloud Transloader & Leech Bot:</b>\n"
        "• Send or reply with any <b>Magnet Link</b>, <b>.torrent File</b>, or <b>Direct URL</b>.\n"
        "• Downloads and uploads multiple files <b>simultaneously</b> with Downloader Zone real-time UI!\n\n"
        "📖 Tap <b>Commands Menu</b> below or type <code>/help</code> to view all commands."
    )
    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📖 Commands Menu", callback_data="help_menu"),
            InlineKeyboardButton("📈 VM Stats", callback_data="stats_menu"),
        ],
        [
            InlineKeyboardButton("🏓 Ping", callback_data="ping_menu"),
            InlineKeyboardButton("❌ Close", callback_data="close"),
        ]
    ])
    await message.reply_text(text=text, reply_markup=kb, quote=True)

def parse_source_lines(raw_text: str):
    entries = []
    global_sel = ""
    for raw_line in (raw_text or "").splitlines():
        s_line = raw_line.strip()
        if not s_line:
            continue
        cleaned, sel = extract_select_option(s_line)
        if not cleaned and sel:
            global_sel = sel
            continue
        entries.append((cleaned or s_line, sel))
    return entries, global_sel

async def handle_links_batch(message, mode="leech", task_type="normal"):
    entries = []
    select_spec = ""
    if message.text:
        parts = message.text.split(None, 1)
        if len(parts) > 1 and parts[1].strip():
            entries, cmd_sel = parse_source_lines(parts[1])
            if cmd_sel:
                select_spec = cmd_sel
    if not entries and message.reply_to_message:
        repl = message.reply_to_message
        if repl.text:
            entries, r_sel = parse_source_lines(repl.text)
            if r_sel and not select_spec:
                select_spec = r_sel
        elif repl.caption:
            entries, r_sel = parse_source_lines(repl.caption)
            if r_sel and not select_spec:
                select_spec = r_sel
        elif repl.document and repl.document.file_name and repl.document.file_name.lower().endswith('.torrent'):
            tor_dir = "/content/Telegram-Leecher/torrents"
            os.makedirs(tor_dir, exist_ok=True)
            tor_path = os.path.join(tor_dir, f"{uuid.uuid4().hex[:6]}_{repl.document.file_name}")
            await repl.download(file_name=tor_path)
            entries.append((tor_path, ""))

    if not entries:
        await message.reply_text(f"<b>⚡ Send or Reply to a Link with /{mode}</b>\ne.g., <code>/{mode} magnet:?xt=...</code>", quote=True)
        return

    chat_id = message.chat.id
    try:
        await message.delete()
    except Exception:
        pass

    user_name = message.from_user.first_name if (message and message.from_user and message.from_user.first_name) else "Karl"
    for s_val, line_sel in entries:
        s_val = s_val.strip()
        if re.match(r'^[0-9a-fA-F]{40}$', s_val):
            s_val = 'magnet:?xt=urn:btih:' + s_val
        resolved = await asyncio.to_thread(resolve_ddl, s_val)
        t = Task(
            task_id=uuid.uuid4().hex[:12],
            source=resolved,
            mode=mode,
            task_type=task_type,
            custom_name=BOT.Options.custom_name if len(entries) == 1 else "",
            zip_pswd=BOT.Options.zip_pswd,
            unzip_pswd=BOT.Options.unzip_pswd,
            select_files=line_sel or select_spec,
            user_name=user_name,
            user_id=message.from_user.id if message and message.from_user else None
        )
        await enqueue_or_start(t)
    confirm_msg = await colab_bot.send_message(chat_id=chat_id, text=f"🚀 <b>Added {len(entries)} task(s)!</b> Live progress will update below.")
    asyncio.create_task(auto_delete_msg(confirm_msg, 4))

@colab_bot.on_message(filters.command(["leech", "tupload"]) & filters.private & OWNER_FILTER)
async def telegram_upload(client, message):
    await handle_links_batch(message, mode="leech", task_type="normal")

@colab_bot.on_message(filters.command("zip") & filters.private & OWNER_FILTER)
async def zip_command(client, message):
    await handle_links_batch(message, mode="leech", task_type="zip")

@colab_bot.on_message(filters.command("unzip") & filters.private & OWNER_FILTER)
async def unzip_command(client, message):
    await handle_links_batch(message, mode="leech", task_type="unzip")

@colab_bot.on_message(filters.regex(r'^/(?:c4|c|stop|cancel)_([0-9a-fA-F]+)') & filters.private & OWNER_FILTER)
async def stop_specific_task(client, message):
    task_id = message.matches[0].group(1).lower()
    for tid, t in list(ACTIVE_TASKS.items()):
        if tid.lower().startswith(task_id):
            t.cancelled = True
            _kill_task_proc(t)
            if t.async_task:
                t.async_task.cancel()
            del ACTIVE_TASKS[tid]
            shutil.rmtree(t.work_dir, ignore_errors=True)
            await message.reply_text(f"🛑 <b>Task Stopped:</b> <code>{escape_html(t.name)}</code>", quote=True)
            await check_and_start_next_task()
            return
    for idx, q in enumerate(TASK_QUEUE):
        if q.id.lower().startswith(task_id):
            TASK_QUEUE.pop(idx)
            await message.reply_text(f"🗑️ <b>Removed from Queue:</b> <code>{escape_html(q.name)}</code>", quote=True)
            return
    await message.reply_text("⚠️ <b>Task not found or already completed.</b>", quote=True)

@colab_bot.on_message(filters.command("cancel") & filters.private & OWNER_FILTER)
async def cancel_cmd(client, message):
    args = message.text.split(None, 1)
    if len(args) > 1 and args[1].strip():
        target_id = args[1].strip().lower()
        for tid, t in list(ACTIVE_TASKS.items()):
            if tid.lower().startswith(target_id):
                t.cancelled = True
                _kill_task_proc(t)
                if t.async_task:
                    t.async_task.cancel()
                del ACTIVE_TASKS[tid]
                shutil.rmtree(t.work_dir, ignore_errors=True)
                await message.reply_text(f"🛑 <b>Task Stopped:</b> <code>{escape_html(t.name)}</code>", quote=True)
                await check_and_start_next_task()
                return
        await message.reply_text("⚠️ <b>Task ID not found.</b>", quote=True)
        return

    if len(ACTIVE_TASKS) == 1:
        tid, t = list(ACTIVE_TASKS.items())[0]
        t.cancelled = True
        _kill_task_proc(t)
        if t.async_task:
            t.async_task.cancel()
        del ACTIVE_TASKS[tid]
        shutil.rmtree(t.work_dir, ignore_errors=True)
        await message.reply_text(f"🛑 <b>Task Stopped:</b> <code>{escape_html(t.name)}</code>", quote=True)
        await check_and_start_next_task()
    elif len(ACTIVE_TASKS) > 1:
        btn_list = []
        for tid, t in list(ACTIVE_TASKS.items()):
            btn_list.append([InlineKeyboardButton(f"❌ Stop: {t.name[:30]}", callback_data=f"stop_{tid}")])
        btn_list.append([InlineKeyboardButton("🛑 Stop All Tasks", callback_data="cancel_all")])
        await message.reply_text("<b>Select a task to cancel:</b>", reply_markup=InlineKeyboardMarkup(btn_list), quote=True)
    elif TASK_QUEUE:
        popped = TASK_QUEUE.pop(0)
        await message.reply_text(f"🗑️ <b>Removed next task from queue:</b> <code>{escape_html(popped.name)}</code>", quote=True)
    else:
        await message.reply_text("ℹ️ <b>No active or queued tasks to cancel.</b>", quote=True)

@colab_bot.on_message(filters.command("cancelall") & filters.private & OWNER_FILTER)
async def cancelall_cmd(client, message):
    TASK_QUEUE.clear()
    count = len(ACTIVE_TASKS)
    for tid, t in list(ACTIVE_TASKS.items()):
        t.cancelled = True
        _kill_task_proc(t)
        if t.async_task:
            t.async_task.cancel()
        shutil.rmtree(t.work_dir, ignore_errors=True)
    ACTIVE_TASKS.clear()
    await message.reply_text(f"🛑 <b>Cancelled all ({count}) active tasks and cleared the queue!</b>", quote=True)

@colab_bot.on_message(filters.command("status") & filters.private & OWNER_FILTER)
async def status_cmd(client, message):
    if ACTIVE_TASKS:
        text = "<b>Powered By Downloader Zone</b>\n\n"
        entries = []
        for idx, task in enumerate(list(ACTIVE_TASKS.values()), 1):
            entries.append(format_task_entry(idx, task))
        text += "\n\n".join(entries)
        if TASK_QUEUE:
            text += f"\n\n⏳ <b>Queued Tasks ({len(TASK_QUEUE)}):</b>"
            for idx, q in enumerate(TASK_QUEUE[:4], 1):
                text += f"\n{idx}. <code>{escape_html(q.name[:45])}</code>"
        text += "\n\n" + format_bot_stats()
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🛑 Stop All Tasks", callback_data="cancel_all")]
        ])
        await message.reply_text(text, reply_markup=kb, quote=True)
    else:
        await message.reply_text("💤 <b>Bot is currently idle.</b> No active or queued tasks.", quote=True)

@colab_bot.on_message(filters.command("stats") & filters.private & OWNER_FILTER)
async def stats_cmd(client, message):
    cpu = psutil.cpu_percent(interval=0.2)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/content')
    uptime_sec = int(time.time() - BOT_START_TIME)
    txt = (
        "📊 <b>Google Colab Cloud VM Stats</b>\n\n"
        f"🤖 <b>Active Tasks »</b> <code>{len(ACTIVE_TASKS)} running</code>\n"
        f"⏳ <b>Queued Tasks »</b> <code>{len(TASK_QUEUE)} waiting</code>\n"
        f"🖥️ <b>CPU Usage »</b> <code>{cpu}%</code>\n"
        f"🧠 <b>RAM »</b> <code>{sizeUnit(mem.used)} / {sizeUnit(mem.total)} ({mem.percent}%)</code>\n"
        f"💾 <b>Disk Free »</b> <code>{sizeUnit(disk.free)} / {sizeUnit(disk.total)}</code>\n"
        f"⏱️ <b>Uptime »</b> <code>{format_time(uptime_sec)}</code>"
    )
    await message.reply_text(txt, quote=True)

@colab_bot.on_message(filters.command("ping") & filters.private & OWNER_FILTER)
async def ping_cmd(client, message):
    start_t = time.time()
    msg = await message.reply_text("🏓 <b>Pong...</b>", quote=True)
    latency = int((time.time() - start_t) * 1000)
    await msg.edit_text(f"🏓 <b>Pong!</b> <code>{latency}ms</code>")

@colab_bot.on_message(filters.command("setthumb") & filters.private & OWNER_FILTER)
async def setthumb_cmd(client, message):
    if not message.reply_to_message or not message.reply_to_message.photo:
        await message.reply_text("🖼️ <b>Reply to a photo to set custom thumbnail!</b>", quote=True)
        return
    await message.reply_to_message.download(file_name=CUSTOM_THUMB)
    await message.reply_text("✅ <b>Custom thumbnail set successfully!</b>", quote=True)

@colab_bot.on_message(filters.command("showthumb") & filters.private & OWNER_FILTER)
async def showthumb_cmd(client, message):
    if os.path.exists(CUSTOM_THUMB):
        await message.reply_photo(photo=CUSTOM_THUMB, caption="🖼️ <b>Currently Active Custom Thumbnail</b>", quote=True)
    else:
        await message.reply_text("ℹ️ <b>No custom thumbnail set.</b>", quote=True)

@colab_bot.on_message(filters.command(["clearthumb", "delthumb"]) & filters.private & OWNER_FILTER)
async def clearthumb_cmd(client, message):
    if os.path.exists(CUSTOM_THUMB):
        try: os.remove(CUSTOM_THUMB)
        except Exception: pass
        await message.reply_text("🗑️ <b>Custom thumbnail removed!</b>", quote=True)
    else:
        await message.reply_text("ℹ️ <b>No custom thumbnail to remove.</b>", quote=True)

@colab_bot.on_message(filters.photo & filters.private & OWNER_FILTER)
async def handle_image(client, message):
    msg = await message.reply_text("🖼️ <b>Saving as custom thumbnail...</b>", quote=True)
    try:
        await message.download(file_name=CUSTOM_THUMB)
        await msg.edit_text("✅ <b>Custom thumbnail saved successfully!</b>")
    except Exception as e:
        await msg.edit_text(f"❌ <b>Failed to save thumbnail:</b> <code>{escape_html(str(e))}</code>")

@colab_bot.on_message(filters.command("help") & filters.private & OWNER_FILTER)
async def help_command(client, message):
    await message.reply_text(HELP_TEXT, reply_markup=HELP_KEYBOARD, quote=True)

def is_torrent_doc(_, __, m):
    return bool(m.document and m.document.file_name and m.document.file_name.lower().endswith('.torrent'))

@colab_bot.on_message(filters.create(is_torrent_doc) & filters.private & OWNER_FILTER)
async def handle_torrent_doc(client, message):
    doc = message.document
    tor_dir = "/content/Telegram-Leecher/torrents"
    os.makedirs(tor_dir, exist_ok=True)
    tor_path = os.path.join(tor_dir, f"{uuid.uuid4().hex[:6]}_{doc.file_name}")
    await message.download(file_name=tor_path)

    cap_clean, select_spec = extract_select_option(message.caption or '')
    custom_name = ''
    zip_pswd = ''
    unzip_pswd = ''
    for line in [l.strip() for l in cap_clean.splitlines() if l.strip()]:
        if line.startswith('[') and line.endswith(']') and len(line) > 2:
            custom_name = line[1:-1].strip()
        elif line.startswith('{') and line.endswith('}') and len(line) > 2:
            zip_pswd = line[1:-1].strip()
        elif line.startswith('(') and line.endswith(')') and len(line) > 2:
            unzip_pswd = line[1:-1].strip()

    chat_id = message.chat.id
    try:
        await message.delete()
    except Exception:
        pass

    user_name = message.from_user.first_name if (message and message.from_user and message.from_user.first_name) else "Karl"
    t = Task(
        task_id=uuid.uuid4().hex[:12],
        source=tor_path,
        mode="leech",
        task_type="normal",
        custom_name=custom_name or BOT.Options.custom_name,
        zip_pswd=zip_pswd or BOT.Options.zip_pswd,
        unzip_pswd=unzip_pswd or BOT.Options.unzip_pswd,
        select_files=select_spec,
        user_name=user_name,
        user_id=message.from_user.id if message and message.from_user else None
    )
    await enqueue_or_start(t)
    confirm_msg = await colab_bot.send_message(chat_id=chat_id, text="🚀 <b>Added torrent task!</b> Live progress will update below.")
    asyncio.create_task(auto_delete_msg(confirm_msg, 4))

@colab_bot.on_message(filters.create(isLink) & ~filters.photo & filters.private & OWNER_FILTER)
async def handle_url(client, message):
    entries, global_sel = parse_source_lines(message.text or '')
    if not entries:
        return

    chat_id = message.chat.id
    try:
        await message.delete()
    except Exception:
        pass

    custom_name = ''
    zip_pswd = ''
    unzip_pswd = ''
    for _ in range(3):
        if not entries:
            break
        last = entries[-1][0]
        if last.startswith('[') and last.endswith(']') and len(last) > 2:
            custom_name = last[1:-1].strip()
            entries.pop()
        elif last.startswith('{') and last.endswith('}') and len(last) > 2:
            zip_pswd = last[1:-1].strip()
            entries.pop()
        elif last.startswith('(') and last.endswith(')') and len(last) > 2:
            unzip_pswd = last[1:-1].strip()
            entries.pop()
        else:
            break

    user_name = message.from_user.first_name if (message and message.from_user and message.from_user.first_name) else "Karl"
    for link_val, line_sel in entries:
        link_val = link_val.strip()
        if re.match(r'^[0-9a-fA-F]{40}$', link_val):
            link_val = 'magnet:?xt=urn:btih:' + link_val
        resolved = await asyncio.to_thread(resolve_ddl, link_val)
        t = Task(
            task_id=uuid.uuid4().hex[:12],
            source=resolved,
            mode="leech",
            task_type="normal",
            custom_name=(custom_name if len(entries) == 1 else "") or (BOT.Options.custom_name if len(entries) == 1 else ""),
            zip_pswd=zip_pswd or BOT.Options.zip_pswd,
            unzip_pswd=unzip_pswd or BOT.Options.unzip_pswd,
            select_files=line_sel or global_sel,
            user_name=user_name,
            user_id=message.from_user.id if message and message.from_user else None
        )
        await enqueue_or_start(t)
    confirm_msg = await colab_bot.send_message(chat_id=chat_id, text=f"🚀 <b>Added {len(entries)} task(s)!</b> Live progress will update below.")
    asyncio.create_task(auto_delete_msg(confirm_msg, 4))

@colab_bot.on_message(filters.command(["settings", "setting"]) & filters.private & OWNER_FILTER)
async def settings_cmd(client, message):
    await send_settings(client, message, message.id, True)

@colab_bot.on_message(filters.reply & filters.private & OWNER_FILTER)
async def handle_replies(client, message):
    if not BOT.State.prefix and not BOT.State.suffix:
        return
    text = (message.text or "").strip()
    if BOT.State.prefix:
        BOT.Setting.prefix = text
        BOT.State.prefix = False
        save_bot_settings()
        await message.reply_text(f"✅ <b>Prefix set to:</b> <code>{escape_html(text)}</code>", quote=True)
    elif BOT.State.suffix:
        BOT.Setting.suffix = text
        BOT.State.suffix = False
        save_bot_settings()
        await message.reply_text(f"✅ <b>Suffix set to:</b> <code>{escape_html(text)}</code>", quote=True)

@colab_bot.on_message(filters.command("setname") & filters.private & OWNER_FILTER)
async def custom_name_cmd(client, message):
    parts = message.text.split(None, 1)
    if len(parts) > 1 and parts[1].strip():
        BOT.Options.custom_name = parts[1].strip()
        save_bot_settings()
        await message.reply_text(f"✅ <b>Custom name set to:</b> <code>{escape_html(BOT.Options.custom_name)}</code>", quote=True)
    else:
        BOT.Options.custom_name = ""
        save_bot_settings()
        await message.reply_text("ℹ️ <b>Custom name cleared.</b>", quote=True)

@colab_bot.on_message(filters.command("zipaswd") & filters.private & OWNER_FILTER)
async def zipaswd_cmd(client, message):
    parts = message.text.split(None, 1)
    if len(parts) > 1 and parts[1].strip():
        BOT.Options.zip_pswd = parts[1].strip()
        save_bot_settings()
        await message.reply_text(f"🔐 <b>Zip password set to:</b> <code>{escape_html(BOT.Options.zip_pswd)}</code>", quote=True)
    else:
        BOT.Options.zip_pswd = ""
        save_bot_settings()
        await message.reply_text("ℹ️ <b>Zip password cleared.</b>", quote=True)

@colab_bot.on_message(filters.command("unzipaswd") & filters.private & OWNER_FILTER)
async def unzipaswd_cmd(client, message):
    parts = message.text.split(None, 1)
    if len(parts) > 1 and parts[1].strip():
        BOT.Options.unzip_pswd = parts[1].strip()
        save_bot_settings()
        await message.reply_text(f"🔓 <b>Unzip password set to:</b> <code>{escape_html(BOT.Options.unzip_pswd)}</code>", quote=True)
    else:
        BOT.Options.unzip_pswd = ""
        save_bot_settings()
        await message.reply_text("ℹ️ <b>Unzip password cleared.</b>", quote=True)

@colab_bot.on_callback_query(OWNER_FILTER)
async def handle_options(client, callback_query):
    if not callback_query.from_user or callback_query.from_user.id != OWNER:
        return
    data = callback_query.data
    if data == "cancel_all":
        TASK_QUEUE.clear()
        count = len(ACTIVE_TASKS)
        for tid, t in list(ACTIVE_TASKS.items()):
            t.cancelled = True
            _kill_task_proc(t)
            if t.async_task:
                t.async_task.cancel()
            shutil.rmtree(t.work_dir, ignore_errors=True)
        ACTIVE_TASKS.clear()
        try:
            await callback_query.answer(f"Cancelled all {count} active tasks!", show_alert=True)
        except Exception:
            pass
    elif data.startswith("stop_"):
        target_id = data[5:]
        for tid, t in list(ACTIVE_TASKS.items()):
            if tid.startswith(target_id):
                t.cancelled = True
                _kill_task_proc(t)
                if t.async_task:
                    t.async_task.cancel()
                del ACTIVE_TASKS[tid]
                shutil.rmtree(t.work_dir, ignore_errors=True)
                try:
                    await callback_query.answer(f"Stopped {t.name[:25]}!", show_alert=True)
                except Exception:
                    pass
                await check_and_start_next_task()
                break
    elif data == "settings_menu":
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data == "video":
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("Split Videos", callback_data="split-true"),
                    InlineKeyboardButton("Zip Videos", callback_data="split-false"),
                ],
                [
                    InlineKeyboardButton("Convert", callback_data="convert-true"),
                    InlineKeyboardButton("Don't Convert", callback_data="convert-false"),
                ],
                [
                    InlineKeyboardButton("To » Mp4", callback_data="mp4"),
                    InlineKeyboardButton("To » Mkv", callback_data="mkv"),
                ],
                [
                    InlineKeyboardButton("High Quality", callback_data="q-High"),
                    InlineKeyboardButton("Low Quality", callback_data="q-Low"),
                ],
                [InlineKeyboardButton("Back ⏎", callback_data="back")],
            ]
        )
        try:
            await callback_query.message.edit_text(
                f"⚙️ <b>Video Settings</b>\n\n"
                f"╭⌬ <b>Convert »</b> <code>{BOT.Setting.convert_video}</code>\n"
                f"├⌬ <b>Split »</b> <code>{BOT.Setting.split_video}</code>\n"
                f"├⌬ <b>Format »</b> <code>{BOT.Options.video_out}</code>\n"
                f"╰⌬ <b>Quality »</b> <code>{BOT.Setting.convert_quality}</code>",
                reply_markup=keyboard,
            )
        except Exception:
            pass
    elif data == "caption":
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("Monospace", callback_data="code-Monospace"),
                    InlineKeyboardButton("Bold", callback_data="b-Bold"),
                ],
                [
                    InlineKeyboardButton("Italic", callback_data="i-Italic"),
                    InlineKeyboardButton("Underlined", callback_data="u-Underlined"),
                ],
                [InlineKeyboardButton("Regular", callback_data="p-Regular")],
                [InlineKeyboardButton("Back ⏎", callback_data="back")],
            ]
        )
        try:
            await callback_query.message.edit_text(
                "🖋️ <b>Choose Caption Font Style</b>\n\n"
                "⌬ <code>Monospace</code>\n"
                "⌬ Regular\n"
                "⌬ <b>Bold</b>\n"
                "⌬ <i>Italic</i>\n"
                "⌬ <u>Underlined</u>",
                reply_markup=keyboard,
            )
        except Exception:
            pass
    elif data == "thumb":
        txt = "✅ <b>Custom thumbnail is ACTIVE</b>" if os.path.exists(CUSTOM_THUMB) else "❌ <b>No custom thumbnail set</b>"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🗑️ Remove Thumbnail", callback_data="clearthumb_cb")],
            [InlineKeyboardButton("Back ⏎", callback_data="back")],
        ])
        try:
            await callback_query.message.edit_text(f"🖼️ <b>Thumbnail Settings</b>\n\n{txt}\n\n<i>To set a thumbnail, reply to any image with /setthumb</i>", reply_markup=kb)
        except Exception:
            pass
    elif data == "clearthumb_cb":
        if os.path.exists(CUSTOM_THUMB):
            try: os.remove(CUSTOM_THUMB)
            except Exception: pass
            try: await callback_query.answer("Thumbnail removed!", show_alert=True)
            except Exception: pass
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data == "stream":
        BOT.Setting.stream_upload = "Document" if BOT.Setting.stream_upload == "Media" else "Media"
        BOT.Options.stream_upload = (BOT.Setting.stream_upload == "Media")
        save_bot_settings()
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data in ("split-true", "split-false"):
        BOT.Options.is_split = (data == "split-true")
        BOT.Setting.split_video = "Split Videos" if BOT.Options.is_split else "Zip Videos"
        save_bot_settings()
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data in ("convert-true", "convert-false"):
        BOT.Options.convert_video = (data == "convert-true")
        BOT.Setting.convert_video = "Yes" if BOT.Options.convert_video else "No"
        save_bot_settings()
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data in ("mp4", "mkv"):
        BOT.Options.video_out = data
        save_bot_settings()
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data in ("q-High", "q-Low"):
        BOT.Setting.convert_quality = "High" if data == "q-High" else "Low"
        BOT.Options.convert_quality = (data == "q-High")
        save_bot_settings()
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data in ("code-Monospace", "b-Bold", "i-Italic", "u-Underlined", "p-Regular"):
        style = data.split("-")[1]
        BOT.Setting.caption = style
        BOT.Options.caption = data.split("-")[0]
        save_bot_settings()
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data == "prefix":
        BOT.State.prefix = True
        try: await callback_query.message.edit_text("Send the Prefix text you want to set:")
        except Exception: pass
    elif data == "suffix":
        BOT.State.suffix = True
        try: await callback_query.message.edit_text("Send the Suffix text you want to set:")
        except Exception: pass
    elif data == "back":
        await send_settings(client, callback_query.message, callback_query.message.id, False)
    elif data == "close":
        try: await callback_query.message.delete()
        except Exception: pass
    elif data == "help_menu":
        try: await callback_query.message.edit_text(HELP_TEXT, reply_markup=HELP_KEYBOARD)
        except Exception: pass
    elif data == "stats_menu":
        try:
            cpu = await asyncio.to_thread(psutil.cpu_percent, 0.2)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage('/content')
            uptime_sec = int(time.time() - BOT_START_TIME)
            txt = (
                "📊 <b>Google Colab Cloud VM Stats</b>\n\n"
                f"🤖 <b>Active Tasks »</b> <code>{len(ACTIVE_TASKS)} running</code>\n"
                f"⏳ <b>Queued Tasks »</b> <code>{len(TASK_QUEUE)} waiting</code>\n"
                f"🖥️ <b>CPU Usage »</b> <code>{cpu}%</code>\n"
                f"🧠 <b>RAM »</b> <code>{sizeUnit(mem.used)} / {sizeUnit(mem.total)} ({mem.percent}%)</code>\n"
                f"💾 <b>Disk Free »</b> <code>{sizeUnit(disk.free)} / {sizeUnit(disk.total)}</code>\n"
                f"⏱️ <b>Uptime »</b> <code>{format_time(uptime_sec)}</code>"
            )
            back_kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("📖 Commands Menu", callback_data="help_menu"), InlineKeyboardButton("❌ Close", callback_data="close")]
            ])
            await callback_query.message.edit_text(txt, reply_markup=back_kb)
        except Exception:
            pass
    elif data == "ping_menu":
        try:
            st = time.time()
            ping_msg = await colab_bot.send_message(callback_query.message.chat.id, "🏓 <b>Pong...</b>")
            latency = int((time.time() - st) * 1000)
            await ping_msg.edit_text(f"🏓 <b>Pong!</b> <code>{latency}ms</code>")
            await callback_query.answer(f"Pong! {latency}ms")
        except Exception:
            pass

STATUS_LOOP_TASK = None

def ensure_status_loop():
    global STATUS_LOOP_TASK
    if STATUS_LOOP_TASK is None or STATUS_LOOP_TASK.done():
        STATUS_LOOP_TASK = asyncio.create_task(status_updater_loop())

os.makedirs(Paths.WORK_PATH, exist_ok=True)
os.makedirs(f"{Paths.WORK_PATH}/ytdl_thumbnails", exist_ok=True)
os.makedirs("/content/Telegram-Leecher/torrents", exist_ok=True)
load_bot_settings()
logging.info("Colab Leecher Started (Downloader Zone Multi-Task Mode)!")
colab_bot.run()
"""
    if os.path.exists(m_file):
        with open(m_file, 'w') as fp:
            fp.write(new_main)

    # 7. pyrogram save_file.py resilience & retry patch
    try:
        import pyrogram.methods.advanced.save_file as sf_mod
        sf_file = sf_mod.__file__
        if os.path.exists(sf_file):
            with open(sf_file, 'r') as fp:
                sf_code = fp.read()

            old_worker = """        async def worker(session):
            while True:
                data = await queue.get()

                if data is None:
                    return

                try:
                    await session.invoke(data)
                except Exception as e:
                    log.error(e)"""

            new_worker = """        async def worker(session):
            while True:
                data = await queue.get()

                if data is None:
                    return

                for attempt in range(12):
                    try:
                        await session.invoke(data)
                        break
                    except Exception as e:
                        val = getattr(e, "value", None)
                        if val is not None and isinstance(val, (int, float)):
                            await asyncio.sleep(float(val) + 1.0)
                        elif attempt == 11:
                            log.error(f"Failed chunk after 12 retries: {e}")
                            raise e
                        else:
                            await asyncio.sleep(0.5 * (attempt + 1))"""

            if old_worker in sf_code:
                sf_code = sf_code.replace(old_worker, new_worker)
                with open(sf_file, 'w') as fp:
                    fp.write(sf_code)
    except Exception as e:
        print(f"[*] save_file patch note: {e}")


def main():
    force_restart = __FORCE_RESTART__
    if force_restart:
        subprocess.run("pkill -9 -f colab_leecher || true", shell=True)
        subprocess.run("tmux kill-session -t bot_session || true", shell=True)
        time.sleep(1)
    else:
        ps_out = subprocess.check_output("ps aux | grep 'python3 -m colab_leecher' | grep -v grep || true", shell=True).decode()
        if ps_out.strip():
            print("BOT_STATUS: ALREADY_RUNNING")
            return

    subprocess.run('which mkvpropedit >/dev/null || apt-get install -y -qq mkvtoolnix', shell=True)
    if not os.path.exists('/content/Telegram-Leecher'):
        print("[*] Cloning repository on Colab...")
        subprocess.run("git clone https://github.com/XronTrix10/Telegram-Leecher /content/Telegram-Leecher", shell=True, check=True)
        subprocess.run("apt-get update -qq || true; apt-get install -y -qq --no-install-recommends aria2 ffmpeg tmux p7zip-full mkvtoolnix || true", shell=True)
        subprocess.run("pip install -q pymediainfo pyaes pymongo motor dnspython setuptools wheel", shell=True)
        subprocess.run("pip install -q pyrofork==2.2.11 --no-deps", shell=True)
        subprocess.run("pip install -q -r /content/Telegram-Leecher/requirements.txt tgcrypto --no-deps", shell=True)
        subprocess.run("pip install -q GPUtil aiohttp moviepy natsort Pillow psutil pytz requests tgcrypto uvloop yt_dlp", shell=True)

    creds = {
        "API_ID": __API_ID__,
        "API_HASH": "__API_HASH__",
        "BOT_TOKEN": "__BOT_TOKEN__",
        "USER_ID": __USER_ID__,
        "DUMP_ID": __DUMP_ID__
    }
    with open('/content/Telegram-Leecher/credentials.json', 'w') as f:
        json.dump(creds, f)

    initial_settings = __INITIAL_SETTINGS_JSON__
    if initial_settings and not os.path.exists('/content/bot_settings.json'):
        try:
            parsed_settings = json.loads(initial_settings)
            if isinstance(parsed_settings, dict) and parsed_settings:
                with open('/content/bot_settings.json', 'w') as sf:
                    json.dump(parsed_settings, sf, indent=2)
        except Exception:
            pass

    print("[*] Applying multi-task concurrent patches...")
    apply_all_patches()

    subprocess.run("pip install -q tgcrypto", shell=True)
    print("[*] Launching bot in persistent tmux session...")
    subprocess.run("tmux kill-session -t bot_session || true", shell=True)
    subprocess.run("tmux new-session -d -s bot_session 'cd /content/Telegram-Leecher && python3 -m colab_leecher 2>&1 | tee /tmp/bot_error.log'", shell=True, check=True)
    check_ps = ""
    for _ in range(6):
        time.sleep(2)
        check_ps = subprocess.check_output("ps aux | grep -E 'colab_leecher' | grep -v grep || true", shell=True).decode().strip()
        if check_ps:
            break

    if not check_ps and os.path.exists("/tmp/bot_error.log"):
        with open("/tmp/bot_error.log", "r") as f:
            blog = f.read()
        if "Session started" in blog or "HandlerTasks" in blog:
            check_ps = "RUNNING"

    if check_ps:
        print("BOT_STATUS: STARTED_SUCCESSFULLY (Multi-Task Concurrency Active)")
    else:
        print("BOT_STATUS: FAILED_TO_START")
        err_log = ""
        if os.path.exists("/tmp/bot_error.log"):
            with open("/tmp/bot_error.log", "r") as f:
                err_log = f.read()
        print("BOT_LOG:\n", err_log[-2000:])

if __name__ == '__main__':
    main()
