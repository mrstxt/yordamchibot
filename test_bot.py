#!/usr/bin/env python3
"""Test bot - minimal Pyrogram test"""
import asyncio
from pyrogram import Client, filters
import config

bot = Client("designer_bot", api_id=config.API_ID, api_hash=config.API_HASH, bot_token=config.BOT_TOKEN)

@bot.on_message(filters.private)
async def echo(c, m):
    print(f"📩 Xabar keldi: [{m.from_user.first_name}] {m.text}")
    await m.reply(f"Siz yozdingiz: {m.text}")

async def main():
    print("--- Test bot ishga tushmoqda ---")
    await bot.start()
    print("✅ Test bot ishga tushdi. /start yuboring!")
    
    # 60 soniya kutib, keyin to'xtatamiz
    await asyncio.sleep(60)
    
    await bot.stop()
    print("Test bot to'xtatildi.")

if __name__ == "__main__":
    asyncio.run(main())
