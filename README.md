# Telagram Discord Mirror

A lightweight Telegram userbot that forwards messages from a Telegram channel to a Discord channel via webhook. Supports text, images, and reply context.

## Requirements

- Python 3.10+
- Telegram API credentials from [my.telegram.org](https://my.telegram.org/apps)
- Discord webhook URL

## Setup

1. Clone the repo and install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Copy and fill in the config:

   ```bash
   cp config.example.json config.json
   ```

   | Key                   | Description                                   |
   | --------------------- | --------------------------------------------- |
   | `telegram_api_id`     | App api_id from my.telegram.org               |
   | `telegram_api_hash`   | App api_hash from my.telegram.org             |
   | `telegram_phone`      | Your phone number (e.g. +628xxx)              |
   | `source_channels`     | List of Telegram channel usernames to monitor |
   | `discord_webhook_url` | Discord webhook URL                           |
   | `bot_username`        | Display name in Discord                       |
   | `forward_media`       | Set to `true` to forward images and files     |
   | `forward_text`        | Set to `true` to forward text messages        |

3. Run the bot:
   ```bash
   python3 mirror.py
   ```
   On first run, you will be prompted to enter the OTP sent to your Telegram account.

## Docker

First-time login (interactive):

```bash
docker compose run --rm mirror-bot
```

Run in background:

```bash
docker compose up -d
```

View logs:

```bash
docker compose logs -f
```

## Notes

- The bot only reads messages and never sends anything on Telegram, so account ban risk is minimal.
- Session file is stored in `./session/` and persists across container restarts.
- Downloaded media files are deleted immediately after being sent to Discord.
