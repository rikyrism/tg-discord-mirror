import asyncio
import json
import os
import sys
import requests
from datetime import datetime, timezone
from telethon import TelegramClient, events

G  = "\033[92m"
Y  = "\033[93m"
R  = "\033[0m"
C  = "\033[96m"
RE = "\033[91m"
B  = "\033[1m"

EMBED_COLOR = 0xF0A500


def banner():
    print(f"""
{C}{B}========================================================
    TELEGRAM -> DISCORD MIRROR BOT
========================================================{R}
""")


def load_config():
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    if not os.path.exists(config_path):
        print(f"{RE}[!] File config.json tidak ditemukan!{R}")
        sys.exit(1)
    with open(config_path, "r") as f:
        config = json.load(f)
    return config


def ts():
    return datetime.now().strftime("%H:%M:%S")


def send_to_discord_embed(webhook_url, description, reply_text=None, file_path=None, bot_username="Mirror Bot", channel_name="", msg_link=None):
    try:
        now_iso = datetime.now(timezone.utc).isoformat()

        embed = {
            "color": EMBED_COLOR,
            "timestamp": now_iso,
            "footer": {
                "text": f"Telegram Mirror • {channel_name}"
            },
        }

        if reply_text:
            preview = reply_text[:300] + ("..." if len(reply_text) > 300 else "")
            embed["fields"] = [
                {
                    "name": "Replying to:",
                    "value": f">>> {preview}",
                    "inline": False,
                }
            ]

        if description:
            embed["description"] = description[:4000] + ("..." if len(description) > 4000 else "")

        if msg_link:
            embed["url"] = msg_link

        is_image = False
        filename = None
        mime = "application/octet-stream"
        if file_path and os.path.exists(file_path):
            file_ext = os.path.splitext(file_path)[1].lower()
            filename = os.path.basename(file_path)
            if file_ext in [".jpg", ".jpeg"]:
                mime = "image/jpeg"
                is_image = True
            elif file_ext == ".png":
                mime = "image/png"
                is_image = True
            elif file_ext == ".gif":
                mime = "image/gif"
                is_image = True
            elif file_ext == ".webp":
                mime = "image/webp"
                is_image = True
            elif file_ext == ".mp4":
                mime = "video/mp4"

            if is_image:
                embed["image"] = {"url": f"attachment://{filename}"}

        payload = {
            "username": bot_username,
            "embeds": [embed],
        }

        if file_path and os.path.exists(file_path):
            with open(file_path, "rb") as f:
                response = requests.post(
                    webhook_url,
                    data={"payload_json": json.dumps(payload)},
                    files={"file": (filename, f, mime)},
                    timeout=30,
                )
        else:
            response = requests.post(webhook_url, json=payload, timeout=30)

        if response.status_code in (200, 204):
            print(f"  {G}[+] Sent to Discord{R}")
        else:
            print(f"  {RE}[!] Discord error {response.status_code}: {response.text[:300]}{R}")

    except Exception as e:
        print(f"  {RE}[!] Failed to send: {e}{R}")


async def main():
    banner()

    config = load_config()

    api_id       = config.get("telegram_api_id")
    api_hash     = config.get("telegram_api_hash")
    phone        = config.get("telegram_phone")
    source_chs   = config.get("source_channels", [])
    webhook_url  = config.get("discord_webhook_url")
    bot_username = config.get("bot_username", "Mirror Bot")
    fwd_media    = config.get("forward_media", True)
    fwd_text     = config.get("forward_text", True)

    if not api_id or not api_hash:
        print(f"{RE}[!] Fill telegram_api_id and telegram_api_hash in config.json{R}")
        sys.exit(1)
    if not webhook_url or "XXXXX" in webhook_url:
        print(f"{RE}[!] Fill discord_webhook_url in config.json{R}")
        sys.exit(1)
    if not source_chs:
        print(f"{RE}[!] Fill source_channels in config.json{R}")
        sys.exit(1)

    print(f"{G}[+] API ID    : {api_id}{R}")
    print(f"{G}[+] Channel   : {', '.join(source_chs)}{R}")
    print(f"{G}[+] Webhook   : {webhook_url[:55]}...{R}")
    print(f"{Y}[*] Connecting to Telegram...{R}\n")

    session_dir  = os.path.join(os.path.dirname(__file__), "session")
    os.makedirs(session_dir, exist_ok=True)
    session_file = os.path.join(session_dir, "mirror_session")
    client = TelegramClient(session_file, api_id, api_hash)

    await client.start(phone=phone)
    me = await client.get_me()
    print(f"{G}[+] Logged in as: {me.first_name} (@{me.username}){R}")
    print(f"{C}[*] Watching: {', '.join(source_chs)}{R}\n")

    target_ids     = []
    channel_titles = {}
    for ch in source_chs:
        try:
            entity = await client.get_entity(ch)
            target_ids.append(entity.id)
            channel_titles[entity.id] = entity.title
            print(f"  {G}[+] {entity.title} (ID: {entity.id}){R}")
        except Exception as e:
            print(f"  {RE}[!] Failed: '{ch}': {e}{R}")

    if not target_ids:
        print(f"{RE}[!] No valid channels found.{R}")
        await client.disconnect()
        sys.exit(1)

    print()

    @client.on(events.NewMessage(chats=target_ids))
    async def handler(event):
        msg        = event.message
        chat       = await event.get_chat()
        chat_title = channel_titles.get(chat.id, getattr(chat, "title", "Unknown"))

        print(f"{Y}[{ts()}]{R} {B}[{chat_title}]{R}")

        text_content = msg.message or ""

        replied_text = None
        if msg.reply_to and msg.reply_to.reply_to_msg_id:
            try:
                replied_msg = await client.get_messages(entity=chat, ids=msg.reply_to.reply_to_msg_id)
                if replied_msg:
                    replied_text = replied_msg.message or "*(media only)*"
                print(f"  {C}[*] Reply context OK{R}")
            except Exception as e:
                print(f"  {Y}[~] Reply failed: {e}{R}")

        if not text_content and not fwd_media:
            return

        tmp_file = None
        if fwd_media and msg.media:
            try:
                print(f"  {C}[*] Downloading media...{R}")
                tmp_dir = os.path.join(os.path.dirname(__file__), "tmp")
                os.makedirs(tmp_dir, exist_ok=True)
                tmp_file = await client.download_media(msg.media, file=tmp_dir)
                print(f"  {G}[+] {tmp_file}{R}")
            except Exception as e:
                print(f"  {RE}[!] Download failed: {e}{R}")
                tmp_file = None

        if fwd_text or tmp_file:
            send_to_discord_embed(
                webhook_url=webhook_url,
                description=text_content if fwd_text else "",
                reply_text=replied_text,
                file_path=tmp_file,
                bot_username=bot_username,
                channel_name=chat_title,
            )

        if tmp_file and os.path.exists(tmp_file):
            os.remove(tmp_file)

    print(f"{G}{B}[+] Bot is running!{R}\n")
    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{Y}[!] Stopped.{R}")
