#!/usr/bin/env python3
"""Designer Bot - Telegram Order Management System"""
import asyncio
import os
import sys
import signal
import logging
from datetime import datetime
from pyrogram import Client, filters
from pyrogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from database import Database
import config

# Logging sozlamalari
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("bot_output.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger(__name__)

# Global o'zgaruvchilar (keyin main() ichida ishga tushiriladi)
db = None
bot = Client("designer_bot", api_id=config.API_ID, api_hash=config.API_HASH, bot_token=config.BOT_TOKEN)
user_session = Client("designer_user", api_id=config.API_ID, api_hash=config.API_HASH)
scheduler = AsyncIOScheduler()

# Admin holati
admin_logged_in = {}
bot_running = True

# --- Klaviatura ---
def main_menu():
    return ReplyKeyboardMarkup([
        [KeyboardButton("📊 Statistika"), KeyboardButton("🔑 Kalit so'zlar")],
        [KeyboardButton("🎯 Maqsadlar"), KeyboardButton("👤 Profil")],
        [KeyboardButton("⚙️ Sozlamalar"), KeyboardButton("💳 Hisob-kitoblar")]
    ], resize_keyboard=True)

# --- Admin Panel (Barcha shaxsiy xabarlar bitta handlerda) ---
@bot.on_message(filters.private)
async def handle_private(c, m):
    """Barcha shaxsiy xabarlarni boshqarish"""
    try:
        # Xavfsizlik: from_user va text ni tekshirish
        if not m.from_user:
            return
        uid = m.from_user.id
        text = m.text or ""
        
        # --- /start komandasi ---
        if text.startswith("/start"):
            admin_logged_in[uid] = False
            log.info(f"/start from {m.from_user.first_name} (ID: {uid})")
            await m.reply("Assalomu alaykum! Iltimos, parolni kiriting:")
            return
        
        settings = db.get_settings()
        if not settings:
            await m.reply("⚠️ Sozlamalar topilmadi. Iltimos, keyinroq urinib ko'ring.")
            return
        
        # --- Login tekshiruvi ---
        if not admin_logged_in.get(uid, False):
            if not text:  # Rasm/sticker kabi matnsiz xabarlarni o'tkazib yuborish
                return
            if text == settings[1]:  # Parol
                admin_logged_in[uid] = True
                log.info(f"User logged in: {m.from_user.first_name} (ID: {uid})")
                await m.reply("Xush kelibsiz!", reply_markup=main_menu())
            else:
                await m.reply("❌ Xato parol!")
            return
        
        # --- Admin buyruqlari ---
        t = text
        
        if t == "📊 Statistika":
            s = db.get_stats()
            await m.reply(
                f"📈 **Statistika**\n\n"
                f"Jami: {s[0] or 0:,.0f} so'm\n"
                f"Jamg'arma: {s[1] or 0:,.0f} so'm\n"
                f"Soni: {s[2]} ta"
            )
        
        elif t == "🔑 Kalit so'zlar":
            k = db.get_keywords()
            words_str = ", ".join(k) if k else "Hali yo'q"
            await m.reply(
                f"🔍 **Kalit so'zlar:**\n{words_str}\n\n"
                f"Qo'shish: `add_soz` | O'chirish: `del_soz`"
            )
        
        elif t.startswith("add_"):
            parts = t.split("_")
            if len(parts) > 1 and parts[1]:
                db.add_keyword(parts[1])
                await m.reply(f"✅ '{parts[1]}' qo'shildi.")
            else:
                await m.reply("⚠️ Format: `add_soz`")
        
        elif t.startswith("del_"):
            parts = t.split("_")
            if len(parts) > 1 and parts[1]:
                db.del_keyword(parts[1])
                await m.reply(f"❌ '{parts[1]}' o'chirildi.")
            else:
                await m.reply("⚠️ Format: `del_soz`")
        
        elif t == "🎯 Maqsadlar":
            goals = db.get_goals()
            res = "🎯 **Maqsadlar:**\n"
            if not goals:
                res += "Hozircha maqsadlar yo'q.\n"
            for g in goals:
                res += f"- {g[1]}: {g[3]:,.0f}/{g[2]:,.0f} so'm\n"
            res += "\nYangi maqsad: `goal_Nomi_Summa`"
            await m.reply(res)
        
        elif t.startswith("goal_"):
            p = t.split("_")
            if len(p) == 3:
                try:
                    db.add_goal(p[1], float(p[2]))
                    await m.reply(f"✅ Maqsad '{p[1]}' saqlandi.")
                except ValueError:
                    await m.reply("❌ Summa raqam bo'lishi kerak.")
            else:
                await m.reply("⚠️ Format: `goal_Nomi_Summa`")
        
        elif t == "👤 Profil":
            s = db.get_settings()
            await m.reply(
                f"👤 **Profil:**\n"
                f"Karta: `{s[2] or 'Kiritilmagan'}`\n"
                f"Jamg'arma: {s[3]}%\n\n"
                f"O'zgartirish:\n"
                f"`setcard_8600...` | `setperc_15` | `setpass_yangi`"
            )
        
        elif t.startswith("setcard_"):
            parts = t.split("_")
            if len(parts) > 1 and parts[1]:
                db.update_settings(card=parts[1])
                await m.reply("✅ Karta yangilandi.")
            else:
                await m.reply("⚠️ Format: `setcard_nomer`")
        
        elif t.startswith("setperc_"):
            parts = t.split("_")
            if len(parts) > 1 and parts[1]:
                try:
                    val = int(parts[1])
                    if 0 <= val <= 100:
                        db.update_settings(perc=val)
                        await m.reply(f"✅ Jamg'arma foizi {val}% ga yangilandi.")
                    else:
                        await m.reply("❌ Foiz 0-100 oralig'ida bo'lishi kerak.")
                except ValueError:
                    await m.reply("❌ Foiz raqam bo'lishi kerak.")
            else:
                await m.reply("⚠️ Format: `setperc_15`")
        
        elif t.startswith("setpass_"):
            parts = t.split("_")
            if len(parts) > 1 and parts[1]:
                db.update_settings(pw=parts[1])
                await m.reply("✅ Yangi parol o'rnatildi.")
            else:
                await m.reply("⚠️ Format: `setpass_yangi`")
        
        elif t == "⚙️ Sozlamalar" or t == "💳 Hisob-kitoblar":
            await m.reply("⚙️ Bu bo'lim hozircha ishga tushirilmagan.")
        
        else:
            # Noma'lum buyruq
            await m.reply("❓ Noma'lum buyruq. Iltimos, menyudan foydalaning.")
    
    except Exception as e:
        log.error(f"Xatolik (private_handler): {e}", exc_info=True)
        try:
            await m.reply(f"❌ Xatolik yuz berdi: {str(e)}")
        except:
            pass

# --- Lidlar va Avto-karta (User Session) ---
@user_session.on_message(filters.group)
async def catcher(c, m):
    try:
        if not m.from_user or not m.chat:
            return
        if m.chat.id == config.WORK_GROUP_ID:
            return
        txt = (m.text or m.caption or "").lower()
        if not txt:
            return
        keys = db.get_keywords()
        if any(k in txt for k in keys):
            oid = db.add_order(
                m.from_user.id,
                m.from_user.first_name or "Ismsiz",
                m.from_user.username or "",
                m.chat.title or "Noma'lum guruh",
                txt
            )
            btn = InlineKeyboardMarkup([[
                InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"ok_{oid}")
            ]])
            await bot.send_message(
                config.WORK_GROUP_ID,
                f"🆕 **Yangi Lid!**\n\n"
                f"👤 {m.from_user.first_name}\n"
                f"📢 {m.chat.title}\n"
                f"📝 {txt}",
                reply_markup=btn,
                message_thread_id=config.TOPIC_LIDLAR
            )
    except Exception as e:
        log.error(f"Xatolik (catcher): {e}")

@user_session.on_message(filters.private)
async def auto_card(c, m):
    try:
        if not m.from_user:
            return
        txt = (m.text or "").lower()
        if any(x in txt for x in ["karta", "tolov", "payme"]):
            if db.has_confirmed_order(m.from_user.id):
                s = db.get_settings()
                if s and s[2]:
                    await m.reply(f"💳 To'lov uchun karta: `{s[2]}`")
    except Exception as e:
        log.error(f"Xatolik (auto_card): {e}")

# --- Callback & Hisob-kitob ---
@bot.on_callback_query()
async def cb(c, q):
    try:
        if q.data.startswith("ok_"):
            oid = int(q.data.split("_")[1])
            db.update_order_status(oid, "confirmed")
            order = db.get_order(oid)
            if not order:
                await q.answer("Buyurtma topilmadi!", show_alert=True)
                return
            btn = InlineKeyboardMarkup([[
                InlineKeyboardButton("💰 Hisob-kitob", callback_data=f"pay_{oid}")
            ]])
            await bot.send_message(
                config.WORK_GROUP_ID,
                f"🛠 **Tasdiqlandi:**\n"
                f"Mijoz: {order[2]}\n"
                f"Ish: {order[5]}",
                reply_markup=btn,
                message_thread_id=config.TOPIC_TASDIQLANGAN
            )
            await q.message.edit_text(q.message.text + "\n\n✅ TASDIQLANDI")
            await q.answer("Tasdiqlandi!")

        elif q.data.startswith("pay_"):
            oid = q.data.split("_")[1]
            await bot.send_message(
                config.WORK_GROUP_ID,
                f"💳 **Hisob-kitob**\n\n"
                f"Summani yozing: `pul_{oid}_500000`",
                message_thread_id=config.TOPIC_HISOB_KITOB
            )
            await q.answer("Hisob-kitob boshlanishi uchun summa kiriting!")

    except Exception as e:
        log.error(f"Xatolik (callback): {e}")
        await q.answer("Xatolik yuz berdi!", show_alert=True)

@bot.on_message(filters.regex(r"pul_(\d+)_(\d+)"))
async def pay_done(c, m):
    try:
        if m.chat.id != config.WORK_GROUP_ID:
            return
        oid = int(m.matches[0].group(1))
        amt = float(m.matches[0].group(2))
        order = db.get_order(oid)
        if not order:
            await m.reply("❌ Buyurtma topilmadi!")
            return
        s = db.get_settings()
        sav = (amt * s[3]) / 100
        db.update_order_status(oid, "completed", amt, sav)
        db.update_goal_progress(sav)
        
        await bot.send_message(
            config.WORK_GROUP_ID,
            f"🏁 **Tugatildi!**\n\n"
            f"Mijoz: {order[2]}\n"
            f"Jami: {amt:,.0f}\n"
            f"Maqsadga: {sav:,.0f}",
            message_thread_id=config.TOPIC_TUGATILGAN
        )
        await bot.send_message(
            config.WORK_GROUP_ID,
            f"💰 **Jamg'arma:** {sav:,.0f} so'm qo'shildi.",
            message_thread_id=config.TOPIC_MAQSADLAR
        )
        await m.reply("✅ Bajarildi!")
        log.info(f"Payment completed: Order {oid}, Amount {amt}, Savings {sav}")
    
    except Exception as e:
        log.error(f"Xatolik (pay_done): {e}")
        await m.reply(f"❌ Xatolik: {e}")

# --- Eslatmalar ---
async def reminders():
    try:
        for status, topic in [("lid", config.TOPIC_LIDLAR), ("confirmed", config.TOPIC_TASDIQLANGAN)]:
            orders = db.get_active_orders(status)
            for o in orders:
                await bot.send_message(
                    config.WORK_GROUP_ID,
                    f"⏰ **Eslatma!**\nBitmagan ish: {o[2]}",
                    message_thread_id=topic
                )
    except Exception as e:
        log.error(f"Xatolik (reminders): {e}")

scheduler.add_job(reminders, "cron", hour=10)

# --- User Sessionni alohida ishga tushirish ---
async def start_user_session():
    """User Sessionni background taskda ishga tushirish"""
    try:
        log.info("User Session ishga tushmoqda. Agar terminalda raqam so'ralsa, kiriting.")
        await asyncio.wait_for(user_session.start(), timeout=300)
        log.info("✅ User Session ishga tushdi.")
    except asyncio.TimeoutError:
        log.warning("⚠️ User Session start timed out (5 min). Bot continues without user session.")
    except Exception as e:
        log.warning(f"⚠️ User Sessionda xatolik: {e}")
        log.warning("Bot foydalanuvchi sessiyasisiz ishda davom etadi.")

# --- Signal handler (Ctrl+C) ---
def signal_handler(sig, frame):
    global bot_running
    log.info("Signal qabul qilindi, bot to'xtatilmoqda...")
    bot_running = False

async def shutdown():
    """Botni tozalab to'xtatish"""
    log.info("Bot to'xtatilmoqda...")
    scheduler.shutdown(wait=False)
    try:
        await bot.stop()
    except:
        pass
    try:
        await user_session.stop()
    except:
        pass
    log.info("✅ Bot to'xtatildi.")

async def main():
    global db
    log.info("--- Designer Bot ishga tushmoqda ---")
    
    # Config tekshiruvi
    if config.API_ID == 1234567 or "your_bot" in str(config.BOT_TOKEN):
        log.error("❌ XATOLIK: config.py fayliga o'z ma'lumotlaringizni kiriting!")
        return

    # Botni ishga tushirish (BIRINCHI: session fayl yaratiladi)
    try:
        await bot.start()
        log.info("✅ Bot (Admin) sessiyasi ishga tushdi.")
    except Exception as e:
        log.error(f"❌ Botni ishga tushirishda xatolik: {e}")
        return

    # KEYIN: Ma'lumotlar bazasini ishga tushirish
    try:
        db = Database()
        log.info("✅ Ma'lumotlar bazasi ishga tushdi.")
    except Exception as e:
        log.error(f"❌ DB xatolik: {e}")
        await bot.stop()
        return

    # User Sessionni background taskda ishga tushirish
    asyncio.create_task(start_user_session())

    # Schedulerni ishga tushirish
    scheduler.start()
    log.info("✅ Eslatmalar tizimi (Scheduler) ishga tushdi.")
    log.info("--- Bot hozirda ishlamoqda! ---")

    # Bot ishlashini kutish (Ctrl+C bilan to'xtatiladi)
    try:
        while bot_running:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass
    finally:
        await shutdown()

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        log.error(f"ASOSIY XATOLIK: {e}")
