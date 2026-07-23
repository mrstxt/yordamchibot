#!/usr/bin/env python3
"""Minimal test: Pyrogram run() method"""
import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

from pyrogram import Client, filters
import config

bot = Client("designer_bot", api_id=config.API_ID, api_hash=config.API_HASH, bot_token=config.BOT_TOKEN)

@bot.on_message(filters.private)
async def echo(c, m):
    log.info(f"✅ KELDI: [{m.from_user.first_name}] {m.text}")
    await m.reply(f"Siz yozdingiz: {m.text}")

log.info("Test bot run() usulida ishga tushmoqda...")
bot.run()
