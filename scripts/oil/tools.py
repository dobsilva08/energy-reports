import os
import json
import re
import html
from datetime import datetime, timezone, timedelta
import requests

BRT = timezone(timedelta(hours=-3))


def ensure_dir(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)


def today_brt():
    return datetime.now(BRT).strftime("%Y-%m-%d")


def sentinel_trigger(path: str) -> bool:
    """
    Retorna True se já enviou hoje.
    Se não enviou, marca como enviado.
    """
    ensure_dir(path)

    tag = today_brt()

    if os.path.exists(path):
        try:
            data = json.load(open(path, "r"))
            if data.get("last_sent") == tag:
                return True
        except:
            pass

    return False

def mark_sent(path: str):
    ensure_dir(path)
    json.dump({"last_sent": today_brt()}, open(path, "w"))


def increment_counter(path: str, key: str) -> int:
    ensure_dir(path)
    if os.path.exists(path):
        data = json.load(open(path, "r"))
    else:
        data = {}

    data[key] = data.get(key, 0) + 1

    json.dump(data, open(path, "w"), indent=2)
    return data[key]


def send_telegram(msg: str, preview=False):
    token=os.getenv("TELEGRAM_BOT_TOKEN","").strip()
    chat_main=os.getenv("TELEGRAM_CHAT_ID_ENERGY","").strip()
    chat_test=os.getenv("TELEGRAM_CHAT_ID_TEST","").strip()
    thread=os.getenv("TELEGRAM_MESSAGE_THREAD_ID","").strip()
    chat=chat_test if preview and chat_test else chat_main
    if not token or not chat: raise RuntimeError("Telegram credentials not configured.")
    plain=html.unescape(re.sub(r"<[^>]+>","",msg)).replace("**","").replace("__","")
    chunks=[]
    while plain:
        if len(plain)<=3900: chunks.append(plain); break
        cut=plain.rfind("\n",0,3900)
        if cut<1900: cut=3900
        chunks.append(plain[:cut]); plain=plain[cut:].lstrip()
    url=f"https://api.telegram.org/bot{token}/sendMessage"
    for chunk in chunks:
        payload={"chat_id":chat,"text":chunk,"disable_web_page_preview":True}
        if thread: payload["message_thread_id"]=thread
        r=requests.post(url,json=payload,timeout=30); data=r.json()
        migrated=data.get("parameters",{}).get("migrate_to_chat_id") if isinstance(data,dict) else None
        if migrated:
            payload["chat_id"]=migrated
            r=requests.post(url,json=payload,timeout=30); data=r.json()
        if r.status_code>=400 or not data.get("ok"):
            raise RuntimeError(f"Telegram API error: {data}")
        result = data.get("result") or {}
        item = {
            "report_key": os.getenv("REPORT_ASSET", "unclassified"),
            "method": "sendMessage",
            "message_id": result.get("message_id"),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "date_brt": datetime.now(BRT).date().isoformat(),
            "run_id": os.getenv("GITHUB_RUN_ID"),
            "repository": os.getenv("GITHUB_REPOSITORY"),
        }
        os.makedirs("delivery", exist_ok=True)
        with open("delivery/telegram-delivery.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\\\\n")
    print(f"Telegram sent ({len(chunks)} message(s)).")
