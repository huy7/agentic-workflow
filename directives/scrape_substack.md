# Scrape Substack Publication

**Goal:** Scrape all post content from a given Substack publication using their hidden archive API and save the raw text/HTML to a JSON dataset.

## Inputs required from Orchestration
1. `publication`: The subdomain name of the publication (e.g. `lenny` for `lenny.substack.com`).
2. `output_file`: The path to save the resulting JSON (e.g. `.tmp/approach-1/exports/substack_posts.json`).
3. (Optional) `max_posts`: Limit the number of posts to fetch (default: scrape all).

## Execution Script to Run
- `execution/scrape_substack.py`

## Instructions
1. Install requirements if not present (`pip install -r .tmp/approach-1/requirements.txt`).
2. Run the script with the inputs:
   ```bash
   python .tmp/approach-1/execution/scrape_substack.py --publication "NAME" --output "PATH.json"
   ```
3. The script will output the results to the specified JSON file.

## Edge Cases
- **Paywalled Content:** The hidden API might only return the free preview portion of a paywalled article. If full access is needed, we would need to pass session cookies to the `requests` call, but for free/public scraping, this works.
- **Rate Limits:** Substack might block too many concurrent requests; the script fetches in pages of 50.
