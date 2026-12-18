
import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN")
DB = "jumong.db"

CLANS = {
    "buyeo": "🏯 بویو",
    "goguryeo": "🐉 گوگوریو",
    "han": "🏮 هان"
}

CHARACTERS = {
    "buyeo": ["تسو", "شاه گوموا"],
    "goguryeo": ["جومونگ", "سوسانو", "ماری", "اویی", "هیوبو"],
    "han": ["امپراتور هان", "یانگ‌جونگ"]
}

def database():
    con = sqlite3.connect(DB)
    con.execute("""
    CREATE TABLE IF NOT EXISTS players (
        user_id INTEGER PRIMARY KEY,
        clan TEXT,
        character TEXT,
        gold INTEGER DEFAULT 1000,
        army INTEGER DEFAULT 100
    )
    """)
    con.commit()
    return con

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏯 انتخاب قبیله", callback_data="clans")],
        [InlineKeyboardButton("👑 شخصیت من", callback_data="character")],
        [InlineKeyboardButton("💰 اقتصاد و طلا", callback_data="economy")],
        [InlineKeyboardButton("⚔️ ارتش من", callback_data="army")],
        [InlineKeyboardButton("🗺️ نقشه سرزمین‌ها", callback_data="map")],
        [InlineKeyboardButton("⚔️ نبرد", callback_data="battle")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🏯 به بازی افسانه جومونگ خوش آمدی!\n\n"
        "سه قبیله بزرگ منتظر فرمان تو هستند.",
        reply_markup=menu()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    con = database()
    cur = con.cursor()
    cur.execute("SELECT clan, character, gold, army FROM players WHERE user_id=?", (uid,))
    player = cur.fetchone()

    if q.data == "clans":
        kb = [[InlineKeyboardButton(name, callback_data="clan_"+key)]
              for key, name in CLANS.items()]
        await q.edit_message_text("قبیله خود را انتخاب کن:", reply_markup=InlineKeyboardMarkup(kb))

    elif q.data.startswith("clan_"):
        clan = q.data[5:]
        cur.execute("SELECT user_id FROM players WHERE user_id=?", (uid,))
        if cur.fetchone():
            cur.execute("UPDATE players SET clan=?, character=NULL WHERE user_id=?", (clan, uid))
        else:
            cur.execute("INSERT INTO players (user_id, clan) VALUES (?,?)", (uid, clan))
        con.commit()
        await q.edit_message_text(
            f"✅ قبیله تو انتخاب شد: {CLANS[clan]}\nحالا شخصیتت را انتخاب کن:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(c, callback_data="char_"+str(i))]
                for i, c in enumerate(CHARACTERS[clan])
            ])
        )
        context.user_data["characters"] = CHARACTERS[clan]

    elif q.data.startswith("char_"):
        chars = context.user_data.get("characters", [])
        index = int(q.data[5:])
        if index < len(chars):
            cur.execute("UPDATE players SET character=? WHERE user_id=?",
                        (chars[index], uid))
            con.commit()
            await q.edit_message_text("👑 شخصیت تو: "+chars[index], reply_markup=menu())

    elif q.data == "character":
        if player and player[0]:
            await q.edit_message_text(
                f"قبیله: {CLANS[player[0]]}\nشخصیت: {player[1] or 'انتخاب نشده'}",
                reply_markup=menu())
        else:
            await q.edit_message_text("ابتدا قبیله خود را انتخاب کن.", reply_markup=menu())

    elif q.data == "economy":
        if player:
            cur.execute("UPDATE players SET gold=gold+100 WHERE user_id=?", (uid,))
            con.commit()
            cur.execute("SELECT gold FROM players WHERE user_id=?", (uid,))
            gold = cur.fetchone()[0]
            await q.edit_message_text(
                f"💰 خزانه تو: {gold} طلا\n\n۱۰۰ طلا درآمد دوره‌ای دریافت کردی.",
                reply_markup=menu())
        else:
            await q.edit_message_text("ابتدا قبیله انتخاب کن.", reply_markup=menu())

    elif q.data == "army":
        if player:
            await q.edit_message_text(
                f"⚔️ نیروی ارتش تو: {player[3]} نفر",
                reply_markup=menu())
        else:
            await q.edit_message_text("ابتدا قبیله انتخاب کن.", reply_markup=menu())

    elif q.data == "map":
        await q.edit_message_text(
            "🗺️ نقشه سرزمین‌ها\n\n🏯 بویو: شمال شرقی\n🐉 گوگوریو: شمال\n🏮 هان: غرب\n\nمناطق دیگر در نسخه‌های بعدی اضافه می‌شوند.",
            reply_markup=menu())

    elif q.data == "battle":
        if player and player[0]:
            await q.edit_message_text(
                "⚔️ مرکز نبرد\n\n"
                "این بخش در نسخه اولیه نمایشی است.\n"
                "سیستم نبرد و تصرف سرزمین‌ها در مرحله بعد تکمیل می‌شود.",
                reply_markup=menu())
        else:
            await q.edit_message_text("ابتدا قبیله خود را انتخاب کن.", reply_markup=menu())

    con.close()

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")
    database()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    print("Jumong game is running!")
    app.run_polling()

if __name__ == "__main__":
    main()
