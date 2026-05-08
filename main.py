import asyncio
import logging
import os
import shlex
import json
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn
import db

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_TG_ID = os.getenv("ADMIN_TG_ID")

if not BOT_TOKEN or not ADMIN_TG_ID:
    raise ValueError("BOT_TOKEN and ADMIN_TG_ID must be set in environment variables")

ADMIN_TG_ID = int(ADMIN_TG_ID)

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Initialize DB
db.init_db()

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

def get_dynamic_keyboard():
    buttons = db.get_all_buttons()
    keyboard = []
    row = []
    for btn in buttons:
        callback_data = f"action:{btn['action']}:{btn['value'] if btn['value'] is not None else ''}"
        row.append(InlineKeyboardButton(text=btn['name'], callback_data=callback_data))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

@dp.message(F.from_user.id != ADMIN_TG_ID)
async def ignore_non_admins(message: types.Message):
    pass

@dp.callback_query(F.from_user.id != ADMIN_TG_ID)
async def ignore_non_admins_callbacks(callback: types.CallbackQuery):
    pass

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer("Welcome to the Player Remote Bot!", reply_markup=get_dynamic_keyboard())

@dp.message(Command("add_btn"))
async def cmd_add_btn(message: types.Message):
    # Format: /add_btn "Name" action value
    # Example: /add_btn "Вперед 15" forward 15
    try:
        args_str = message.text.split(maxsplit=1)[1]
        args = shlex.split(args_str)
        
        name = args[0]
        action = args[1]
        value = int(args[2]) if len(args) > 2 else None
        
        db.add_button(name, action, value)
        await message.answer(f"Button '{name}' added.", reply_markup=get_dynamic_keyboard())
    except Exception as e:
        await message.answer(f"Usage: /add_btn \"Name\" action [value]\nError: {e}")

@dp.message(Command("rm_btn"))
async def cmd_rm_btn(message: types.Message):
    try:
        btn_id = int(message.text.split()[1])
        db.remove_button(btn_id)
        await message.answer(f"Button {btn_id} removed.", reply_markup=get_dynamic_keyboard())
    except Exception as e:
        await message.answer(f"Usage: /rm_btn <id>\nError: {e}")

@dp.message(Command("list_btns"))
async def cmd_list_btns(message: types.Message):
    buttons = db.get_all_buttons()
    if not buttons:
        await message.answer("No buttons.")
        return
    text = "\n".join([f"{b['id']}: {b['name']} ({b['action']} {b['value'] if b['value'] is not None else ''})" for b in buttons])
    await message.answer(text)

@dp.callback_query(F.data.startswith("action:"))
async def handle_action(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    action = parts[1]
    value_str = parts[2] if len(parts) > 2 and parts[2] else None
    
    value = None
    if value_str is not None:
        try:
            value = int(value_str)
        except ValueError:
            value = value_str
            
    logging.info(f"Action triggered: {action}, value: {value}")
    await broadcast_action(action, value)
    await callback.answer(f"Action: {action}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
