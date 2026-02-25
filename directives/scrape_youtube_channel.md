# Scrape YouTube Channel Transcripts

**Goal:** Scrape all video transcripts from a given YouTube channel and save them as a single JSON dataset for analysis, then optionally convert to a spreadsheet.

## Inputs required from Orchestration
1. `channel_url`: The URL of the YouTube channel (e.g. `https://www.youtube.com/@channelname`).
2. `output_file`: The path to save the resulting JSON (e.g. `exports/yt_transcripts.json`).
3. (Optional) `max_videos`: Limit the number of videos to scrape (default: scrape all).

## Execution Script to Run
- `execution/scrape_youtube.py`

## Instructions
1. Install requirements if not present (`pip install -r requirements.txt`).
2. Run the script with the inputs, and optionally provide a `cookies.txt` file (to bypass YouTube bot protection) via `--cookies`:
   ```bash
   python execution/scrape_youtube.py --channel-url "URL" --output "PATH.json" --cookies "youtube_cookies.txt"
   ```
3. To convert the scraped JSON into a clean spreadsheet with Title, URL, Thumbnail, Summary, and Script:
   ```bash
   python execution/convert_youtube_csv.py --input "PATH.json" --output "PATH.csv"
   ```
   *(Optional: append `--openai-key "YOUR_KEY"` to use an LLM for high-quality summaries, otherwise it does a basic text truncation).*
4. Read the output file or let the user know it finished.

## Edge Cases
- **No Transcripts:** Some videos might not have auto-generated or manual transcripts. The script will skip them and write a warning to standard output.
- **Large Channels:** For channels with 1000+ videos, it might take a few minutes. If a limit is provided, pass `--max-videos N`.

---

# Self-Annealing Notes: YouTube Transcript Scraping Bug Log

> All three local approaches were tested and failed. Read this before attempting any YouTube transcript work to avoid wasting time repeating the same dead ends.

---

## Bug 1 — `youtube-transcript-api` v1.2.4+: Broken API + IP Block

### Symptoms
- `AttributeError: type object 'YouTubeTranscriptApi' has no attribute 'get_transcript'`
- `IpBlocked` exception even after passing cookies
- `RequestBlocked` exception when using Webshare proxy

### Root Causes
1. **Breaking API change in v1.2.4:** The static `YouTubeTranscriptApi.get_transcript()` method was removed. The library is now object-oriented — you must instantiate first.
2. **Cookies can't be passed to the constructor.** The constructor signature is `YouTubeTranscriptApi(proxy_config=None, http_client=None)`. Cookies must be loaded into a `requests.Session` passed as `http_client`.
3. **IP block persists even with cookies.** Cookies bypass auth checks but not IP-level blocks. Requires residential proxies.
4. **Webshare proxy tier is wrong.** The Webshare "Proxy Server" / "Static Residential" tier is blocked by YouTube. Only true **Rotating Residential** proxies work (different plan, ~$5-10/mo more).

### Correct syntax (if you ever fix the proxy tier):
```python
import requests
from http.cookiejar import MozillaCookieJar
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import WebshareProxyConfig

session = requests.Session()
jar = MozillaCookieJar("youtube_cookies.txt")
jar.load(ignore_discard=True, ignore_expires=True)
session.cookies = jar

# Cookies go into http_client, NOT the constructor directly
api = YouTubeTranscriptApi(
    http_client=session,
    proxy_config=WebshareProxyConfig(proxy_username="...", proxy_password="...")
)
transcript = api.fetch("VIDEO_ID")
full_script = " ".join([s.text for s in transcript])
```

---

## Bug 2 — `yt-dlp` Python API: n-Challenge Requires Node.js

### Symptoms
- `WARNING: n challenge solving failed: Some formats may be missing. Ensure you have a supported JavaScript runtime`
- `WARNING: Only images are available for download`
- `ERROR: Requested format is not available`
- `info` dict returned as `None` even with `download=False`

### Root Cause
YouTube serves a JavaScript challenge ("n challenge") that must be solved client-side before serving any video/subtitle data. `yt-dlp`'s Python API requires **Node.js** to run the challenge solver script. Without it, `yt-dlp` falls back to a degraded mode that can only see image previews.

**Node.js is NOT installed on this machine.**

### Clients tested:
| Client | Result |
|---|---|
| `android` | Format not available |
| `web` | n-challenge fails, images only |
| `web_creator` | Lists subs via `--list-subs` CLI only; Python API still fails |
| `mweb` | No captions found |
| `tv_embedded` | Unsupported in this yt-dlp version |

### Why `--list-subs` CLI worked but not the Python API:
The CLI `--list-subs` with `web_creator` takes a different internal code path that avoids full format resolution. The Python `extract_info()` always triggers format resolution — which fails without Node.js.

---

## Bug 3 — `yt-dlp` CLI (subprocess): Format Resolution Always Fails

### Symptoms
- `[info] VIDEO_ID: Downloading subtitles: en-orig` — subtitles found!
- Immediately followed by: `ERROR: Requested format is not available`
- Subtitle `.json3` file is never written

### Root Cause
Even with `--skip-download`, `yt-dlp` resolves and validates a video/audio format before writing subtitle files. Without Node.js the format check fails and the whole process aborts before subs are saved.

### Key finding — actual language code:
YouTube uses `en-orig` (not `en`) for English auto-generated captions. Always include `en-orig` in the subtitle language list.

---

## ✅ Working Solution — Supadata REST API

### Why it works
Supadata handles all the bot evasion and n-challenge solving on their servers. We just hit a simple REST endpoint. No proxies, no cookies, no Node.js needed.

### Setup
1. Get a free API key at [dash.supadata.ai](https://dash.supadata.ai) (no credit card needed)
2. Add to `.env`: `SUPADATA_API_KEY=your_key_here`
3. Use `execution/scrape_youtube_supadata.py`

### Pricing
- 1 transcript = 1 credit
- Free tier: 100 credits/month
- A 142-video channel = 142 credits (~$0.50 on paid plan)

### API call
```python
import os, requests
resp = requests.get(
    "https://api.supadata.ai/v1/youtube/transcript",
    params={"videoId": "VIDEO_ID", "text": "true"},
    headers={"x-api-key": os.environ["SUPADATA_API_KEY"]}
)
data = resp.json()  # {"content": "full transcript text", "segments": [...]}
```


