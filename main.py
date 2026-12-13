import configparser
import hashlib
import hmac
import logging
from urllib.parse import quote

import requests
from emoji import emojize
from flask import Flask, Response, abort, request

PYTHON_VERSION = "3.14"
DOCS_URL = f"https://python-docs-es.readthedocs.io/es/{PYTHON_VERSION}/CONTRIBUTING.html"
HASHTAG = "#PythonDocsEs"

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

config = configparser.ConfigParser()
config.read("config.ini")

TOKEN = config["DEFAULT"]["arigato"]
SECRET = config["DEFAULT"]["shhh"]
CHAT_ID = config["DEFAULT"]["donde"]


def emoji(name):
    return emojize(f":{name}:", language="alias")


def opened_pr_msg(pr):
    login = pr["user"]["login"]
    return (
        f"Nuevo *Pull-Request*! {emoji('mega')}\n"
        f"-> [{pr['title']}]({pr['html_url']})\n"
        f"Gracias [{login}](https://github.com/{login}) {emoji('relaxed')}"
    )


def share_links(pr):
    """Pre-filled share links for the social networks we use."""
    text = quote(
        "Acabo de contribuir a Python con una traducción al español"
        f" del archivo: {pr['html_url']} {HASHTAG}"
        f" ¡Únete a la iniciativa! {DOCS_URL}"
    )
    return {
        "Bluesky": f"https://bsky.app/intent/compose?text={text}",
        "Mastodon": f"https://mastodon.social/share?text={text}",
        "Fosstodon": f"https://fosstodon.org/share?text={text}",
        "LinkedIn": f"https://www.linkedin.com/sharing/share-offsite/?url={quote(DOCS_URL, safe='')}",
        "X": f"https://x.com/intent/post?text={text}",
    }


def merged_pr_msg(pr):
    login = pr["user"]["login"]
    tada = emoji("tada") * 3
    clap = emoji("clap") * 3
    links = " · ".join(f"[{name}]({url})" for name, url in share_links(pr).items())
    return (
        f"Nuevo *merge*! {tada}\n"
        f"-> [{pr['title']}]({pr['html_url']})\n"
        f"Gracias [{login}](https://github.com/{login}) {clap}\n"
        f"¡Comparte tu contribución! {links}"
    )


def process_data(data):
    """Return the Telegram message for a webhook payload, or None to ignore it."""
    pr = data.get("pull_request")
    if not pr:
        return None
    action = data.get("action")
    if action == "opened":
        return opened_pr_msg(pr)
    if action == "closed" and pr.get("merged"):
        return merged_pr_msg(pr)
    return None


def send_message(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": msg,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, data=data, timeout=10)
        resp.raise_for_status()
        chat = resp.json()["result"]["chat"]
        app.logger.info(
            "Sent to Telegram chat %s (%s)", chat["id"], chat.get("title") or chat.get("username")
        )
    except requests.RequestException as e:
        detail = e.response.text if e.response is not None else ""
        app.logger.error("Telegram request failed: %s %s", e, detail)


def valid_signature(payload, header):
    """Check GitHub's X-Hub-Signature-256 header against our secret."""
    if not header or not header.startswith("sha256="):
        return False
    digest = hmac.new(SECRET.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header, f"sha256={digest}")


@app.route("/webhook", methods=["POST"])
def respond():
    if not request.headers.get("X-Hub-Signature-256"):
        abort(400, "X-Hub-Signature-256 required")
    if not valid_signature(request.data, request.headers["X-Hub-Signature-256"]):
        abort(400, "Invalid Signature")

    data = request.get_json(silent=True)
    if data is None:
        abort(400, "Invalid JSON")

    pr = data.get("pull_request") or {}
    app.logger.info(
        "Webhook: event=%s action=%s merged=%s pr=%s",
        request.headers.get("X-GitHub-Event"), data.get("action"), pr.get("merged"), pr.get("html_url"),
    )

    msg = process_data(data)
    if msg:
        send_message(msg)
    else:
        app.logger.info("Ignored: nothing to announce")

    return Response(status=200)


if __name__ == "__main__":
    if TOKEN and SECRET and CHAT_ID:
        app.run(host="0.0.0.0")
    else:
        print("Error: problem with the configuration")
