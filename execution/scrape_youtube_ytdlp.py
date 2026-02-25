"""
scrape_youtube_ytdlp.py
-----------------------
Alternative YouTube channel scraper using yt-dlp instead of youtube-transcript-api.

yt-dlp is more resilient to YouTube's IP blocking because it authenticates as a
real YouTube client (Android/TV app) and handles bot-evasion internally. It does
not rely on the timedtext API that gets rate-limited.

Output format is identical to scrape_youtube.py so convert_youtube_csv.py works unchanged.

Usage:
    python execution/scrape_youtube_ytdlp.py \
        --channel-url "https://www.youtube.com/@Channel" \
        --output "exports/yt_raw.json" \
        [--cookies "youtube_cookies.txt"] \
        [--max-videos 20]
"""

import argparse
import json
import os
import re
import sys
import tempfile
import yt_dlp
from dotenv import load_dotenv

load_dotenv()


# ── Helpers ────────────────────────────────────────────────────────────────────

def build_ydl_opts(cookies_file=None, quiet=True):
    """Build yt-dlp options dict shared across all calls."""
    opts = {
        "quiet": quiet,
        "no_warnings": quiet,
        "ignoreerrors": True,          # skip unavailable videos
        "extract_flat": False,
        # Do NOT download audio/video — subtitles only
        "skip_download": True,
        "writesubtitles": True,        # manual captions
        "writeautomaticsub": True,     # auto-generated captions
        "subtitleslangs": ["en", "en-US", "en-GB", "en-orig"],
        "subtitlesformat": "json3",    # structured JSON (easier to parse than VTT)
        # web_creator client: resolves captions without Node.js n-challenge solver
        "extractor_args": {
            "youtube": {
                "player_client": ["web_creator"],
            }
        },
    }
    if cookies_file and os.path.exists(cookies_file):
        opts["cookiefile"] = cookies_file
        print(f"Using cookies from: {cookies_file}")
    return opts


def parse_json3_subtitle(json3_str):
    """
    Parse yt-dlp's json3 subtitle format into a plain transcript list.
    Each event has 'segs' containing text segments.
    Returns: list of {"text": str, "start": float, "duration": float}
    """
    try:
        data = json.loads(json3_str)
    except json.JSONDecodeError:
        return []

    snippets = []
    for event in data.get("events", []):
        start_ms = event.get("tStartMs", 0)
        dur_ms = event.get("dDurationMs", 0)
        segs = event.get("segs", [])
        text = "".join(s.get("utf8", "") for s in segs).strip()
        if text and text != "\n":
            snippets.append({
                "text": text,
                "start": round(start_ms / 1000, 3),
                "duration": round(dur_ms / 1000, 3),
            })
    return snippets


def get_transcript_via_ytdlp(video_id, ydl_opts):
    """
    Fetch subtitles for a single video using yt-dlp.
    Downloads subtitle JSON into a temp dir, reads and cleans it up.
    Returns (transcript_raw list, full_script str) or ([], "") on failure.
    """
    url = f"https://www.youtube.com/watch?v={video_id}"

    with tempfile.TemporaryDirectory() as tmpdir:
        out_template = os.path.join(tmpdir, "%(id)s.%(ext)s")
        opts = {**ydl_opts, "outtmpl": out_template}

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)

        if info is None:
            return [], ""

        # yt-dlp writes subtitle files as: <video_id>.<lang>.json3
        # Try all candidate language files
        for lang in ["en", "en-US", "en-GB", "en-orig"]:
            sub_path = os.path.join(tmpdir, f"{video_id}.{lang}.json3")
            if os.path.exists(sub_path):
                with open(sub_path, encoding="utf-8") as f:
                    content = f.read()
                snippets = parse_json3_subtitle(content)
                if snippets:
                    full_text = " ".join(s["text"] for s in snippets)
                    # Clean up excessive whitespace / newlines
                    full_text = re.sub(r"\s+", " ", full_text).strip()
                    return snippets, full_text

        return [], ""


# ── Channel discovery ──────────────────────────────────────────────────────────

def extract_video_id(url):
    """Return the video ID if this is a single watch URL, else None."""
    m = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else None



def get_channel_videos(channel_url, max_videos=None, ydl_opts=None):
    """
    Use yt-dlp's flat extraction to list all video IDs and metadata
    for a channel, without downloading anything.
    """
    print(f"Fetching video list for {channel_url}...")

    flat_opts = {
        **(ydl_opts or {}),
        "extract_flat": "in_playlist",
        "skip_download": True,
        "writesubtitles": False,
        "writeautomaticsub": False,
        "quiet": True,
        "playlistend": max_videos,      # None = all videos
    }

    with yt_dlp.YoutubeDL(flat_opts) as ydl:
        info = ydl.extract_info(channel_url, download=False)

    if not info:
        print("ERROR: Could not fetch channel info.", file=sys.stderr)
        return {}

    entries = info.get("entries", [])
    videos_data = {}
    for entry in entries:
        if not entry:
            continue
        vid = entry.get("id")
        if not vid:
            continue
        title = entry.get("title", "Unknown Title")
        # Best thumbnail: yt-dlp provides a list sorted by quality
        thumbnails = entry.get("thumbnails", [])
        thumbnail_url = thumbnails[-1].get("url", "") if thumbnails else (
            entry.get("thumbnail", "")
        )
        videos_data[vid] = {
            "id": vid,
            "url": f"https://youtube.com/watch?v={vid}",
            "title": title,
            "thumbnail": thumbnail_url,
        }

    total = len(videos_data)
    print(f"Found {total} video(s).")
    return videos_data


# ── Main scrape loop ───────────────────────────────────────────────────────────

def scrape_transcripts(videos_data, ydl_opts):
    total = len(videos_data)
    print(f"Fetching transcripts for {total} video(s). This may take a while...")

    for i, (vid, metadata) in enumerate(videos_data.items(), 1):
        try:
            snippets, full_text = get_transcript_via_ytdlp(vid, ydl_opts)
            if full_text:
                metadata["transcript_raw"] = snippets
                metadata["script"] = full_text
                if i % 10 == 0 or i == total:
                    print(f"  ...Progress: {i}/{total} done.")
            else:
                print(f"  [No transcript] Video {vid}: no English subtitles found.", file=sys.stderr)
                metadata["transcript_raw"] = []
                metadata["script"] = ""
                metadata["error"] = "No English subtitles available"
        except Exception as e:
            print(f"  [Skipped] Video {vid}: {e}", file=sys.stderr)
            metadata["transcript_raw"] = []
            metadata["script"] = ""
            metadata["error"] = str(e)

    return videos_data


# ── Entry point ────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Scrape YouTube channel transcripts using yt-dlp (bot-evasion resistant)"
    )
    parser.add_argument("--channel-url", required=True,
                        help="YouTube channel URL (e.g. https://www.youtube.com/@Channel)")
    parser.add_argument("--output", required=True,
                        help="Output JSON file path (e.g. exports/yt_raw.json)")
    parser.add_argument("--max-videos", type=int, default=None,
                        help="Max number of videos to scrape (default: all)")
    parser.add_argument("--cookies", type=str, default=None,
                        help="Path to Netscape cookies.txt to bypass bot protection")
    args = parser.parse_args()

    ydl_opts = build_ydl_opts(cookies_file=args.cookies)

    # ── Single video short-circuit ──────────────────────────────────────────
    single_vid = extract_video_id(args.channel_url)
    if single_vid:
        print(f"Single video mode: {single_vid}")
        videos_data = {
            single_vid: {
                "id": single_vid,
                "url": f"https://youtube.com/watch?v={single_vid}",
                "title": "Unknown Title",
                "thumbnail": "",
            }
        }
    else:
        videos_data = get_channel_videos(args.channel_url, max_videos=args.max_videos, ydl_opts=ydl_opts)
        if not videos_data:
            print("No videos found. Exiting.")
            return

    data = scrape_transcripts(videos_data, ydl_opts)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    successful = sum(1 for v in data.values() if v.get("script"))
    print(f"\nDone. {successful}/{len(data)} videos had transcripts. Saved to: {args.output}")


if __name__ == "__main__":
    main()
