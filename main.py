import asyncio
import logging
import os
import json
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_TG_ID = os.getenv("ADMIN_TG_ID")

if not BOT_TOKEN or not ADMIN_TG_ID:
    raise ValueError("BOT_TOKEN and ADMIN_TG_ID must be set in environment variables")

ADMIN_TG_ID = int(ADMIN_TG_ID)

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

BUTTONS_FILE = os.path.join(os.path.dirname(__file__), 'buttons.json')

def load_buttons():
    try:
        with open(BUTTONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error loading buttons.json: {e}")
        return []

buttons_config = load_buttons()

active_connections = set()

async def broadcast_action(action: str, value: int | str | None):
    message = json.dumps({"action": action, "value": value})
    for connection in list(active_connections):
        try:
            await connection.send_text(message)
        except Exception as e:
            logging.error(f"Error sending to websocket: {e}")
            if connection in active_connections:
                active_connections.remove(connection)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(dp.start_polling(bot))
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        active_connections.remove(websocket)

def get_reply_keyboard():
    keyboard = []
    row = []
    for btn in buttons_config:
        row.append(KeyboardButton(text=btn['label']))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

@dp.message(F.from_user.id != ADMIN_TG_ID)
async def ignore_non_admins(message: types.Message):
    pass

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer("Welcome to the Player Remote Bot!", reply_markup=get_reply_keyboard())

@dp.message(F.text)
async def handle_message(message: types.Message):
    if message.from_user.id != ADMIN_TG_ID:
        return
    
    for btn in buttons_config:
        if message.text == btn['label']:
            action = btn['action']
            value = btn.get('value')
            logging.info(f"Action triggered: {action}, value: {value}")
            await broadcast_action(action, value)
            return

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
