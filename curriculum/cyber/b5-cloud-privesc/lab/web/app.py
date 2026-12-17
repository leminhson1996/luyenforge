"""Link-preview service with a server-side request forgery bug. Lab use only."""
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.get("/")
def index():
    return jsonify(
        service="link-preview",
        usage="GET /preview?url=https://example.com returns the first 2000 characters of the page",
    )


@app.get("/preview")
def preview():
    url = request.args.get("url", "")
    if not url.startswith(("http://", "https://")):
        return jsonify(error="url must start with http:// or https://"), 400
    try:
        # the bug: the server fetches whatever URL it is given, from inside the network
        upstream = requests.get(url, timeout=3)
    except requests.RequestException as e:
        return jsonify(error=f"fetch failed: {type(e).__name__}"), 502
    return jsonify(status=upstream.status_code, body=upstream.text[:2000])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
