import os
import asyncio
import logging
import edge_tts
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
import PyPDF2
import docx

# BOT TOKEN
TOKEN = "8783371677:AAH4xGn_XOh3E_t9A6cb0a-GyRyYvKS-cEw"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Foydalanuvchi sozlamalari (Standart: Madina, Normal tezlik)
user_data = {}

def get_text_from_file(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    try:
        if ext == '.pdf':
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() or ""
        elif ext == '.docx':
            doc = docx.Document(file_path)
            text = "\n".join([p.text for p in doc.paragraphs])
        elif ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
    except Exception as e:
        logging.error(f"Xato: {e}")
    return text

# Asosiy menyu (Pastki tugmalar)
def main_menu():
    buttons = [
        [InlineKeyboardButton(text="🌐 Tilni tanlash", callback_data="set_lang"),
         InlineKeyboardButton(text="⚡ Tezlikni sozlash", callback_data="set_speed")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# Tezlik menyusi (0.3x dan 1.5x gacha)
def speed_menu():
    buttons = [
        [InlineKeyboardButton(text="0.3x (Juda sekin)", callback_data="spd_-70%"),
         InlineKeyboardButton(text="0.5x (Sekin)", callback_data="spd_-50%")],
        [InlineKeyboardButton(text="1.0x (Normal)", callback_data="spd_+0%"),
         InlineKeyboardButton(text="1.5x (Tez)", callback_data="spd_+50%")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# Til menyusi
def lang_menu():
    buttons = [
        [InlineKeyboardButton(text="🇺🇿 O'zbekcha (Madina)", callback_data="lng_uz-UZ-MadinaNeural")],
        [InlineKeyboardButton(text="🇷🇺 Русский (Svetlana)", callback_data="lng_ru-RU-SvetlanaNeural")],
        [InlineKeyboardButton(text="🇺🇸 English (Guy)", callback_data="lng_en-US-GuyNeural")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = {"lang": "uz-UZ-MadinaNeural", "speed": "+0%"}
    
    await message.answer(
        "Salom! Men konspektlarni o'qib beruvchi botman.\n"
        "Sozlamalarni tanlang va fayl yuboring:",
        reply_markup=main_menu()
    )

@dp.callback_query(F.data == "set_speed")
async def show_speed(callback: CallbackQuery):
    await callback.message.edit_text("Ovoz tezligini tanlang:", reply_markup=speed_menu())

@dp.callback_query(F.data == "set_lang")
async def show_lang(callback: CallbackQuery):
    await callback.message.edit_text("O'qish tilini tanlang:", reply_markup=lang_menu())

@dp.callback_query(F.data == "back")
async def go_back(callback: CallbackQuery):
    await callback.message.edit_text("Sozlamalarni tanlang va fayl yuboring:", reply_markup=main_menu())

@dp.callback_query(F.data.startswith("spd_"))
async def save_speed(callback: CallbackQuery):
    speed_val = callback.data.split("_")[1]
    user_data[callback.from_user.id]["speed"] = speed_val
    await callback.answer(f"Tezlik saqlandi: {speed_val}")
    await callback.message.edit_text(f"✅ Tezlik o'rnatildi. Endi fayl yuboring.", reply_markup=main_menu())

@dp.callback_query(F.data.startswith("lng_"))
async def save_lang(callback: CallbackQuery):
    lang_val = callback.data.split("_")[1]
    user_data[callback.from_user.id]["lang"] = lang_val
    await callback.answer("Til tanlandi!")
    await callback.message.edit_text(f"✅ Til o'rnatildi. Endi fayl yuboring.", reply_markup=main_menu())

@dp.message(F.document)
async def handle_document(message: types.Message):
    user_id = message.from_user.id
    settings = user_data.get(user_id, {"lang": "uz-UZ-MadinaNeural", "speed": "+0%"})
    
    file_id = message.document.file_id
    file_ext = os.path.splitext(message.document.file_name)[1].lower()
    
    if file_ext in ['.pdf', '.docx', '.txt']:
        status = await message.answer("⏳ Matn tayyorlanmoqda...")
        
        file = await bot.get_file(file_id)
        temp_path = f"file_{file_id}{file_ext}"
        await bot.download_file(file.file_path, temp_path)
        
        text = get_text_from_file(temp_path)
        
        if text.strip():
            audio_path = f"out_{file_id}.mp3"
            communicate = edge_tts.Communicate(text[:2500], settings["lang"], rate=settings["speed"])
            await communicate.save(audio_path)
            
            await message.answer_voice(FSInputFile(audio_path), caption=f"🎙 Til: {settings['lang']}\n⚡ Tezlik: {settings['speed']}")
            os.remove(audio_path)
        
        os.remove(temp_path)
        await status.delete()

async def main():
    print("--- BOT ISHGA TUSHDI (0.3x, 0.5x va Til tanlash bilan) ---")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())