"""
BalReels v7.0 - AI Safety Filter, Language/Topic Filter, Watch History & Blocklist
- Reads Gemini key safely from ~/.config/raavan/secrets.env (never prints key)
- Instant 10ms SQLite cache + async background AI-verified harvester
"""
import json
import os
import random
import re
import sqlite3
import subprocess
import threading
import urllib.parse
import urllib.request
from datetime import date, datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "balreels.db")

TOPIC_QUERIES = {
    "all": {
        "3-5": ["cocomelon nursery rhymes shorts", "kids learning colors animals hindi moral stories shorts", "good habits for kids animated shorts"],
        "6-9": ["easy science experiments for kids shorts", "origami paper craft easy kids shorts", "moral stories for kids hindi animation shorts"],
        "10-14": ["amazing space facts shorts", "brain teaser riddles with answers shorts", "science facts you didnt know shorts"]
    },
    "hindi": {
        "3-5": ["hindi nursery rhymes balgeet shorts", "hindi moral stories for kids cartoon shorts", "bacho ki kahaniyan hindi shorts"],
        "6-9": ["hindi kahaniyan moral stories kids shorts", "hindi paheliyan for kids shorts", "science experiments in hindi shorts"],
        "10-14": ["rochak tathya hindi space science shorts", "hindi brain riddles paheliyan shorts", "general knowledge hindi shorts"]
    },
    "english": {
        "3-5": ["english phonics song toddlers shorts", "learn colors numbers shapes kids shorts", "good habits english song kids shorts"],
        "6-9": ["fun science experiments english kids shorts", "english moral stories animation kids shorts", "fun math tricks kids shorts"],
        "10-14": ["amazing space facts english shorts", "logic puzzles riddles english shorts", "how things work animation shorts"]
    },
    "craft": {
        "3-5": ["easy coloring drawing for toddlers shorts", "clay playdough fun for kids shorts"],
        "6-9": ["origami paper craft easy kids shorts", "easy drawing step by step kids shorts"],
        "10-14": ["cool paper craft diy science model shorts", "3d drawing tricks easy shorts"]
    }
}

SEED_REELS = {
    "3-5": [
        {"video_id": "e_04ZrNroTo", "title": "Wheels on the Bus Learning Song", "topic": "all"},
        {"video_id": "XqZsoesa55w", "title": "Baby Shark Ocean Animals", "topic": "all"},
        {"video_id": "WRVsOCh907o", "title": "Yes Yes Vegetables Healthy Song", "topic": "english"},
        {"video_id": "71h8MZshGSs", "title": "Bath Song Good Habits", "topic": "all"},
        {"video_id": "F4tHL8reNCs", "title": "Johny Johny Rhyme Fun", "topic": "english"},
    ],
    "6-9": [
        {"video_id": "M0mx8S05v60", "title": "Fun Creative Learning & Craft", "topic": "craft"},
        {"video_id": "aqz-KE-bpKQ", "title": "Big Buck Bunny Nature Story", "topic": "all"},
        {"video_id": "WRVsOCh907o", "title": "Healthy Food Habits", "topic": "english"},
    ],
    "10-14": [
        {"video_id": "aqz-KE-bpKQ", "title": "3D Animation Adventure", "topic": "all"},
        {"video_id": "M0mx8S05v60", "title": "Creative Science & Art", "topic": "craft"},
    ]
}

def load_gemini_key():
    env_k = os.getenv("GEMINI_API_KEY")
    if env_k:
        return env_k.strip()
    sec = os.path.expanduser("~/.config/raavan/secrets.env")
    if os.path.exists(sec):
        try:
            with open(sec, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        if "GEMINI" in k.upper() or "API_KEY" in k.upper():
                            return v.strip().strip('"').strip("'")
        except Exception:
            pass
    return None

def clean_kid_title(raw_title):
    t = re.sub(r"#\S+", "", raw_title)
    t = re.sub(r"http\S+", "", t)
    t = re.sub(r"\[.*?\]|\(.*?\)", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -|•:")
    return t[:54] if t else "Kids Learning Video"

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            parent_pin TEXT DEFAULT '1234',
            is_enabled INTEGER DEFAULT 1,
            age_group TEXT DEFAULT '3-5',
            session_minutes INTEGER DEFAULT 45,
            topic_filter TEXT DEFAULT 'all'
        )
    """)
    # Safely add topic_filter column if upgrading from older DB
    try:
        c.execute("ALTER TABLE settings ADD COLUMN topic_filter TEXT DEFAULT 'all'")
    except Exception:
        pass

    c.execute("INSERT OR IGNORE INTO settings (id, parent_pin, is_enabled, age_group, session_minutes, topic_filter) VALUES (1, '1234', 1, '3-5', 45, 'all')")
    c.execute("""
        CREATE TABLE IF NOT EXISTS watch_log (
            log_date TEXT PRIMARY KEY,
            seconds_watched INTEGER DEFAULT 0
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS reels_cache (
            video_id TEXT,
            age_group TEXT,
            topic TEXT DEFAULT 'all',
            title TEXT,
            ai_verified INTEGER DEFAULT 0,
            PRIMARY KEY (video_id, age_group)
        )
    """)
    try:
        c.execute("ALTER TABLE reels_cache ADD COLUMN topic TEXT DEFAULT 'all'")
        c.execute("ALTER TABLE reels_cache ADD COLUMN ai_verified INTEGER DEFAULT 0")
    except Exception:
        pass

    c.execute("""
        CREATE TABLE IF NOT EXISTS blocked_videos (
            video_id TEXT PRIMARY KEY
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS watch_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT,
            video_id TEXT,
            title TEXT,
            watched_at TEXT
        )
    """)

    for ag, items in SEED_REELS.items():
        for it in items:
            c.execute(
                "INSERT OR IGNORE INTO reels_cache (video_id, age_group, topic, title, ai_verified) VALUES (?, ?, ?, ?, 1)",
                (it["video_id"], ag, it.get("topic", "all"), it["title"])
            )
    conn.commit()
    conn.close()

def get_settings():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT parent_pin, is_enabled, age_group, session_minutes, COALESCE(topic_filter, 'all') FROM settings WHERE id = 1")
    row = c.fetchone()
    today = date.today().isoformat()
    c.execute("SELECT seconds_watched FROM watch_log WHERE log_date = ?", (today,))
    wrow = c.fetchone()
    conn.close()
    return {
        "parent_pin": row[0],
        "is_enabled": bool(row[1]),
        "age_group": row[2],
        "session_minutes": int(row[3]),
        "topic_filter": row[4],
        "today_seconds": int(wrow[0]) if wrow else 0
    }

def update_settings(is_enabled, age_group, session_minutes, topic_filter="all", new_pin=None):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if new_pin and len(new_pin.strip()) == 4 and new_pin.strip().isdigit():
        c.execute(
            "UPDATE settings SET is_enabled=?, age_group=?, session_minutes=?, topic_filter=?, parent_pin=? WHERE id=1",
            (1 if is_enabled else 0, age_group, int(session_minutes), topic_filter, new_pin.strip())
        )
    else:
        c.execute(
            "UPDATE settings SET is_enabled=?, age_group=?, session_minutes=?, topic_filter=? WHERE id=1",
            (1 if is_enabled else 0, age_group, int(session_minutes), topic_filter)
        )
    conn.commit()
    conn.close()

def add_watch_seconds(secs):
    init_db()
    today = date.today().isoformat()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO watch_log (log_date, seconds_watched) VALUES (?, 0)", (today,))
    c.execute("UPDATE watch_log SET seconds_watched = seconds_watched + ? WHERE log_date = ?", (int(secs), today))
    c.execute("SELECT seconds_watched FROM watch_log WHERE log_date = ?", (today,))
    total = c.fetchone()[0]
    conn.commit()
    conn.close()
    return int(total)

def log_watched_video(video_id, title):
    if not video_id:
        return
    init_db()
    today = date.today().isoformat()
    now_t = datetime.now().strftime("%H:%M")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT video_id FROM watch_history WHERE log_date=? ORDER BY id DESC LIMIT 1", (today,))
    last = c.fetchone()
    if not last or last[0] != video_id:
        c.execute(
            "INSERT INTO watch_history (log_date, video_id, title, watched_at) VALUES (?, ?, ?, ?)",
            (today, video_id, title[:60], now_t)
        )
    conn.commit()
    conn.close()

def get_today_history(limit=15):
    init_db()
    today = date.today().isoformat()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT h.video_id, h.title, h.watched_at,
               CASE WHEN b.video_id IS NOT NULL THEN 1 ELSE 0 END
        FROM watch_history h
        LEFT JOIN blocked_videos b ON h.video_id = b.video_id
        WHERE h.log_date = ?
        ORDER BY h.id DESC LIMIT ?
    """, (today, limit))
    rows = c.fetchall()
    conn.close()
    return [{"video_id": r[0], "title": r[1], "time": r[2], "blocked": bool(r[3])} for r in rows]

def block_video_permanently(video_id):
    if not video_id:
        return
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO blocked_videos (video_id) VALUES (?)", (video_id,))
    c.execute("DELETE FROM reels_cache WHERE video_id = ?", (video_id,))
    conn.commit()
    conn.close()

def get_instant_reels(age_group="3-5", topic_filter="all", limit=18):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if topic_filter and topic_filter != "all":
        c.execute("""
            SELECT video_id, title, ai_verified FROM reels_cache
            WHERE age_group = ? AND (topic = ? OR topic = 'all')
              AND video_id NOT IN (SELECT video_id FROM blocked_videos)
        """, (age_group, topic_filter))
    else:
        c.execute("""
            SELECT video_id, title, ai_verified FROM reels_cache
            WHERE age_group = ?
              AND video_id NOT IN (SELECT video_id FROM blocked_videos)
        """, (age_group,))
    rows = c.fetchall()
    conn.close()
    reels = [{"video_id": r[0], "title": r[1], "ai_verified": bool(r[2])} for r in rows]
    random.shuffle(reels)
    return reels[:limit]

def check_oembed(video_id):
    try:
        url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                return True, data.get("title", "")
    except Exception:
        pass
    return False, ""

def verify_kid_safety_with_gemini(title, age_group):
    """Uses Gemini AI if configured to verify video is safe & educational for the age group."""
    api_key = load_gemini_key()
    if not api_key:
        return True, 0  # Fallback to local keyword safety
    try:
        prompt = (
            f"Check if this YouTube Short title is 100% safe, non-scary, non-violent, and educational/constructive "
            f"for a {age_group} year old child: '{title}'. "
            "Reply ONLY JSON: {\"safe\": true} or {\"safe\": false}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        txt = data["candidates"][0]["content"]["parts"][0]["text"]
        m = re.search(r"\{.*\}", txt, re.DOTALL)
        if m:
            res = json.loads(m.group(0))
            return bool(res.get("safe", False)), 1
    except Exception:
        pass
    return True, 0

def harvest_more_reels_background(age_group="3-5", topic_filter="all"):
    init_db()
    topic_map = TOPIC_QUERIES.get(topic_filter, TOPIC_QUERIES["all"])
    queries = list(topic_map.get(age_group, TOPIC_QUERIES["all"]["3-5"]))
    random.shuffle(queries)
    bad_words = ["horror", "ghost", "kill", "blood", "prank", "fight", "scary", "18+", "abuse", "gun", "zombie", "kiss", "hot"]

    for q in queries[:2]:
        encoded = urllib.parse.quote_plus(q)
        search_url = f"https://www.youtube.com/results?search_query={encoded}&sp=EgIYAQ%253D%253D"
        cmd = [
            "yt-dlp", "--flat-playlist", "--dump-json",
            "--no-warnings", "--ignore-errors", "--playlist-end", "10",
            search_url
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            for line in proc.stdout.splitlines():
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    info = json.loads(line)
                except Exception:
                    continue
                vid = info.get("id")
                if not vid or len(vid) != 11:
                    continue
                c.execute("SELECT 1 FROM blocked_videos WHERE video_id=?", (vid,))
                if c.fetchone():
                    continue
                dur = info.get("duration")
                if dur is not None and (dur < 8 or dur > 75):
                    continue
                ok, official_title = check_oembed(vid)
                if not ok:
                    continue
                raw_t = (official_title or info.get("title") or "").strip()
                if any(bw in raw_t.lower() for bw in bad_words):
                    continue
                is_safe, ai_flag = verify_kid_safety_with_gemini(raw_t, age_group)
                if not is_safe:
                    continue
                clean_t = clean_kid_title(raw_t)
                c.execute(
                    "INSERT OR IGNORE INTO reels_cache (video_id, age_group, topic, title, ai_verified) VALUES (?, ?, ?, ?, ?)",
                    (vid, age_group, topic_filter, clean_t, ai_flag)
                )
            conn.commit()
            conn.close()
        except Exception:
            pass

def start_background_harvester(age_group="3-5", topic_filter="all"):
    threading.Thread(target=harvest_more_reels_background, args=(age_group, topic_filter), daemon=True).start()
