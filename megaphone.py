from telethon import TelegramClient
import os
import re
from pathlib import Path
from datetime import timezone

# ==== CONFIG ==== #
API_ID =  0
API_HASH = ""
SESSION = "single_channel_dl"
DOWNLOAD_DIR = Path("Downloads")

# Map Telethon media types to folders
FOLDERS = {
    "photo": "Photos",
    "video": "Videos",
    "animation": "GIFs",
    "voice": "Voices",
    "audio": "Music",
    "document": "Documents",
    "sticker": "Stickers",
    "file": "Files"
}

# ==== UTILITY ==== #
def safe_name(name: str):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "_", name)
    return name.strip()[:120]

def choose_folder(msg):
    if msg.photo:
        return FOLDERS["photo"]
    if msg.video:
        return FOLDERS["video"]
    if getattr(msg, "animation", None):
        return FOLDERS["animation"]
    if getattr(msg, "voice", None):
        return FOLDERS["voice"]
    if getattr(msg, "audio", None):
        return FOLDERS["audio"]
    if getattr(msg, "sticker", None):
        return FOLDERS["sticker"]
    if msg.document:
        mime = getattr(msg.document, "mime_type", "") or ""
        if mime.startswith("image/"):
            return FOLDERS["photo"]
        if mime.startswith("video/"):
            return FOLDERS["video"]
        if mime.startswith("audio/"):
            return FOLDERS["audio"]
        return FOLDERS["document"]
    return FOLDERS["file"]  # fallback

# ==== MAIN ==== #
async def main():
    link = input("Enter channel/chat link (example: https://t.me/somechannel): ").strip()

    client = TelegramClient(SESSION, API_ID, API_HASH)
    await client.start()

    entity = await client.get_entity(link)
    chat_name = safe_name(entity.title if hasattr(entity, "title") else entity.username)
    chat_folder = DOWNLOAD_DIR / chat_name
    chat_folder.mkdir(parents=True, exist_ok=True)

    print(f"Downloading from: {chat_name}")

    async for msg in client.iter_messages(entity, reverse=False):
        if not msg.media:
            continue

        # Top-level folder: Date
        date_str = msg.date.astimezone(timezone.utc).strftime("%Y-%m-%d")
        date_folder = chat_folder / date_str
        date_folder.mkdir(parents=True, exist_ok=True)

        # Second-level folder: Time
        time_str = msg.date.astimezone(timezone.utc).strftime("%H-%M-%S")
        time_folder = date_folder / time_str
        time_folder.mkdir(parents=True, exist_ok=True)

        # Media type folder
        folder_name = choose_folder(msg)
        dest_folder = time_folder / folder_name
        dest_folder.mkdir(parents=True, exist_ok=True)

        # Filename
        if msg.file and getattr(msg.file, "name", None):
            filename = msg.file.name
        else:
            filename = f"{msg.id}.file"

        final_name = safe_name(filename)
        path = dest_folder / final_name

        if path.exists():
            print("Skipping existing:", final_name)
            continue

        print("Downloading:", date_str, time_str, folder_name, final_name)
        try:
            await client.download_media(msg, file=path)
        except:
            print("FAILED:", final_name)

    print("\nFinished!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
