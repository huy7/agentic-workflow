import modal
import json
import subprocess
from pathlib import Path

app = modal.App("claude-orchestrator")

# Read webhooks mapping
WEBHOOKS_FILE = Path(__file__).parent / "webhooks.json"

def get_webhooks():
    if WEBHOOKS_FILE.exists():
        with open(WEBHOOKS_FILE, "r") as f:
            return json.load(f)
    return {}

@app.function()
@modal.web_endpoint()
def list_webhooks():
    return get_webhooks()

@app.function()
@modal.web_endpoint()
def directive(slug: str):
    webhooks = get_webhooks()
    if slug not in webhooks:
        return {"error": "Webhook not found"}
    
    directive_file = webhooks[slug]
    # Further execution logic for the directive...
    return {"status": "success", "directive": directive_file}

@app.function()
@modal.web_endpoint()
def test_email():
    return {"status": "success", "message": "Email test endpoint"}
