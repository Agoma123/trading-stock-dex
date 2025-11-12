import requests

def send_discord_text(webhook_url: str, content: str):
    if not webhook_url:
        return False, "No webhook URL"
    try:
        r = requests.post(webhook_url, json={"content": content}, timeout=20)
        return r.ok, f"HTTP {r.status_code}"
    except Exception as e:
        return False, str(e)
