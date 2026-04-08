import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token
BOT_TOKEN = os.getenv("BOT_TOKEN")

MANAGER_ID = int(os.getenv("MANAGER_ID"))
MANAGER_NAME = os.getenv("MANAGER_NAME")

CHANNEL_ID = os.getenv("CHANNEL_ID")
