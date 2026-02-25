import argparse
import json
import requests
from bs4 import BeautifulSoup
import time
import sys

def fetch_archive(publication, offset=0, limit=50):
    url = f"https://{publication}.substack.com/api/v1/archive?sort=new&search=&offset={offset}&limit={limit}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
    }
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.json()

def clean_html(html_content):
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    return soup.get_text(separator="\n", strip=True)

def scrape_publication(publication, max_posts=None):
    results = []
    offset = 0
    limit = 50
    print(f"Fetching posts from {publication}.substack.com...")
    
    while True:
        try:
            posts = fetch_archive(publication, offset, limit)
            if not posts:
                break
                
            for post in posts:
                if max_posts and len(results) >= max_posts:
                    return results
                    
                post_data = {
                    "id": post.get("id"),
                    "title": post.get("title"),
                    "url": post.get("canonical_url"),
                    "date": post.get("post_date"),
                    "text": clean_html(post.get("body_html")),
                    "is_free": post.get("audience") == "everyone" or post.get("audience") == "free"
                }
                results.append(post_data)
                
            print(f"  ...Fetched {len(results)} posts.")
            offset += limit
            time.sleep(1) # Be polite
            
            # Substack API typically returns exactly what was asked, if it returns less, it's the end
            if len(posts) < limit:
                break
                
        except Exception as e:
            print(f"Error fetching archive at offset {offset}: {e}", file=sys.stderr)
            break
            
    return results

def main():
    parser = argparse.ArgumentParser(description="Scrape Substack Posts")
    parser.add_argument("--publication", required=True, help="Substack publication subdomain (e.g., 'lenny')")
    parser.add_argument("--output", required=True, help="Output CSV file path")
    parser.add_argument("--max-posts", type=int, default=None, help="Max posts to scrape")
    
    args = parser.parse_args()
    
    data = scrape_publication(args.publication, args.max_posts)
    
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
            
    print(f"Successfully saved {len(data)} posts to {args.output}")

if __name__ == "__main__":
    main()
