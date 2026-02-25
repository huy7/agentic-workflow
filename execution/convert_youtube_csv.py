import argparse
import json
import csv
import sys
import os

# Optional: Add LLM summarization if a library like OpenAI is installed
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

def generate_summary_local(text):
    """Fallback naive summary if no LLM provided."""
    if not text:
        return ""
    # Just grab the first ~300 characters as a rough 'summary' placeholder
    return text[:300] + "..." if len(text) > 300 else text

def generate_summary_llm(text, api_key):
    """Uses LLM to summarize text if API key is provided."""
    client = openai.OpenAI(api_key=api_key)
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that summarizes video transcripts accurately and concisely into 2-3 sentences."},
                {"role": "user", "content": f"Summarize the following video script:\n\n{text[:15000]}"} # limit text size
            ]
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error calling OpenAI: {e}", file=sys.stderr)
        return generate_summary_local(text)

def main():
    parser = argparse.ArgumentParser(description="Convert Youtube JSON to Spreadsheet")
    parser.add_argument("--input", required=True, help="Input JSON file path")
    parser.add_argument("--output", required=True, help="Output CSV file path")
    parser.add_argument("--openai-key", type=str, default=None, help="OpenAI API Key for summarization (optional)")

    args = parser.parse_args()

    if args.openai_key and not OPENAI_AVAILABLE:
        print("OpenAI key provided, but `openai` package is not installed. Please pip install openai.", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
         data = json.load(f)

    print(f"Loaded {len(data)} records. Formatting spreadsheet...")

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        # Required columns: link, thumbnail, title, video summarize, video script
        writer.writerow(["URL", "Thumbnail", "Title", "Video Summarize", "Video Script"])
        
        for k, item in data.items():
            link = item.get("url", "")
            thumbnail = item.get("thumbnail", "")
            title = item.get("title", "")
            script = item.get("script", "")
            
            summary = ""
            if script:
                if args.openai_key and OPENAI_AVAILABLE:
                    summary = generate_summary_llm(script, args.openai_key)
                else:
                    summary = generate_summary_local(script)
                    
            writer.writerow([link, thumbnail, title, summary, script])
            print(f"Processed: {title}")

    print(f"Successfully converted data to {args.output}")

if __name__ == "__main__":
    main()
