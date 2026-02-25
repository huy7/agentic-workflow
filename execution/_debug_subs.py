import yt_dlp, requests, json, sys

# Use yt-dlp info-only mode (no format resolution) to get the subtitle URL
opts = {
    "quiet": True,
    "skip_download": True,
    "ignoreerrors": True,
    "cookiefile": "youtube_cookies.txt",
    "extractor_args": {
        "youtube": {
            "player_client": ["web_creator"],
        }
    },
    # CRITICAL: prevent format resolution by setting simulate
    "simulate": True,
}

with yt_dlp.YoutubeDL(opts) as ydl:
    info = ydl.sanitize_info(
        ydl.extract_info("https://www.youtube.com/watch?v=2_DPnzoiHaY", download=False),
        remove_private=True
    )

if not info:
    print("ERROR: Got no info")
    sys.exit(1)

# Get subtitle URLs from the info dict
auto_caps = info.get("automatic_captions", {})
print("en* auto captions:", [k for k in auto_caps if k.startswith("en")])

for lang in ["en-orig", "en", "en-US", "en-GB"]:
    tracks = auto_caps.get(lang, [])
    json3_track = next((t for t in tracks if t.get("ext") == "json3"), None)
    if json3_track:
        url = json3_track["url"]
        print(f"Found {lang} json3 URL: {url[:80]}...")
        resp = requests.get(url, timeout=30)
        print(f"HTTP Status: {resp.status_code}, content length: {len(resp.content)}")
        with open(".tmp/test_sub_direct.json3", "w", encoding="utf-8") as f:
            f.write(resp.text)
        print("Saved to .tmp/test_sub_direct.json3")
        break
