"""
BalReels v10.1 - Fast Dual-Player Preload + Tap-to-Pause + Direct APK WhatsApp Share
"""
import http.server
import json
import os
import socketserver
import urllib.parse
from feed_engine import (
    add_watch_seconds,
    block_video_permanently,
    get_instant_reels,
    get_settings,
    get_today_history,
    log_watched_video,
    start_background_harvester,
    update_settings,
)

MANIFEST_JSON = {
    "name": "BalReels — Safe Kids Shorts",
    "short_name": "BalReels",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#000000",
    "theme_color": "#ff0033",
    "icons": [
        {
            "src": "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%23ff0033'/><polygon points='38,28 74,50 38,72' fill='white'/></svg>",
            "sizes": "192x192",
            "type": "image/svg+xml"
        }
    ]
}

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#000000">
<meta name="mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.json">
<title>BalReels</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Roboto', system-ui, -apple-system, sans-serif; }
  html, body {
    background: #000; color: #fff; height: 100dvh; width: 100%;
    overflow: hidden; user-select: none; touch-action: none;
    -webkit-tap-highlight-color: transparent;
  }
  .stage {
    position: relative; height: 100dvh; width: 100%; max-width: 480px; margin: auto;
    background: #000; overflow: hidden;
  }
  .yt-topbar {
    position: absolute; top: 0; left: 0; right: 0; z-index: 500;
    display: flex; justify-content: space-between; align-items: center;
    padding: 14px 16px;
    background: linear-gradient(to bottom, rgba(0,0,0,0.75), transparent);
    pointer-events: none;
  }
  .yt-logo {
    pointer-events: auto; font-size: 1.15rem; font-weight: 800;
    display: flex; align-items: center; gap: 6px; text-shadow: 0 1px 4px rgba(0,0,0,0.9);
  }
  .yt-badge {
    background: #ff0033; color: #fff; font-size: 0.68rem; font-weight: 800;
    padding: 2px 7px; border-radius: 6px;
  }
  .star-pill {
    pointer-events: auto; background: rgba(250, 204, 21, 0.22); border: 1px solid rgba(250, 204, 21, 0.55);
    color: #fde047; padding: 5px 11px; border-radius: 999px; font-size: 0.78rem; font-weight: 800;
  }
  .parent-pill {
    pointer-events: auto; background: rgba(255,255,255,0.18); backdrop-filter: blur(8px);
    color: #fff; border: 1px solid rgba(255,255,255,0.28);
    padding: 6px 12px; border-radius: 999px; font-size: 0.76rem; font-weight: 700; cursor: pointer;
  }

  .video-wrapper {
    position: absolute; inset: 0;
    transform: scale(1.24);
    transform-origin: center center;
    pointer-events: none;
  }
  .video-wrapper iframe { width: 100%; height: 100%; border: none; pointer-events: none; }

  .pause-curtain {
    position: absolute; inset: 0; z-index: 80;
    background: rgba(0, 0, 0, 0.68); backdrop-filter: blur(6px);
    display: none; flex-direction: column; align-items: center; justify-content: center;
    pointer-events: none;
  }
  .pause-curtain.active { display: flex; }
  .pause-circle {
    width: 76px; height: 76px; border-radius: 50%;
    background: rgba(255, 255, 255, 0.22); border: 2px solid rgba(255,255,255,0.5);
    display: flex; align-items: center; justify-content: center; font-size: 2.2rem;
  }
  .pause-text { margin-top: 10px; font-size: 0.9rem; color: #f4f4f5; font-weight: 700; }

  .gesture-shield {
    position: absolute; inset: 0; z-index: 100; cursor: pointer;
  }

  .yt-actions {
    position: absolute; right: 12px; bottom: 82px; z-index: 600;
    display: flex; flex-direction: column; align-items: center; gap: 15px;
    pointer-events: auto;
  }
  .action-item {
    display: flex; flex-direction: column; align-items: center; gap: 3px;
    color: #fff; font-size: 0.72rem; font-weight: 700; cursor: pointer;
    text-shadow: 0 1px 3px rgba(0,0,0,0.95);
    pointer-events: auto;
  }
  .action-circle {
    width: 48px; height: 48px; border-radius: 50%;
    background: rgba(255,255,255,0.2); backdrop-filter: blur(6px);
    display: flex; align-items: center; justify-content: center; font-size: 1.35rem;
  }
  .action-item.liked .action-circle { background: rgba(255, 0, 51, 0.92); transform: scale(1.08); }
  .action-item.wa .action-circle { background: #16a34a; box-shadow: 0 4px 14px rgba(22,163,74,0.5); }

  .yt-bottom-info {
    position: absolute; left: 14px; right: 78px; bottom: 20px; z-index: 200;
    pointer-events: none;
  }
  .channel-row { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
  .avatar {
    width: 30px; height: 30px; border-radius: 50%; background: #ff0033;
    display: flex; align-items: center; justify-content: center; font-size: 0.85rem; font-weight: 800;
  }
  .channel-name { font-size: 0.82rem; font-weight: 700; text-shadow: 0 1px 3px rgba(0,0,0,0.9); }
  .ai-tag {
    background: rgba(16, 185, 129, 0.25); border: 1px solid #34d399; color: #6ee7b7;
    font-size: 0.65rem; padding: 1px 6px; border-radius: 99px; font-weight: 700;
  }
  .yt-title {
    font-size: 0.92rem; font-weight: 500; line-height: 1.32; color: #f8fafc;
    text-shadow: 0 1px 4px rgba(0,0,0,0.95);
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  }

  .progress-track {
    position: absolute; bottom: 0; left: 0; right: 0; height: 3px;
    background: rgba(255,255,255,0.2); z-index: 300;
  }
  .progress-fill { height: 100%; width: 0%; background: #ff0033; transition: width 0.3s linear; }

  .quiz-overlay {
    position: absolute; inset: 0; z-index: 700;
    background: radial-gradient(circle at top, #1e1b4b, #09090b);
    display: none; flex-direction: column; justify-content: center; align-items: center;
    padding: 20px; text-align: center;
  }
  #fireworksCanvas {
    position: absolute; inset: 0; width: 100%; height: 100%;
    pointer-events: none; z-index: 710;
  }
  .quiz-card {
    position: relative; z-index: 720;
    background: #18181b; border: 2px solid #6366f1; border-radius: 24px;
    padding: 22px 18px; width: 100%; max-width: 365px;
    box-shadow: 0 15px 35px rgba(0,0,0,0.65);
  }
  .quiz-card h3 { color: #fde047; font-size: 1.25rem; margin-bottom: 8px; }
  .speak-again-btn {
    background: #312e81; color: #c7d2fe; border: 1px solid #6366f1;
    padding: 6px 14px; border-radius: 999px; font-size: 0.8rem; font-weight: 700;
    margin-bottom: 12px; cursor: pointer;
  }
  .quiz-q { font-size: 1.1rem; color: #f8fafc; margin-bottom: 16px; line-height: 1.45; font-weight: 700; }
  .quiz-btn {
    display: block; width: 100%; padding: 14px; margin-bottom: 10px;
    border-radius: 14px; border: 2px solid #4f46e5; background: #27272a;
    color: #fff; font-size: 1.05rem; font-weight: 800; cursor: pointer;
  }
  .mic-btn {
    display: block; width: 100%; padding: 13px; margin-top: 6px;
    border-radius: 14px; border: none; background: linear-gradient(90deg, #ec4899, #8b5cf6);
    color: #fff; font-size: 0.98rem; font-weight: 800; cursor: pointer;
  }
  .mic-status { font-size: 0.8rem; color: #f472b6; margin-top: 6px; min-height: 18px; font-weight: 600; }

  .lock-screen {
    position: absolute; inset: 0; z-index: 700;
    display: none; flex-direction: column; justify-content: center;
    align-items: center; text-align: center; padding: 28px; background: #09090b;
  }
  .lock-screen h2 { color: #facc15; font-size: 1.35rem; margin-bottom: 10px; }
  .lock-screen p { color: #d4d4d8; font-size: 0.92rem; line-height: 1.5; }

  .modal {
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.92); z-index: 800;
    justify-content: center; align-items: center; padding: 14px;
  }
  .modal-card {
    background: #18181b; border: 1px solid #3f3f46; border-radius: 18px;
    width: 100%; max-width: 400px; max-height: 88dvh; overflow-y: auto; padding: 18px;
  }
  .modal-card h3 { color: #fff; margin-bottom: 10px; }
  .tabs { display: flex; gap: 6px; margin-bottom: 12px; }
  .tab-btn {
    flex: 1; padding: 8px 4px; border-radius: 10px; border: 1px solid #3f3f46;
    background: #09090b; color: #a1a1aa; font-weight: 700; font-size: 0.76rem; cursor: pointer;
  }
  .tab-btn.active { background: #ff0033; color: #fff; border-color: #ff0033; }
  label { display: block; font-size: 0.78rem; color: #a1a1aa; margin: 9px 0 4px; font-weight: 700; }
  select, input {
    width: 100%; padding: 9px 10px; border-radius: 10px; border: 1px solid #3f3f46;
    background: #09090b; color: #fff; font-size: 0.9rem;
  }
  .btn-row { display: flex; gap: 10px; margin-top: 14px; }
  .save-btn { flex: 1; background: #ff0033; color: #fff; border: none; padding: 11px; border-radius: 10px; font-weight: 800; cursor: pointer; }
  .share-wa-btn { width: 100%; background: #16a34a; color: #fff; border: none; padding: 11px; border-radius: 10px; font-weight: 800; cursor: pointer; margin-top: 10px; }
  .cancel-btn { background: #27272a; color: #fff; border: none; padding: 11px 14px; border-radius: 10px; font-weight: 700; cursor: pointer; }
  .hist-item {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    background: #09090b; border: 1px solid #27272a; padding: 8px 10px; border-radius: 10px; margin-bottom: 7px;
  }
  .hist-title { font-size: 0.8rem; color: #e4e4e7; flex: 1; }
  .blk-btn {
    background: #dc2626; color: #fff; border: none; padding: 5px 9px;
    border-radius: 8px; font-size: 0.72rem; font-weight: 700; cursor: pointer;
  }
</style>
</head>
<body>

<div class="stage" id="appStage">
  <div class="yt-topbar">
    <div class="yt-logo">▶ BalReels <span class="yt-badge" id="ageBadge">3-5 Yrs</span></div>
    <div style="display:flex;gap:8px;align-items:center;">
      <div class="star-pill" id="starPill">⭐ 0</div>
      <button class="parent-pill" id="parentPill" onclick="openPinPrompt()">🔒 0m</button>
    </div>
  </div>

  <!-- Dual Pre-buffered Players (Instant 0ms Switch, Low Memory) -->
  <div class="video-wrapper" id="wrap0" style="z-index:2;opacity:1;">
    <div id="ytPlayer0"></div>
  </div>
  <div class="video-wrapper" id="wrap1" style="z-index:1;opacity:0;">
    <div id="ytPlayer1"></div>
  </div>

  <div class="pause-curtain" id="pauseCurtain">
    <div class="pause-circle">▶️</div>
    <div class="pause-text">Tap karke chalayein</div>
  </div>

  <div class="gesture-shield" id="gestureShield"></div>

  <div class="yt-actions">
    <div class="action-item" id="likeBtn" onclick="toggleLike(event)">
      <div class="action-circle">❤️</div>
      <span>Pasand</span>
    </div>
    <div class="action-item" onclick="toggleSound(event)">
      <div class="action-circle" id="soundIcon">🔊</div>
      <span id="soundLabel">Sound</span>
    </div>
    <div class="action-item wa" onclick="shareOnWhatsApp(event)">
      <div class="action-circle">📲</div>
      <span>Share</span>
    </div>
  </div>

  <div class="yt-bottom-info">
    <div class="channel-row">
      <div class="avatar">K</div>
      <span class="channel-name" id="channelName">@KidsSafeLearn</span>
      <span class="ai-tag" id="aiVerifiedTag">✓ AI Safe</span>
    </div>
    <div class="yt-title" id="videoTitle">Wheels on the Bus Learning Song</div>
  </div>

  <div class="progress-track"><div class="progress-fill" id="progressFill"></div></div>

  <canvas id="fireworksCanvas"></canvas>
  <div id="quizOverlay" class="quiz-overlay"></div>
  <div id="lockOverlay" class="lock-screen"></div>
</div>

<!-- Parent PIN & Control Dashboard -->
<div id="parentModal" class="modal">
  <div class="modal-card">
    <div id="pinStep">
      <h3>🔒 Parent Control</h3>
      <p style="font-size:0.8rem;color:#a1a1aa;margin-bottom:8px;">Default PIN: <b>1234</b></p>
      <input type="password" id="pinInput" maxlength="4" placeholder="4-digit PIN dalein">
      <div class="btn-row">
        <button class="save-btn" onclick="verifyPin()">Unlock</button>
        <button class="cancel-btn" onclick="closeModal()">Band Karein</button>
      </div>
    </div>

    <div id="settingsStep" style="display:none;">
      <div class="tabs">
        <button class="tab-btn active" id="tabSetBtn" onclick="switchTab('settings')">⚙️ Settings</button>
        <button class="tab-btn" id="tabHistBtn" onclick="switchTab('history')">📜 History</button>
        <button class="tab-btn" id="tabShareBtn" onclick="switchTab('share')">📲 Share App</button>
      </div>

      <div id="settingsTab">
        <div id="parentReport" style="background:#09090b;padding:9px;border-radius:10px;font-size:0.8rem;color:#4ade80;margin-bottom:6px;"></div>

        <label>1. Aaj Dikhana Hai Ya Nahi?</label>
        <select id="isEnabled">
          <option value="1">✅ Haan, Chalu Rakhein</option>
          <option value="0">⏸️ Abhi Band Rakhein (Pause)</option>
        </select>

        <label>2. Bachhe Ki Umar</label>
        <select id="ageGroup">
          <option value="3-5">3–5 Saal (Rhymes, Animals, Good Habits)</option>
          <option value="6-9">6–9 Saal (Science Tricks, Craft, Stories)</option>
          <option value="10-14">10–14 Saal (Space, Puzzles, Tech GK)</option>
        </select>

        <label>3. Bhasha aur Topic (Language & Topic)</label>
        <select id="topicFilter">
          <option value="all">🌈 Sabhi Safe Topics (Mixed)</option>
          <option value="hindi">🇮🇳 Hindi Stories & Rhymes</option>
          <option value="english">🔤 English Phonics & Science</option>
          <option value="craft">🎨 Drawing, Art & Craft</option>
        </select>

        <label>4. Kitni Der Dikhana Hai</label>
        <select id="sessionMinutes">
          <option value="15">15 Minute</option>
          <option value="30">30 Minute</option>
          <option value="45">45 Minute</option>
          <option value="60">1 Ghanta (60 Min)</option>
          <option value="0">♾️ No Timer (Jab tak Parent band na kare)</option>
        </select>

        <label>5. Naya PIN (Optional)</label>
        <input type="text" id="newPin" maxlength="4" placeholder="Khali chhodein agar nahi badalna">

        <div class="btn-row">
          <button class="save-btn" onclick="saveParentSettings()">Save & Apply</button>
          <button class="cancel-btn" onclick="closeModal()">Cancel</button>
        </div>
      </div>

      <div id="historyTab" style="display:none;">
        <p style="font-size:0.78rem;color:#a1a1aa;margin-bottom:8px;">Jo video pasand na aaye use <b>Block</b> karein—dobara kabhi nahi dikhega:</p>
        <div id="historyList">Loading...</div>
        <div class="btn-row">
          <button class="cancel-btn" style="width:100%;" onclick="closeModal()">Band Karein</button>
        </div>
      </div>

      <div id="shareTab" style="display:none;">
        <p style="font-size:0.84rem;color:#e4e4e7;line-height:1.45;margin-bottom:10px;">
          Apne parivar aur doston ke bachhon ke liye <b>BalReels Safe Shorts</b> WhatsApp par share karein!
        </p>
        <button class="share-wa-btn" onclick="shareOnWhatsApp(event)">📲 WhatsApp Par Share Karein</button>
        <div class="btn-row">
          <button class="cancel-btn" style="width:100%;" onclick="closeModal()">Band Karein</button>
        </div>
      </div>
    </div>
  </div>
</div>

<script src="https://www.youtube.com/iframe_api"></script>
<script>
var QUIZ_INTERVAL = 15;

var INSTANT_BOOT_REELS = [
  {video_id: "e_04ZrNroTo", title: "Wheels on the Bus Learning Song", ai_verified: true},
  {video_id: "XqZsoesa55w", title: "Baby Shark Ocean Animals", ai_verified: true},
  {video_id: "WRVsOCh907o", title: "Yes Yes Vegetables Healthy Song", ai_verified: true},
  {video_id: "71h8MZshGSs", title: "Bath Song Good Habits", ai_verified: true},
  {video_id: "F4tHL8reNCs", title: "Johny Johny Rhyme Fun", ai_verified: true}
];

var QUIZZES = {
  "3-5": [
    {
      q: "🐘 Haathi ke kitne pair hote hain?",
      speak: "Haathi ke kitne pair hote hain? Chaar pair, ya do pair?",
      opts: ["4 Pair (Chaar)", "2 Pair (Do)"],
      ans: 0,
      keywords: ["4", "char", "chaar", "four"],
      rightMsg: "Wah! Badhai ho! Bilkul sahi jawab, haathi ke chaar pair hote hain!",
      wrongMsg: "Are nahi! Aapne galat jawab diya hai. Sahi jawab hai chaar pair."
    },
    {
      q: "🍎 Seb (Apple) kis rang ka hota hai?",
      speak: "Seb kis rang ka hota hai? Laal rang, ya neela rang?",
      opts: ["Laal (Red)", "Neela (Blue)"],
      ans: 0,
      keywords: ["lal", "laal", "red"],
      rightMsg: "Bahut badhiya! Congratulations! Seb laal rang ka hota hai!",
      wrongMsg: "Oh ho! Ye galat jawab hai. Sahi jawab hai laal rang."
    },
    {
      q: "🦷 Khana khane ke baad kya karna chahiye?",
      speak: "Khana khane ke baad kya karna chahiye? Brush aur kulla, ya sirf chocolate?",
      opts: ["Brush & Kulla", "Sirf Chocolate"],
      ans: 0,
      keywords: ["brush", "kulla", "saaf"],
      rightMsg: "Shabash! Bilkul sahi jawab! Khana khane ke baad brush aur kulla karna chahiye!",
      wrongMsg: "Galat jawab! Sahi jawab hai brush aur kulla karna chahiye."
    }
  ],
  "6-9": [
    {
      q: "🌿 Ped humein kaunsi gas dete hain?",
      speak: "Ped humein saans lene ke liye kaunsi gas dete hain? Oxygen, ya dhuaan?",
      opts: ["Oxygen", "Dhuaan (Smoke)"],
      ans: 0,
      keywords: ["oxygen", "oxigen"],
      rightMsg: "Congratulations! Bilkul sahi jawab, ped humein oxygen dete hain!",
      wrongMsg: "Galat jawab! Sahi jawab hai Oxygen."
    },
    {
      q: "➕ 5 + 7 kitna hota hai?",
      speak: "Paanch plus saat kitna hota hai? Baarah, ya das?",
      opts: ["12 (Baarah)", "10 (Das)"],
      ans: 0,
      keywords: ["12", "barah", "baarah", "twelve"],
      rightMsg: "Wah! Super genius! Paanch plus saat baarah hota hai!",
      wrongMsg: "Aapne galat bola hai! Sahi jawab hai baarah."
    }
  ],
  "10-14": [
    {
      q: "🪐 Solar System ka sabse bada grah kaunsa hai?",
      speak: "Hamare Solar System ka sabse bada grah kaunsa hai? Jupiter, ya Mars?",
      opts: ["Jupiter (Brihaspati)", "Mars (Mangal)"],
      ans: 0,
      keywords: ["jupiter", "brihaspati"],
      rightMsg: "Shabash! Bilkul sahi jawab, Jupiter sabse bada grah hai!",
      wrongMsg: "Galat jawab! Sahi jawab hai Jupiter."
    },
    {
      q: "💧 Paani ka chemical formula kya hai?",
      speak: "Paani ka chemical formula kya hai? H 2 O, ya C O 2?",
      opts: ["H2O", "CO2"],
      ans: 0,
      keywords: ["h2o", "h 2 o"],
      rightMsg: "Congratulations! Bilkul sahi jawab, paani ka formula H 2 O hai!",
      wrongMsg: "Galat jawab! Sahi jawab hai H 2 O."
    }
  ]
};

var currentSettings = {is_enabled: true, age_group: "3-5", session_minutes: 45, parent_pin: "1234", today_seconds: 0};
var reelList = INSTANT_BOOT_REELS.slice();
var currentIndex = 0;
var watchedReelsCount = 0;
var starsEarned = 0;
var activeQuizItem = null;
var players = [null, null];
var activeSlot = 0;
var ytReady = false;
var isPaused = false;
var isMuted = false;
var sessionSeconds = 0;
var timerInterval = null;
var progressInterval = null;
var fwAnimId = null;

function getActivePlayer() {
  return players[activeSlot];
}

function onYouTubeIframeAPIReady() {
  ytReady = true;
  if (reelList.length > 0 && currentSettings.is_enabled) {
    createDualPlayers(reelList[0].video_id, reelList[1 % reelList.length].video_id);
  }
}

function createDualPlayers(firstId, secondId) {
  [firstId, secondId].forEach(function(vid, slot) {
    if (players[slot]) return;
    players[slot] = new YT.Player("ytPlayer" + slot, {
      videoId: vid,
      playerVars: {
        autoplay: slot === 0 ? 1 : 0,
        controls: 0,
        disablekb: 1,
        fs: 0,
        rel: 0,
        modestbranding: 1,
        playsinline: 1,
        iv_load_policy: 3
      },
      events: {
        onReady: function(e) {
          if (slot === activeSlot) {
            if (isMuted) e.target.mute(); else e.target.unMute();
            e.target.playVideo();
            startProgressBar();
          } else {
            e.target.mute();
            e.target.cueVideoById(vid);
          }
        },
        onStateChange: function(e) {
          if (slot === activeSlot && e.data === YT.PlayerState.ENDED) {
            e.target.seekTo(0);
            e.target.playVideo();
          }
        },
        onError: function() {
          if (slot === activeSlot) nextReel(true);
        }
      }
    });
  });
}

function startProgressBar() {
  if (progressInterval) clearInterval(progressInterval);
  progressInterval = setInterval(function() {
    var p = getActivePlayer();
    if (!p || typeof p.getCurrentTime !== "function" || isPaused) return;
    var dur = p.getDuration() || 0;
    var cur = p.getCurrentTime() || 0;
    if (dur > 0) {
      document.getElementById("progressFill").style.width = Math.min(100, (cur / dur) * 100) + "%";
    }
  }, 300);
}

function speakText(txt) {
  try {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(txt);
      u.lang = "hi-IN";
      u.rate = 0.94;
      u.pitch = 1.08;
      window.speechSynthesis.speak(u);
    }
  } catch (e) {}
}

function launchFireworks() {
  var canvas = document.getElementById("fireworksCanvas");
  var ctx = canvas.getContext("2d");
  canvas.width = canvas.offsetWidth;
  canvas.height = canvas.offsetHeight;
  var colors = ["#ff0033", "#fde047", "#38bdf8", "#4ade80", "#f472b6", "#fb923c"];
  var particles = [];

  function burst(cx, cy) {
    for (var i = 0; i < 45; i++) {
      var angle = (Math.PI * 2 * i) / 45;
      var speed = 2 + Math.random() * 5.5;
      particles.push({
        x: cx, y: cy,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        alpha: 1,
        color: colors[Math.floor(Math.random() * colors.length)],
        size: 3 + Math.random() * 3
      });
    }
  }

  burst(canvas.width * 0.3, canvas.height * 0.32);
  setTimeout(function() { burst(canvas.width * 0.72, canvas.height * 0.28); }, 350);
  setTimeout(function() { burst(canvas.width * 0.5, canvas.height * 0.42); }, 700);

  if (fwAnimId) cancelAnimationFrame(fwAnimId);
  function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (var i = 0; i < particles.length; i++) {
      var p = particles[i];
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.08;
      p.alpha -= 0.015;
      if (p.alpha > 0) {
        ctx.globalAlpha = p.alpha;
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    particles = particles.filter(function(p) { return p.alpha > 0; });
    if (particles.length > 0) {
      fwAnimId = requestAnimationFrame(animate);
    } else {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
  }
  animate();
}

function showMiniQuiz() {
  var _p = getActivePlayer();
  if (_p && typeof _p.pauseVideo === "function") _p.pauseVideo();
  var age = currentSettings.age_group || "3-5";
  var pool = QUIZZES[age] || QUIZZES["3-5"];
  activeQuizItem = pool[Math.floor(Math.random() * pool.length)];

  var overlay = document.getElementById("quizOverlay");
  overlay.style.display = "flex";
  overlay.innerHTML =
    '<div class="quiz-card">' +
      '<h3>🧠 Chhota Dimag Test!</h3>' +
      '<button class="speak-again-btn" onclick="speakCurrentQuestion()">🔊 Sawaal Dobara Sunein</button>' +
      '<div class="quiz-q">' + activeQuizItem.q + '</div>' +
      '<button class="quiz-btn" onclick="evaluateQuizAnswer(' + (activeQuizItem.ans === 0) + ')">' + activeQuizItem.opts[0] + '</button>' +
      '<button class="quiz-btn" onclick="evaluateQuizAnswer(' + (activeQuizItem.ans === 1) + ')">' + activeQuizItem.opts[1] + '</button>' +
      '<button class="mic-btn" onclick="startVoiceAnswer()">🎤 Bolkar Jawab Dein</button>' +
      '<div class="mic-status" id="micStatus"></div>' +
    '</div>';
  speakCurrentQuestion();
}

function speakCurrentQuestion() {
  if (activeQuizItem) speakText(activeQuizItem.speak || activeQuizItem.q);
}

function startVoiceAnswer() {
  var statusEl = document.getElementById("micStatus");
  var SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    if (statusEl) statusEl.innerText = "Is phone mein mic support nahi hai, upar button dabayein.";
    return;
  }
  var rec = new SpeechRec();
  rec.lang = "hi-IN";
  rec.interimResults = false;
  if (statusEl) statusEl.innerText = "🎙️ Sun raha hoon... apna jawab bolein!";
  rec.onresult = function(e) {
    var spoken = (e.results[0][0].transcript || "").toLowerCase();
    if (statusEl) statusEl.innerText = "Aapne kaha: " + spoken;
    var isRight = activeQuizItem.keywords.some(function(k) { return spoken.indexOf(k) !== -1; });
    evaluateQuizAnswer(isRight);
  };
  rec.onerror = function() {
    if (statusEl) statusEl.innerText = "Aawaz saaf nahi aayi, dobara bolein ya button dabayein.";
  };
  rec.start();
}

function evaluateQuizAnswer(isCorrect) {
  var overlay = document.getElementById("quizOverlay");
  if (isCorrect) {
    starsEarned += 1;
    document.getElementById("starPill").innerText = "⭐ " + starsEarned;
    speakText(activeQuizItem.rightMsg);
    launchFireworks();
    overlay.innerHTML =
      '<div class="quiz-card" style="border-color:#fde047;">' +
        '<h3>🎉 Congratulations! +1 Star!</h3>' +
        '<p style="color:#fef08a;font-size:1rem;margin-bottom:16px;line-height:1.45;">' + activeQuizItem.rightMsg + '</p>' +
        '<button class="save-btn" style="width:100%;" onclick="closeQuizAndPlay()">Agli Video Chalayein ▶</button>' +
      '</div>';
  } else {
    speakText(activeQuizItem.wrongMsg);
    overlay.innerHTML =
      '<div class="quiz-card" style="border-color:#f87171;">' +
        '<h3>❌ Galat Jawab!</h3>' +
        '<p style="color:#fecaca;font-size:1rem;margin-bottom:16px;line-height:1.45;">' + activeQuizItem.wrongMsg + '</p>' +
        '<button class="save-btn" style="width:100%;" onclick="closeQuizAndPlay()">Koi Baat Nahi, Aage Badhein ▶</button>' +
      '</div>';
  }
}

function closeQuizAndPlay() {
  document.getElementById("quizOverlay").style.display = "none";
  showReelAt(currentIndex + 1, true);
}

function showReelAt(index, skipQuiz) {
  if (!reelList.length) return;

  if (!skipQuiz && watchedReelsCount > 0 && watchedReelsCount % QUIZ_INTERVAL === 0) {
    watchedReelsCount++;
    showMiniQuiz();
    return;
  }
  watchedReelsCount++;

  if (index < 0) index = reelList.length - 1;
  if (index >= reelList.length) {
    index = 0;
    refreshPoolSilently();
  }
  currentIndex = index;
  isPaused = false;
  document.getElementById("pauseCurtain").classList.remove("active");
  document.getElementById("likeBtn").classList.remove("liked");
  document.getElementById("progressFill").style.width = "0%";

  var item = reelList[currentIndex];
  var nextItem = reelList[(currentIndex + 1) % reelList.length];
  document.getElementById("videoTitle").innerText = item.title;
  document.getElementById("channelName").innerText = "@KidsSafeLearn • " + currentSettings.age_group + " Yrs";
  document.getElementById("aiVerifiedTag").style.display = item.ai_verified ? "inline-block" : "none";

  fetch("/api/history", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({video_id: item.video_id, title: item.title})
  }).catch(function() {});

  if (ytReady) {
    if (!players[0] || !players[1]) {
      createDualPlayers(item.video_id, nextItem.video_id);
      return;
    }
    var prevSlot = activeSlot;
    activeSlot = (watchedReelsCount === 1) ? 0 : (1 - activeSlot);
    var standbySlot = 1 - activeSlot;

    var curP = players[activeSlot];
    var oldP = players[prevSlot];

    if (prevSlot !== activeSlot && oldP && typeof oldP.pauseVideo === "function") {
      oldP.mute();
      oldP.pauseVideo();
    }

    document.getElementById("wrap" + activeSlot).style.zIndex = "2";
    document.getElementById("wrap" + activeSlot).style.opacity = "1";
    document.getElementById("wrap" + standbySlot).style.zIndex = "1";
    document.getElementById("wrap" + standbySlot).style.opacity = "0";

    if (curP && typeof curP.playVideo === "function") {
      if (watchedReelsCount === 1) curP.loadVideoById(item.video_id);
      if (isMuted) curP.mute(); else curP.unMute();
      curP.playVideo();
    }

    var nextP = players[standbySlot];
    if (nextP && typeof nextP.cueVideoById === "function") {
      nextP.mute();
      nextP.cueVideoById(nextItem.video_id);
    }
  }
}

function nextReel(skipQuiz) { showReelAt(currentIndex + 1, skipQuiz); }
function prevReel() { showReelAt(currentIndex - 1, true); }

function togglePlayPause() {
  var p = getActivePlayer();
  if (!p || typeof p.pauseVideo !== "function") return;
  var curtain = document.getElementById("pauseCurtain");
  if (!isPaused) {
    isPaused = true;
    p.pauseVideo();
    curtain.classList.add("active");
  } else {
    isPaused = false;
    curtain.classList.remove("active");
    if (!isMuted && p.unMute) p.unMute();
    p.playVideo();
  }
}

function toggleSound(e) {
  if (e) e.stopPropagation();
  isMuted = !isMuted;
  var p = getActivePlayer();
  if (p && typeof p.mute === "function") {
    if (isMuted) p.mute(); else p.unMute();
  }
  document.getElementById("soundIcon").innerText = isMuted ? "🔇" : "🔊";
  document.getElementById("soundLabel").innerText = isMuted ? "Muted" : "Sound";
}

function toggleLike(e) {
  if (e) e.stopPropagation();
  document.getElementById("likeBtn").classList.toggle("liked");
}

function shareOnWhatsApp(e) {
  if (e) { e.preventDefault(); e.stopPropagation(); }
  var appUrl = window.location.origin;
  var text = "🧸 *BalReels Kids* — Bachhon ke liye 100% Safe, Ad-Free Learning Shorts App!\n\nAbhi kholein: " + appUrl;
  // Direct location navigation works with old APK shouldOverrideUrlLoading!
  window.location.href = "https://api.whatsapp.com/send?text=" + encodeURIComponent(text);
}

var touchStartY = 0;
var shield = document.getElementById("gestureShield");
shield.addEventListener("touchstart", function(e) { touchStartY = e.touches[0].clientY; }, {passive: true});
shield.addEventListener("touchend", function(e) {
  var dy = e.changedTouches[0].clientY - touchStartY;
  if (dy < -40) nextReel(false);
  else if (dy > 40) prevReel();
  else if (Math.abs(dy) < 12) togglePlayPause();
});
shield.addEventListener("click", function(e) { if (e.pointerType === "mouse") togglePlayPause(); });

function refreshPoolSilently() {
  fetch("/api/feed?t=" + Date.now())
    .then(function(r) { return r.json(); })
    .then(function(data) {
      if (data.reels && data.reels.length > 0) reelList = data.reels;
    })
    .catch(function() {});
}

function initApp() {
  watchedReelsCount = 0;
  updateTopHeader();
  showReelAt(0, true);
  startWatchTracker();

  fetch("/api/feed?t=" + Date.now())
    .then(function(res) { return res.json(); })
    .then(function(data) {
      if (data.settings) {
        currentSettings = data.settings;
        updateTopHeader();
      }
      var lockEl = document.getElementById("lockOverlay");
      if (!currentSettings.is_enabled) {
        var _p = getActivePlayer();
        if (_p && typeof _p.pauseVideo === "function") _p.pauseVideo();
        lockEl.style.display = "flex";
        lockEl.innerHTML = '<h2>⏸️ Abhi Videos Paused Hain</h2><p>Parents ne abhi screen time band rakha hai.<br>Chalu karne ke liye upar <b>🔒</b> button dabayein.</p>';
        return;
      }
      lockEl.style.display = "none";
      if (data.reels && data.reels.length > 0) {
        reelList = data.reels;
      }
    })
    .catch(function() {});
}

function updateTopHeader() {
  var mins = Math.floor((currentSettings.today_seconds || 0) / 60);
  document.getElementById("ageBadge").innerText = (currentSettings.age_group || "3-5") + " Yrs";
  document.getElementById("parentPill").innerText = "🔒 " + mins + "m";
}

function startWatchTracker() {
  if (timerInterval) clearInterval(timerInterval);
  sessionSeconds = 0;
  timerInterval = setInterval(function() {
    if (!currentSettings.is_enabled || isPaused) return;
    sessionSeconds += 10;
    fetch("/api/heartbeat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({seconds: 10})
    })
    .then(function(r) { return r.json(); })
    .then(function(d) {
      currentSettings.today_seconds = d.today_seconds;
      updateTopHeader();
    })
    .catch(function() {});

    var limitMins = currentSettings.session_minutes;
    if (limitMins > 0 && sessionSeconds >= limitMins * 60) {
      clearInterval(timerInterval);
      var _p = getActivePlayer();
      if (_p && typeof _p.pauseVideo === "function") _p.pauseVideo();
      var lockEl = document.getElementById("lockOverlay");
      lockEl.style.display = "flex";
      lockEl.innerHTML = '<h2>⏰ ' + limitMins + ' Minute Pure Ho Gaye!</h2><p>Parents ne jitna time set kiya tha wo pura ho gaya hai.<br>Dobara chalane ke liye upar <b>🔒</b> PIN dalein.</p>';
    }
  }, 10000);
}

function openPinPrompt() {
  document.getElementById("pinStep").style.display = "block";
  document.getElementById("settingsStep").style.display = "none";
  document.getElementById("pinInput").value = "";
  document.getElementById("parentModal").style.display = "flex";
}

function closeModal() { document.getElementById("parentModal").style.display = "none"; }

function switchTab(tab) {
  document.getElementById("settingsTab").style.display = tab === "settings" ? "block" : "none";
  document.getElementById("historyTab").style.display = tab === "history" ? "block" : "none";
  document.getElementById("shareTab").style.display = tab === "share" ? "block" : "none";
  document.getElementById("tabSetBtn").classList.toggle("active", tab === "settings");
  document.getElementById("tabHistBtn").classList.toggle("active", tab === "history");
  document.getElementById("tabShareBtn").classList.toggle("active", tab === "share");
  if (tab === "history") loadWatchHistory();
}

function loadWatchHistory() {
  var box = document.getElementById("historyList");
  box.innerHTML = "Loading...";
  fetch("/api/history")
    .then(function(r) { return r.json(); })
    .then(function(data) {
      if (!data.items || !data.items.length) {
        box.innerHTML = "<p style='font-size:0.8rem;color:#71717a;'>Aaj abhi tak koi video nahi dekhi gayi.</p>";
        return;
      }
      box.innerHTML = data.items.map(function(it) {
        return '<div class="hist-item"><div class="hist-title"><b>[' + it.time + ']</b> ' + it.title + '</div>' +
          (it.blocked
            ? "<span style='font-size:0.72rem;color:#f87171;font-weight:700;'>Blocked</span>"
            : '<button class="blk-btn" onclick="blockVideo(\'' + it.video_id + '\', this)">🚫 Block</button>') +
          '</div>';
      }).join("");
    });
}

function blockVideo(vid, btn) {
  fetch("/api/block", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({video_id: vid})
  }).then(function() {
    btn.outerHTML = "<span style='font-size:0.72rem;color:#f87171;font-weight:700;'>Blocked</span>";
    reelList = reelList.filter(function(r) { return r.video_id !== vid; });
  });
}

function verifyPin() {
  var entered = document.getElementById("pinInput").value.trim();
  if (entered === currentSettings.parent_pin) {
    document.getElementById("pinStep").style.display = "none";
    document.getElementById("settingsStep").style.display = "block";
    switchTab("settings");
    document.getElementById("isEnabled").value = currentSettings.is_enabled ? "1" : "0";
    document.getElementById("ageGroup").value = currentSettings.age_group;
    document.getElementById("topicFilter").value = currentSettings.topic_filter || "all";
    document.getElementById("sessionMinutes").value = String(currentSettings.session_minutes);
    var mins = Math.floor((currentSettings.today_seconds || 0) / 60);
    document.getElementById("parentReport").innerText = "📊 Aaj Bachhe Ne Kul " + mins + " Minute Video Dekha Hai.";
  } else {
    alert("❌ Galat PIN! Default PIN 1234 hai.");
  }
}

function saveParentSettings() {
  var payload = {
    is_enabled: document.getElementById("isEnabled").value === "1",
    age_group: document.getElementById("ageGroup").value,
    topic_filter: document.getElementById("topicFilter").value,
    session_minutes: parseInt(document.getElementById("sessionMinutes").value, 10),
    new_pin: document.getElementById("newPin").value.trim()
  };
  fetch("/api/settings", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  }).then(function() {
    closeModal();
    initApp();
  });
}

if ("serviceWorker" in navigator) { navigator.serviceWorker.register("/sw.js").catch(function() {}); }
initApp();
</script>
</body>
</html>
"""

class BalReelsHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/api/version":
            self._send_json({"version": "10.1", "apk_url": os.getenv("APK_DOWNLOAD_URL", "")})
        elif parsed.path == "/sw.js":
            raw = open("sw.js", "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/manifest.json":
            self._send_json(MANIFEST_JSON)
        elif parsed.path == "/api/feed":
            settings = get_settings()
            reels = []
            if settings["is_enabled"]:
                reels = get_instant_reels(settings["age_group"], settings["topic_filter"], limit=25)
                start_background_harvester(settings["age_group"], settings["topic_filter"])
            self._send_json({"settings": settings, "reels": reels})
        elif parsed.path == "/api/history":
            self._send_json({"items": get_today_history(15)})
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8") if length else "{}"
        data = json.loads(body)

        if self.path == "/api/settings":
            update_settings(
                is_enabled=data.get("is_enabled", True),
                age_group=data.get("age_group", "3-5"),
                session_minutes=data.get("session_minutes", 45),
                topic_filter=data.get("topic_filter", "all"),
                new_pin=data.get("new_pin")
            )
            new_s = get_settings()
            start_background_harvester(new_s["age_group"], new_s["topic_filter"])
            self._send_json({"ok": True, "settings": new_s})
        elif self.path == "/api/heartbeat":
            total = add_watch_seconds(data.get("seconds", 10))
            self._send_json({"ok": True, "today_seconds": total})
        elif self.path == "/api/history":
            log_watched_video(data.get("video_id"), data.get("title", ""))
            self._send_json({"ok": True})
        elif self.path == "/api/block":
            block_video_permanently(data.get("video_id"))
            self._send_json({"ok": True})
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    PORT = int(os.getenv("PORT", "8795"))
    s = get_settings()
    start_background_harvester(s["age_group"], s["topic_filter"])
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", PORT), BalReelsHandler) as httpd:
        print("▶ BalReels v10.1 LIVE!")
        httpd.serve_forever()
