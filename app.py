import os
"""
BalReels v7.0 - Complete Edutainment Kids App
Includes:
1. Instant Single-Player Swipe (loadVideoById)
2. Gemini AI Safety & Age Verification
3. Language & Topic Filter (All / Hindi / English / Craft)
4. PWA App Support (/manifest.json) for Home Screen Fullscreen Install
5. Parent Watch History + 1-Click Permanent Video Block
6. Interactive Age-Appropriate Brain Quiz Cards every 5 Reels
"""
import http.server
import json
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

HTML_PAGE = """<!DOCTYPE html>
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
    position: absolute; top: 0; left: 0; right: 0; z-index: 40;
    display: flex; justify-content: space-between; align-items: center;
    padding: 14px 16px;
    background: linear-gradient(to bottom, rgba(0,0,0,0.72), transparent);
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
    pointer-events: auto; background: rgba(250, 204, 21, 0.2); border: 1px solid rgba(250, 204, 21, 0.5);
    color: #fde047; padding: 5px 10px; border-radius: 999px; font-size: 0.76rem; font-weight: 800;
  }
  .parent-pill {
    pointer-events: auto; background: rgba(255,255,255,0.16); backdrop-filter: blur(8px);
    color: #fff; border: 1px solid rgba(255,255,255,0.22);
    padding: 6px 12px; border-radius: 999px; font-size: 0.76rem; font-weight: 700; cursor: pointer;
  }

  .video-wrapper {
    position: absolute; inset: 0;
    transform: scale(1.24);
    transform-origin: center center;
    pointer-events: none;
  }
  .video-wrapper iframe {
    width: 100%; height: 100%; border: none; pointer-events: none;
  }

  .pause-curtain {
    position: absolute; inset: 0; z-index: 18;
    background: rgba(0, 0, 0, 0.75); backdrop-filter: blur(8px);
    display: none; flex-direction: column; align-items: center; justify-content: center;
    pointer-events: none;
  }
  .pause-curtain.active { display: flex; }
  .pause-circle {
    width: 72px; height: 72px; border-radius: 50%;
    background: rgba(255, 255, 255, 0.18); border: 2px solid rgba(255,255,255,0.4);
    display: flex; align-items: center; justify-content: center; font-size: 2rem;
  }
  .pause-text { margin-top: 10px; font-size: 0.85rem; color: #e4e4e7; font-weight: 600; }

  .gesture-shield { position: absolute; inset: 0; z-index: 22; cursor: pointer; }

  .yt-actions {
    position: absolute; right: 12px; bottom: 88px; z-index: 30;
    display: flex; flex-direction: column; align-items: center; gap: 16px;
  }
  .action-item {
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    color: #fff; font-size: 0.72rem; font-weight: 600; cursor: pointer;
    text-shadow: 0 1px 3px rgba(0,0,0,0.9);
  }
  .action-circle {
    width: 44px; height: 44px; border-radius: 50%;
    background: rgba(255,255,255,0.15); backdrop-filter: blur(6px);
    display: flex; align-items: center; justify-content: center; font-size: 1.25rem;
  }
  .action-item.liked .action-circle { background: rgba(255, 0, 51, 0.85); }

  .yt-bottom-info {
    position: absolute; left: 14px; right: 72px; bottom: 22px; z-index: 25;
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

  /* Interactive Mini Quiz Overlay (every 5 Reels) */
  .quiz-overlay {
    position: absolute; inset: 0; z-index: 42;
    background: radial-gradient(circle at top, #1e1b4b, #09090b);
    display: none; flex-direction: column; justify-content: center; align-items: center;
    padding: 24px; text-align: center;
  }
  .quiz-card {
    background: #18181b; border: 2px solid #6366f1; border-radius: 22px;
    padding: 22px 18px; width: 100%; max-width: 360px;
  }
  .quiz-card h3 { color: #fde047; font-size: 1.2rem; margin-bottom: 10px; }
  .quiz-q { font-size: 1.02rem; color: #f8fafc; margin-bottom: 16px; line-height: 1.4; font-weight: 600; }
  .quiz-btn {
    display: block; width: 100%; padding: 12px; margin-bottom: 10px;
    border-radius: 12px; border: 1px solid #3f3f46; background: #27272a;
    color: #fff; font-size: 0.95rem; font-weight: 700; cursor: pointer;
  }

  .lock-screen {
    position: absolute; inset: 0; z-index: 45;
    display: flex; flex-direction: column; justify-content: center;
    align-items: center; text-align: center; padding: 28px; background: #09090b;
  }
  .lock-screen h2 { color: #facc15; font-size: 1.35rem; margin-bottom: 10px; }
  .lock-screen p { color: #d4d4d8; font-size: 0.92rem; line-height: 1.5; }

  /* Parent Modal */
  .modal {
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.9); z-index: 60;
    justify-content: center; align-items: center; padding: 14px;
  }
  .modal-card {
    background: #18181b; border: 1px solid #3f3f46; border-radius: 18px;
    width: 100%; max-width: 400px; max-height: 88dvh; overflow-y: auto; padding: 18px;
  }
  .modal-card h3 { color: #fff; margin-bottom: 10px; }
  .tabs { display: flex; gap: 8px; margin-bottom: 12px; }
  .tab-btn {
    flex: 1; padding: 8px; border-radius: 10px; border: 1px solid #3f3f46;
    background: #09090b; color: #a1a1aa; font-weight: 700; font-size: 0.8rem; cursor: pointer;
  }
  .tab-btn.active { background: #ff0033; color: #fff; border-color: #ff0033; }
  label { display: block; font-size: 0.78rem; color: #a1a1aa; margin: 9px 0 4px; font-weight: 700; }
  select, input {
    width: 100%; padding: 9px 10px; border-radius: 10px; border: 1px solid #3f3f46;
    background: #09090b; color: #fff; font-size: 0.9rem;
  }
  .btn-row { display: flex; gap: 10px; margin-top: 14px; }
  .save-btn { flex: 1; background: #ff0033; color: #fff; border: none; padding: 11px; border-radius: 10px; font-weight: 800; cursor: pointer; }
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
    <div class="yt-logo">▶ Shorts <span class="yt-badge" id="ageBadge">Kids</span></div>
    <div style="display:flex;gap:8px;align-items:center;">
      <div class="star-pill" id="starPill">⭐ 0</div>
      <button class="parent-pill" id="parentPill" onclick="openPinPrompt()">🔒 0m</button>
    </div>
  </div>

  <div class="video-wrapper">
    <div id="mainYtPlayer"></div>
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
  </div>

  <div class="yt-bottom-info">
    <div class="channel-row">
      <div class="avatar">K</div>
      <span class="channel-name" id="channelName">@KidsSafeLearn</span>
      <span class="ai-tag" id="aiVerifiedTag" style="display:none;">✓ AI Safe</span>
    </div>
    <div class="yt-title" id="videoTitle">Loading...</div>
  </div>

  <div id="quizOverlay" class="quiz-overlay"></div>
  <div id="lockOverlay" class="lock-screen" style="display:none;"></div>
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
        <button class="tab-btn" id="tabHistBtn" onclick="switchTab('history')">📜 Aaj Kya Dekha</button>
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
    </div>
  </div>
</div>

<script src="https://www.youtube.com/iframe_api"></script>
<script>
const QUIZZES = {
  "3-5": [
    {q: "🐘 Haathi (Elephant) ke kitne pair hote hain?", opts: ["4 Pair", "2 Pair"], ans: 0},
    {q: "🍎 Seb (Apple) kis rang ka hota hai?", opts: ["Laal (Red)", "Neela (Blue)"], ans: 0},
    {q: "🦷 Khana khane ke baad kya karna chahiye?", opts: ["Brush & Kulla", "Chocolates"], ans: 0}
  ],
  "6-9": [
    {q: "🌿 Ped (Trees) humein kaunsi gas dete hain?", opts: ["Oxygen", "Smoke"], ans: 0},
    {q: "➕ 5 + 7 kitna hota hai?", opts: ["12", "10"], ans: 0},
    {q: "☀️ Suraj kis disha (Direction) se ugta hai?", opts: ["Poorab (East)", "Pashchim (West)"], ans: 0}
  ],
  "10-14": [
    {q: "🪐 Hamare Solar System ka sabse bada grah kaunsa hai?", opts: ["Jupiter (Brihaspati)", "Mars"], ans: 0},
    {q: "💧 Paani ka chemical formula kya hai?", opts: ["H2O", "CO2"], ans: 0},
    {q: "🇮🇳 Bharat ka Rashtriya Pakshi kaunsa hai?", opts: ["Mor (Peacock)", "Kabootar"], ans: 0}
  ]
};

let currentSettings = {};
let reelList = [];
let currentIndex = 0;
let swipeCounter = 0;
let starsEarned = 0;
let ytPlayer = null;
let ytReady = false;
let isPaused = false;
let isMuted = false;
let sessionSeconds = 0;
let timerInterval = null;

function onYouTubeIframeAPIReady() {
  ytReady = true;
  if (reelList.length > 0 && currentSettings.is_enabled) {
    initSinglePlayer(reelList[0].video_id);
  }
}

function initSinglePlayer(firstVideoId) {
  if (ytPlayer) {
    ytPlayer.loadVideoById(firstVideoId);
    return;
  }
  ytPlayer = new YT.Player("mainYtPlayer", {
    videoId: firstVideoId,
    playerVars: {
      autoplay: 1,
      controls: 0,
      disablekb: 1,
      fs: 0,
      rel: 0,
      modestbranding: 1,
      playsinline: 1,
      iv_load_policy: 3
    },
    events: {
      onReady: (e) => {
        if (isMuted) e.target.mute(); else e.target.unMute();
        e.target.playVideo();
      },
      onStateChange: (e) => {
        if (e.data === YT.PlayerState.ENDED) {
          e.target.seekTo(0);
          e.target.playVideo();
        }
      },
      onError: () => {
        nextReel(true);
      }
    }
  });
}

function showMiniQuiz() {
  if (ytPlayer && ytPlayer.pauseVideo) ytPlayer.pauseVideo();
  const age = currentSettings.age_group || "3-5";
  const pool = QUIZZES[age] || QUIZZES["3-5"];
  const item = pool[Math.floor(Math.random() * pool.length)];
  const overlay = document.getElementById("quizOverlay");
  overlay.style.display = "flex";
  overlay.innerHTML = `
    <div class="quiz-card">
      <h3>🧠 Chhota Dimag Test!</h3>
      <div class="quiz-q">${item.q}</div>
      <button class="quiz-btn" onclick="answerMiniQuiz(${item.ans === 0})">${item.opts[0]}</button>
      <button class="quiz-btn" onclick="answerMiniQuiz(${item.ans === 1})">${item.opts[1]}</button>
    </div>
  `;
}

function answerMiniQuiz(isCorrect) {
  const overlay = document.getElementById("quizOverlay");
  if (isCorrect) {
    starsEarned += 1;
    document.getElementById("starPill").innerText = "⭐ " + starsEarned;
    overlay.innerHTML = `
      <div class="quiz-card">
        <h3>🎉 Shabash! +1 Star Mila!</h3>
        <p style="color:#cbd5e1;margin-bottom:14px;">Bilkul sahi jawab! Chalo agli video dekhte hain.</p>
        <button class="save-btn" style="width:100%;" onclick="closeQuizAndPlay()">Agli Video Chalayein ▶</button>
      </div>`;
  } else {
    overlay.innerHTML = `
      <div class="quiz-card">
        <h3>😊 Koi Baat Nahi!</h3>
        <p style="color:#cbd5e1;margin-bottom:14px;">Agli baar zaroor sahi hoga! Chalo aage badhte hain.</p>
        <button class="save-btn" style="width:100%;" onclick="closeQuizAndPlay()">Agli Video Chalayein ▶</button>
      </div>`;
  }
}

function closeQuizAndPlay() {
  document.getElementById("quizOverlay").style.display = "none";
  showReelAt(currentIndex + 1, true);
}

function showReelAt(index, skipQuiz=false) {
  if (!reelList.length) return;
  if (!skipQuiz && swipeCounter > 0 && swipeCounter % 5 === 0) {
    swipeCounter++;
    showMiniQuiz();
    return;
  }
  swipeCounter++;

  if (index < 0) index = reelList.length - 1;
  if (index >= reelList.length) {
    index = 0;
    refreshPoolSilently();
  }
  currentIndex = index;
  isPaused = false;
  document.getElementById("pauseCurtain").classList.remove("active");
  document.getElementById("likeBtn").classList.remove("liked");

  const item = reelList[currentIndex];
  document.getElementById("videoTitle").innerText = item.title;
  document.getElementById("channelName").innerText = `@KidsSafeLearn • ${currentSettings.age_group} Yrs`;
  document.getElementById("aiVerifiedTag").style.display = item.ai_verified ? "inline-block" : "none";

  // Log watch history silently for parent report
  fetch("/api/history", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({video_id: item.video_id, title: item.title})
  }).catch(() => {});

  if (ytReady && ytPlayer && typeof ytPlayer.loadVideoById === "function") {
    ytPlayer.loadVideoById(item.video_id);
    if (isMuted) ytPlayer.mute(); else ytPlayer.unMute();
  } else if (ytReady) {
    initSinglePlayer(item.video_id);
  }
}

function nextReel(skipQuiz=false) { showReelAt(currentIndex + 1, skipQuiz); }
function prevReel() { showReelAt(currentIndex - 1, true); }

function togglePlayPause() {
  if (!ytPlayer || typeof ytPlayer.pauseVideo !== "function") return;
  const curtain = document.getElementById("pauseCurtain");
  if (!isPaused) {
    isPaused = true;
    ytPlayer.pauseVideo();
    curtain.classList.add("active");
  } else {
    isPaused = false;
    curtain.classList.remove("active");
    if (!isMuted && ytPlayer.unMute) ytPlayer.unMute();
    ytPlayer.playVideo();
  }
}

function toggleSound(e) {
  e.stopPropagation();
  isMuted = !isMuted;
  if (ytPlayer) {
    isMuted ? ytPlayer.mute() : ytPlayer.unMute();
  }
  document.getElementById("soundIcon").innerText = isMuted ? "🔇" : "🔊";
  document.getElementById("soundLabel").innerText = isMuted ? "Muted" : "Sound";
}

function toggleLike(e) {
  e.stopPropagation();
  document.getElementById("likeBtn").classList.toggle("liked");
}

let touchStartY = 0;
const shield = document.getElementById("gestureShield");
shield.addEventListener("touchstart", (e) => { touchStartY = e.touches[0].clientY; }, {passive: true});
shield.addEventListener("touchend", (e) => {
  const dy = e.changedTouches[0].clientY - touchStartY;
  if (dy < -45) nextReel();
  else if (dy > 45) prevReel();
  else if (Math.abs(dy) < 12) togglePlayPause();
});
shield.addEventListener("click", (e) => { if (e.pointerType === "mouse") togglePlayPause(); });

async function refreshPoolSilently() {
  try {
    const res = await fetch("/api/feed");
    const data = await res.json();
    if (data.reels && data.reels.length > 0) reelList = data.reels;
  } catch (e) {}
}

async function initApp() {
  const res = await fetch("/api/feed");
  const data = await res.json();
  currentSettings = data.settings;
  updateTopHeader();

  const lockEl = document.getElementById("lockOverlay");
  if (!currentSettings.is_enabled) {
    if (ytPlayer && ytPlayer.pauseVideo) ytPlayer.pauseVideo();
    lockEl.style.display = "flex";
    lockEl.innerHTML = `
      <h2>⏸️ Abhi Videos Paused Hain</h2>
      <p>Parents ne abhi screen time band rakha hai.<br>Chalu karne ke liye upar <b>🔒</b> button dabayein.</p>`;
    return;
  }

  lockEl.style.display = "none";
  reelList = data.reels || [];
  swipeCounter = 0;
  if (reelList.length > 0) showReelAt(0, true);
  startWatchTracker();
}

function updateTopHeader() {
  const mins = Math.floor((currentSettings.today_seconds || 0) / 60);
  document.getElementById("ageBadge").innerText = currentSettings.age_group + " Yrs";
  document.getElementById("parentPill").innerText = "🔒 " + mins + "m";
}

function startWatchTracker() {
  if (timerInterval) clearInterval(timerInterval);
  sessionSeconds = 0;
  timerInterval = setInterval(async () => {
    if (!currentSettings.is_enabled || isPaused) return;
    sessionSeconds += 10;
    const resp = await fetch("/api/heartbeat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({seconds: 10})
    });
    const d = await resp.json();
    currentSettings.today_seconds = d.today_seconds;
    updateTopHeader();

    const limitMins = currentSettings.session_minutes;
    if (limitMins > 0 && sessionSeconds >= limitMins * 60) {
      clearInterval(timerInterval);
      if (ytPlayer && ytPlayer.pauseVideo) ytPlayer.pauseVideo();
      const lockEl = document.getElementById("lockOverlay");
      lockEl.style.display = "flex";
      lockEl.innerHTML = `
        <h2>⏰ ${limitMins} Minute Pure Ho Gaye!</h2>
        <p>Parents ne jitna time set kiya tha wo pura ho gaya hai.<br>Dobara chalane ke liye upar <b>🔒</b> PIN dalein.</p>`;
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
  document.getElementById("tabSetBtn").classList.toggle("active", tab === "settings");
  document.getElementById("tabHistBtn").classList.toggle("active", tab === "history");
  if (tab === "history") loadWatchHistory();
}

async function loadWatchHistory() {
  const box = document.getElementById("historyList");
  box.innerHTML = "Loading...";
  const res = await fetch("/api/history");
  const data = await res.json();
  if (!data.items || !data.items.length) {
    box.innerHTML = "<p style='font-size:0.8rem;color:#71717a;'>Aaj abhi tak koi video nahi dekhi gayi.</p>";
    return;
  }
  box.innerHTML = data.items.map(it => `
    <div class="hist-item">
      <div class="hist-title"><b>[${it.time}]</b> ${it.title}</div>
      ${it.blocked
        ? "<span style='font-size:0.72rem;color:#f87171;font-weight:700;'>Blocked</span>"
        : `<button class="blk-btn" onclick="blockVideo('${it.video_id}', this)">🚫 Block</button>`}
    </div>
  `).join("");
}

async function blockVideo(vid, btn) {
  await fetch("/api/block", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({video_id: vid})
  });
  btn.outerHTML = "<span style='font-size:0.72rem;color:#f87171;font-weight:700;'>Blocked</span>";
  reelList = reelList.filter(r => r.video_id !== vid);
}

function verifyPin() {
  const entered = document.getElementById("pinInput").value.trim();
  if (entered === currentSettings.parent_pin) {
    document.getElementById("pinStep").style.display = "none";
    document.getElementById("settingsStep").style.display = "block";
    switchTab("settings");
    document.getElementById("isEnabled").value = currentSettings.is_enabled ? "1" : "0";
    document.getElementById("ageGroup").value = currentSettings.age_group;
    document.getElementById("topicFilter").value = currentSettings.topic_filter || "all";
    document.getElementById("sessionMinutes").value = String(currentSettings.session_minutes);
    const mins = Math.floor((currentSettings.today_seconds || 0) / 60);
    document.getElementById("parentReport").innerText =
      `📊 Aaj Bachhe Ne Kul ${mins} Minute Video Dekha Hai.`;
  } else {
    alert("❌ Galat PIN! Default PIN 1234 hai.");
  }
}

async function saveParentSettings() {
  const payload = {
    is_enabled: document.getElementById("isEnabled").value === "1",
    age_group: document.getElementById("ageGroup").value,
    topic_filter: document.getElementById("topicFilter").value,
    session_minutes: parseInt(document.getElementById("sessionMinutes").value, 10),
    new_pin: document.getElementById("newPin").value.trim()
  };
  await fetch("/api/settings", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  closeModal();
  if ("serviceWorker" in navigator) { navigator.serviceWorker.register("/sw.js").catch(()=>{}); }
initApp();
}

if ("serviceWorker" in navigator) { navigator.serviceWorker.register("/sw.js").catch(()=>{}); }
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
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/sw.js":
            raw = open("sw.js", "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif parsed.path == "/api/version":
            self._send_json({"version": "7.1", "apk_url": os.getenv("APK_DOWNLOAD_URL", "")})
        elif parsed.path == "/manifest.json":
            self._send_json(MANIFEST_JSON)
        elif parsed.path == "/api/feed":
            settings = get_settings()
            reels = []
            if settings["is_enabled"]:
                reels = get_instant_reels(settings["age_group"], settings["topic_filter"], limit=18)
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
        print("================================================")
        print("▶ BalReels v7.0 (All-In-One Complete Edition) LIVE!")
        print(f"🌐 Chrome mein kholein: http://127.0.0.1:{PORT}/")
        print("🔒 Default Parent PIN: 1234")
        print("================================================")
        httpd.serve_forever()
