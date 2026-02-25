---
description: Scrape content from a YouTube channel and/or Substack publication
---
When the user asks to run this workflow, check if they provided a `youtube_url`, a `substack_name`, or both. If neither is provided, ask them which one(s) they want to scrape. Run only the steps corresponding to the provided parameters.

1. Ensure the `exports` directory exists: Run `mkdir -Force exports`
// turbo
2. [If youtube_url is provided] Run the YouTube scraper: `python execution/scrape_youtube.py --channel-url "[YOUTUBE_URL]" --output "exports/yt_raw.json"`
// turbo
3. [If youtube_url is provided] Convert the YouTube data to CSV: `python execution/convert_youtube_csv.py --input "exports/yt_raw.json" --output "exports/yt_final.csv"`
// turbo
4. [If substack_name is provided] Run the Substack scraper: `python execution/scrape_substack.py --publication "[SUBSTACK_NAME]" --output "exports/substack_raw.json"`
5. Inform the user that the final results are safely stored in the `exports/` folder.
