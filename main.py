#!/usr/bin/env python3
"""Designer Bot - Telegram Order Management System"""
import asyncio
from pyrogram import Client, filters
from pyrogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from database import Database
import config

db = Database()
bot = Client("designer_bot", api_id=config.API_ID, api_hash=config.API_HASH, bot_token=config.BOT_TOKEN)
user_session = Client("designer_user", api_id=config.API_ID, api_hash=config.API_HASH)
scheduler = AsyncIOScheduler()

# Admin holati
admin_logged_in = {}

# --- Klaviatura ---
def main_menu():
    return ReplyKeyboardMarkup([
        [KeyboardButton("📊 Statistika"), KeyboardButton("🔑 Kalit so'zlar")],
        [KeyboardButton("🎯 Maqsadlar"), KeyboardButton("👤 Profil")],
        [KeyboardButton("⚙️ Sozlamalar"), KeyboardButton("💳 Hisob-kitoblar")]
    ], resize_keyboard=True)

# --- Admin Panel ---
@bot.on_message(filters.command("start") & filters.private)
async def start(c, m):
    admin_logged_in[m.from_user.id] = False
    await m.reply("Assalomu alaykum! Iltimos, parolni kiriting:")

@bot.on_message(filters.private)
async def private_handler(c, m):
    uid = m.from_user.id
    settings = db.get_settings()
    
    # Login tekshiruvi
    if not admin_logged_in.get(uid, False):
        if m.text == settings[1]: # Parol
            admin_logged_in[uid] = True
            await m.reply("Xush kelibsiz!", reply_markup=main_menu())
        else:
            await m.reply("Xato parol!")
        return

    # Admin buyruqlari
    t = m.text
    if t == "📊 Statistika":
        s = db.get_stats()
        await m.reply(f"📈 **Statistika**\n\nJami: {s[0] or 0:,.0f} so'm\nJamg'arma: {s[1] or 0:,.0f} so'm\nSoni: {s[2]} ta")
    
    elif t == "🔑 Kalit so'zlar":
        k = db.get_keywords()
        await m.reply(f"🔍 **Kalit so'zlar:**\n{', '.join(k)}\n\nQo'shish: `add_soz` | O'chirish: `del_soz`")

    elif t.startswith("add_"):
        db.add_keyword(t.split("_")[1]); await m.reply("Qo'shildi.")

    elif t.startswith("del_"):
        db.del_keyword(t.split("_")[1]); await m.reply("O'chirildi.")

    elif t == "🎯 Maqsadlar":
        goals = db.get_goals()
        res = "🎯 **Maqsadlar:**\n"
        for g in goals: res += f"- {g[1]}: {g[3]:,.0f}/{g[2]:,.0f}\n"
        res += "\nYangi maqsad: `goal_Nomi_Summa`"
        await m.reply(res)

    elif t.startswith("goal_"):
        p = t.split("_"); db.add_goal(p[1], float(p[2])); await m.reply("Saqlandi.")

    elif t == "👤 Profil":
        s = db.get_settings()
        await m.reply(f"👤 **Profil:**\nKarta: `{s[2]}`\nJamg'arma: {s[3]}%\n\nO'zgartirish:\n`setcard_8600...` | `setperc_15` | `setpass_yangi`")

    elif t.startswith("setcard_"):
        db.update_settings(card=t.split("_")[1]); await m.reply("Karta yangilandi.")

    elif t.startswith("setperc_"):
        db.update_settings(perc=int(t.split("_")[1])); await m.reply("Foiz yangilandi.")

    elif t.startswith("setpass_"):
        db.update_settings(pw=t.split("_")[1]); await m.reply("Parol yangilandi.")

# --- Lidlar va Avto-karta (User Session) ---
@user_session.on_message(filters.group)
async def catcher(c, m):
    if m.chat.id == config.WORK_GROUP_ID: return
    if not m.from_user: return  # anonim admin/channel xabarlarini o'tkazib yuborish
    txt = (m.text or m.caption or "").lower()
    keys = db.get_keywords()
    if any(k in txt for k in keys):
        oid = db.add_order(m.from_user.id, m.from_user.first_name, m.from_user.username, m.chat.title, txt)
        btn = InlineKeyboardMarkup([[InlineKeyboardButton("Tasdiqlash", callback_data=f"ok_{oid}")]])
        await bot.send_message(config.WORK_GROUP_ID, f"🆕 **Yangi Lid!**\n\n👤 {m.from_user.first_name}\n📢 {m.chat.title}\n📝 {txt}", reply_markup=btn, message_thread_id=config.TOPIC_LIDLAR)

@user_session.on_message(filters.private)
async def auto_card(c, m):
    txt = (m.text or "").lower()
    if any(x in txt for x in ["karta", "tolov", "payme"]):
        if db.has_confirmed_order(m.from_user.id):
            s = db.get_settings()
            if s[2]: await m.reply(f"To'lov uchun karta: `{s[2]}`")

# --- Callback & Hisob-kitob ---
@bot.on_callback_query()
async def cb(c, q):
    if q.data.startswith("ok_"):
        oid = int(q.data.split("_")[1])
        db.update_order_status(oid, "confirmed")
        order = db.get_order(oid)
        btn = InlineKeyboardMarkup([[InlineKeyboardButton("💰 Hisob-kitob", callback_data=f"pay_{oid}")]])
        await bot.send_message(config.WORK_GROUP_ID, f"🛠 **Tasdiqlandi:**\nMijoz: {order[2]}\nIsh: {order[5]}", reply_markup=btn, message_thread_id=config.TOPIC_TASDIQLANGAN)
        await q.message.edit_text(q.message.text + "\n\n✅ TASDIQLANDI")

    elif q.data.startswith("pay_"):
        oid = q.data.split("_")[1]
        await bot.send_message(config.WORK_GROUP_ID, f"💳 **Hisob-kitob**\n\nSummani yozing: `pul_{oid}_500000`", message_thread_id=config.TOPIC_HISOB_KITOB)

@bot.on_message(filters.regex(r"pul_(\d+)_(\d+)") & filters.chat(config.WORK_GROUP_ID))
async def pay_done(c, m):
    oid, amt = int(m.matches[0].group(1)), float(m.matches[0].group(2))
    order = db.get_order(oid)
    s = db.get_settings()
    sav = (amt * s[3]) / 100
    db.update_order_status(oid, "completed", amt, sav)
    db.update_goal_progress(sav)
    
    await bot.send_message(config.WORK_GROUP_ID, f"🏁 **Tugatildi!**\n\nMijoz: {order[2]}\nJami: {amt:,.0f}\nMaqsadga: {sav:,.0f}", message_thread_id=config.TOPIC_TUGATILGAN)
    await bot.send_message(config.WORK_GROUP_ID, f"💰 **Jamg'arma:** {sav:,.0f} so'm qo'shildi.", message_thread_id=config.TOPIC_MAQSADLAR)
    await m.reply("✅ Bajarildi!")

# --- Eslatmalar ---
async def reminders():
    for status, topic in [("lid", config.TOPIC_LIDLAR), ("confirmed", config.TOPIC_TASDIQLANGAN)]:
        orders = db.get_active_orders(status)
        for o in orders:
            await bot.send_message(config.WORK_GROUP_ID, f"⏰ **Eslatma!**\nBitmagan ish: {o[2]}", message_thread_id=topic)

scheduler.add_job(reminders, "cron", hour=10)

async def main():
    await bot.start(); await user_session.start(); scheduler.start()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
