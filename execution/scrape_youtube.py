import argparse
import json
import scrapetube
import os
from dotenv import load_dotenv
load_dotenv()

import requests
from http.cookiejar import MozillaCookieJar
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import WebshareProxyConfig
import sys

def get_channel_videos(channel_url, max_videos=None):
    print(f"Fetching video IDs for {channel_url}...")
    try:
        videos = scrapetube.get_channel(channel_url=channel_url)
        videos_data = {}
        for i, video in enumerate(videos):
            if max_videos and i >= max_videos:
                break
            
            vid = video.get('videoId')
            # scrapetube returns various title dictionary structures
            title = video.get('title', {}).get('runs', [{}])[0].get('text', 'Unknown Title')
            
            # extract best thumbnail
            thumbnails = video.get('thumbnail', {}).get('thumbnails', [])
            thumbnail_url = thumbnails[-1].get('url') if thumbnails else ""
            
            videos_data[vid] = {
                "id": vid,
                "url": f"https://youtube.com/watch?v={vid}",
                "title": title,
                "thumbnail": thumbnail_url
            }
        return videos_data
    except Exception as e:
        print(f"Error fetching channel videos: {e}", file=sys.stderr)
        return []

def scrape_transcripts(videos_data, cookies_file=None):
    total = len(videos_data)
    print(f"Found {total} videos. Fetching transcripts. This might take a moment...")
    
    # Build a requests Session — the only way to pass cookies in v1.2.4+
    session = requests.Session()
    if cookies_file:
        jar = MozillaCookieJar(cookies_file)
        jar.load(ignore_discard=True, ignore_expires=True)
        session.cookies = jar
        print(f"Loaded cookies from {cookies_file}")
    
    # Build constructor kwargs
    kwargs = {"http_client": session}
    proxy_username = os.environ.get("WEBSHARE_USERNAME")
    proxy_password = os.environ.get("WEBSHARE_PASSWORD")
    if proxy_username and proxy_password:
        print("Using Webshare proxy configuration...")
        kwargs["proxy_config"] = WebshareProxyConfig(
            proxy_username=proxy_username,
            proxy_password=proxy_password,
        )
    
    # v1.2.4+: instantiate, then call .fetch()
    api = YouTubeTranscriptApi(**kwargs)
    
    for i, (vid, metadata) in enumerate(videos_data.items(), 1):
        try:
            transcript = api.fetch(vid)
            full_text = " ".join([snippet.text for snippet in transcript])
            
            metadata["transcript_raw"] = [{"text": s.text, "start": s.start, "duration": s.duration} for s in transcript]
            metadata["script"] = full_text
            
            if i % 10 == 0:
                print(f"  ...Progress: {i}/{total} transcripts fetched.")
        except Exception as e:
            print(f"  [Skipped] Video {vid}: {e}", file=sys.stderr)
            metadata["error"] = str(e)
            metadata["script"] = ""
            
    return videos_data

def main():
    parser = argparse.ArgumentParser(description="Scrape YouTube Transcripts")
    parser.add_argument("--channel-url", required=True, help="YouTube channel URL")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--max-videos", type=int, default=None, help="Max videos to scrape")
    parser.add_argument("--cookies", type=str, default=None, help="Path to Netscape cookies.txt file to bypass bot protection")
    
    args = parser.parse_args()
    
    videos_data = get_channel_videos(args.channel_url, args.max_videos)
    if not videos_data:
        print("No videos found or failed to fetch.")
        return
        
    data = scrape_transcripts(videos_data, cookies_file=args.cookies)
    
    # Dump full dictionary as JSON
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        
    print(f"Successfully saved {len(data)} video records to {args.output}")

if __name__ == "__main__":
    main()
