import os, json, random, requests, time
from flask import Flask, jsonify
from bs4 import BeautifulSoup
from instagrapi import Client

# ================== CONFIG ==================
FOLDER_URL = os.getenv("DRIVE_FOLDER_URL")
HISTORY_FILE = "uploaded.json"
VIDEO_FILE = "video.mp4"

IG_USER = os.getenv("IG_USERNAME")
IG_PASS = os.getenv("IG_PASSWORD")

# Caption templates
CAPTIONS = [
    "🔥 Daily Reel\n{hashtags}",
    "💯 Watch till end\n{hashtags}",
    "🚀 Trending Now\n{hashtags}",
    "👀 Don’t blink\n{hashtags}",
    "🎬 Reel of the Day\n{hashtags}"
]

HASHTAGS = [
    "#reels #reelsinstagram #viral #trending",
    "#explore #explorepage #instagood",
    "#reelitfeelit #instareels",
    "#viralreels #reelsvideo",
    "#contentcreator #dailyreels"
]

# ============================================

app = Flask(__name__)

def load_history():
    if os.path.exists(HISTORY_FILE):
        return json.load(open(HISTORY_FILE))
    return []

def save_history(data):
    json.dump(data, open(HISTORY_FILE, "w"))

def get_random_caption():
    caption = random.choice(CAPTIONS)
    hashtags = random.choice(HASHTAGS)
    return caption.replace("{hashtags}", hashtags)

@app.route("/run", methods=["GET"])
def run_upload():
    try:
        uploaded = load_history()

        # ---- Scrape Google Drive folder ----
        html = requests.get(FOLDER_URL, timeout=30).text
        soup = BeautifulSoup(html, "html.parser")

        file_id = None
        for a in soup.find_all("a"):
            if "/file/d/" in str(a):
                fid = str(a).split("/file/d/")[1].split("/")[0]
                if fid not in uploaded:
                    file_id = fid
                    break

        if not file_id:
            return jsonify({
                "status": "no_new_video",
                "message": "All videos already uploaded"
            })

        # ---- Download video ----
        download_url = f"https://drive.google.com/uc?id={file_id}&export=download"
        r = requests.get(download_url, stream=True, timeout=60)

        with open(VIDEO_FILE, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)

        # ---- Instagram upload ----
        cl = Client()
        cl.login(IG_USER, IG_PASS)

        caption = get_random_caption()
        cl.clip_upload(VIDEO_FILE, caption)

        # ---- Save history ----
        uploaded.append(file_id)
        save_history(uploaded)

        return jsonify({
            "status": "uploaded",
            "caption": caption
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500
