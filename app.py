#!/usr/bin/env python3
"""
OO SAY HI - Facebook +1 自動私訊機器人
========================================
收到 Facebook Webhook 推播就秒回，不是排程輪詢。

流程：
  1. 有人在指定貼文留言「+1」
  2. Facebook 立刻把 feed 事件推到 /webhook
  3. 程式用 Graph API POST /{comment_id}/private_replies
     以粉專身份私訊留言者（Facebook 官方的「私下回覆」功能）
  4. 同時在留言下方公開回覆一句，告訴對方已私訊
  5. 已處理過的留言 ID 寫入 seen.json，不會重複傳

也支援 Messenger：有人私訊「+1」就回同樣的訊息。

設定見 .env.example，訊息內容改 MESSAGE_TEMPLATE。
不要把真正的 PAGE_ACCESS_TOKEN 寫進程式碼或傳給別人。
"""
import json
import os
import time
from pathlib import Path

import requests
from flask import Flask, request

BASE_DIR = Path(__file__).parent
SEEN_FILE = BASE_DIR / "seen.json"

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
PAGE_ID = os.environ.get("PAGE_ID", "100063899612488")  # OO SAY HI
POST_ID = os.environ.get("POST_ID", "1610082284465077")  # 2026-09-24 富士山民宿那篇
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "oosayhi-verify-123")
TRIGGER = os.environ.get("TRIGGER", "+1")

# 私訊內容：使用者 2026-12-10 提供的版本。
MESSAGE_TEMPLATE = os.environ.get(
    "MESSAGE_TEMPLATE",
    "感謝你的喜歡，期待您也看到所想要的富士山\n"
    "\n"
    "我們住了三次的民宿，這次資訊：\n"
    "\n"
    "宿・山梨 山中湖｜Lucustre ラコストリ山中湖\n"
    "\n"
    "https://oosayhi.com/japan-yamanashi-lucustre-yamanakako/\n"
    "\n"
    "ラコストリ山中湖\n"
    "https://share.google/HX5ohMnSoTexjY99d",
)
PUBLIC_REPLY = os.environ.get(
    "PUBLIC_REPLY", "已私訊給你囉，請收一下 Messenger 陌生訊息，謝謝！"
)

GRAPH = "https://graph.facebook.com/v21.0"

app = Flask(__name__)


def load_seen():
    try:
        return set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))
    except Exception:
        return set()


def save_seen(seen):
    SEEN_FILE.write_text(
        json.dumps(sorted(seen), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def graph_post(path, payload):
    """呼叫 Graph API，回傳 (ok, data)。"""
    if not PAGE_ACCESS_TOKEN:
        print("[error] PAGE_ACCESS_TOKEN 未設定，無法發送")
        return False, {"error": "no token"}
    url = f"{GRAPH}/{path}"
    r = requests.post(
        url,
        params={"access_token": PAGE_ACCESS_TOKEN},
        json=payload,
        timeout=15,
    )
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text}
    print(f"[graph] POST {path} -> {r.status_code} {data}")
    return r.ok, data


def handle_comment(comment_id, text, post_id=None):
    seen = load_seen()
    if comment_id in seen:
        print(f"[skip] 已處理過 {comment_id}")
        return "already"
    if TRIGGER not in (text or ""):
        print(f"[skip] 不是 +1：{text!r}")
        return "not-trigger"
    if post_id and POST_ID and str(post_id) != str(POST_ID):
        print(f"[skip] 不是指定貼文：{post_id}")
        return "wrong-post"

    # 1. 私下回覆（私訊留言者）
    ok, _ = graph_post(
        f"{comment_id}/private_replies", {"message": MESSAGE_TEMPLATE}
    )
    if not ok:
        print(f"[fail] 私訊失敗 {comment_id}，不標記已處理，等等可重試")
        return "dm-failed"

    # 2. 公開回覆一句，讓對方知道去看私訊
    graph_post(f"{comment_id}/comments", {"message": PUBLIC_REPLY})

    seen.add(comment_id)
    save_seen(seen)
    print(f"[done] 已私訊 {comment_id}")
    return "done"


@app.get("/webhook")
def verify():
    """Meta 設定 Webhook 時會來驗證，照抄官方流程。"""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("[webhook] 驗證成功")
        return challenge or "", 200
    return "verification failed", 403


@app.post("/webhook")
def webhook():
    body = request.get_json(silent=True) or {}
    print(f"[webhook] {json.dumps(body, ensure_ascii=False)[:2000]}")
    if body.get("object") not in ("page",):
        return "ok", 200

    for entry in body.get("entry", []):
        # feed：貼文留言
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if change.get("field") != "feed":
                continue
            if value.get("item") != "comment" or value.get("verb") != "add":
                continue
            handle_comment(
                value.get("comment_id"),
                value.get("message", ""),
                value.get("post_id"),
            )
        # messaging：有人私訊粉專
        for event in entry.get("messaging", []):
            msg = event.get("message", {})
            text = msg.get("text", "")
            sender = event.get("sender", {}).get("id")
            if TRIGGER in text and sender:
                graph_post(
                    "me/messages",
                    {
                        "recipient": {"id": sender},
                        "message": {"text": MESSAGE_TEMPLATE},
                    },
                )
    return "ok", 200


@app.get("/")
def index():
    return "OO SAY HI +1 bot is running", 200


@app.get("/health")
def health():
    return {
        "ok": True,
        "page_id": PAGE_ID,
        "post_id": POST_ID,
        "trigger": TRIGGER,
        "token_set": bool(PAGE_ACCESS_TOKEN),
        "seen_count": len(load_seen()),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Listening on :{port}  POST_ID={POST_ID}  TRIGGER={TRIGGER!r}")
    app.run(host="0.0.0.0", port=port)
