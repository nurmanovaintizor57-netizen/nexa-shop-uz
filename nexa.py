import asyncio
import json
import logging
import os
import sqlite3
from aiohttp import web
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    PreCheckoutQuery,
    WebAppInfo,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "9026076332:AAG5gnJsmGPg6_Pgv9bT9PuzIVWRktCOk04")
ADMIN_ID = int(os.getenv("ADMIN_ID", "7992918113"))
WEBAPP_URL = os.getenv("RENDER_EXTERNAL_URL", "https://onrender.com")
PORT = int(os.getenv("PORT", 8080))
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "uzs_294")
CARD_NUMBER = os.getenv("CARD_NUMBER", "8600 0000 0000 0000")
CARD_HOLDER = os.getenv("CARD_HOLDER", "NEXASTORE ADMIN")
STAR_RATE_UZS = int(os.getenv("STAR_RATE_UZS", "300"))
DB_PATH = "nexastore_v2.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "CREATE TABLE IF NOT EXISTS products ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "category TEXT, name TEXT, desc TEXT, price_stars INTEGER, "
        "image TEXT, delivery_type TEXT, secret_data TEXT)"
    )
    c.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "user_id INTEGER PRIMARY KEY, full_name TEXT, username TEXT)"
    )
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        items = [
            ("premium", "Telegram Premium (1 oy)", "1 oylik rasmiy Telegram Premium Gift", 180, "https://flaticon.com", "donate", "Telegram @username manzilingizni yuboring:"),
            ("premium", "100 Telegram Stars", "Akkauntingizga 100 ta Stars tushiriladi", 115, "https://flaticon.com", "donate", "Telegram @username manzilingizni yuboring:"),
            ("pubg", "60 UC (PUBG Mobile)", "ID orqali 5-15 daqiqada tushiriladi", 55, "https://flaticon.com", "donate", "PUBG Mobile ID raqamingizni yuboring:"),
            ("pubg", "325 UC (PUBG Mobile)", "ID orqali tezkor rasmiy donat", 260, "https://flaticon.com", "donate", "PUBG Mobile ID raqamingizni yuboring:"),
            ("games", "100+10 Almaz (Free Fire)", "ID raqam orqali tezkor donat", 50, "https://flaticon.com", "donate", "Free Fire ID raqamingizni yuboring:"),
            ("other", "ChatGPT Plus (1 oy)", "Tayyor login va parol avtomatik beriladi", 140, "https://flaticon.com", "auto", "Login: nexavip@mail.com | Parol: Nexa2026!#"),
        ]
        c.executemany(
            "INSERT INTO products (category, name, desc, price_stars, image, delivery_type, secret_data) VALUES (?, ?, ?, ?, ?, ?, ?)",
            items,
        )
    conn.commit()
    conn.close()


def get_all_products():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM products")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_product(pid: int):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id = ?", (pid,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def add_product_db(cat, name, desc, price, img, dtype, secret):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO products (category, name, desc, price_stars, image, delivery_type, secret_data) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (cat, name, desc, price, img, dtype, secret),
    )
    conn.commit()
    conn.close()


def delete_product_db(pid: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE id = ?", (pid,))
    conn.commit()
    conn.close()


def save_user(user: types.User):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO users (user_id, full_name, username) VALUES (?, ?, ?)",
        (user.id, user.full_name, user.username or ""),
    )
    conn.commit()
    conn.close()


def get_users_count():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    cnt = c.fetchone()[0]
    conn.close()
    return cnt


def get_html(products_json: str, rate: int) -> str:
    tag_open = chr(60) + "script"
    tag_close = chr(60) + "/script" + chr(62)
    parts = [
        "<!DOCTYPE html><html lang='uz'><head><meta charset='UTF-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1.0,user-scalable=no'>",
        "<title>NexaStore</title>",
        tag_open + " src='https://telegram.org'>" + tag_close,
        "<style>",
        "body{background:#0b0f19;color:#f8fafc;font-family:sans-serif;padding:14px;margin:0}",
        ".hdr{text-align:center;padding:14px;background:#131b2e;border-radius:16px;margin-bottom:14px;border:1px solid #1e293b}",
        ".hdr h1{margin:0;font-size:22px;color:#60a5fa}",
        ".hdr p{margin:4px 0 0;font-size:12px;color:#94a3b8}",
        ".tabs{display:flex;gap:8px;overflow-x:auto;padding-bottom:10px;margin-bottom:10px}",
        ".tab{background:#131b2e;color:#94a3b8;border:1px solid #1e293b;padding:8px 12px;border-radius:10px;font-size:12px;white-space:nowrap;cursor:pointer}",
        ".tab.active{background:#3b82f6;color:#fff}",
        ".grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}",
        ".card{background:#131b2e;border:1px solid #1e293b;border-radius:14px;padding:12px;display:flex;flex-direction:column;justify-content:space-between}",
        ".card img{width:46px;height:46px;object-fit:contain;margin:4px auto 8px;display:block}",
        ".title{font-size:13px;font-weight:700;margin-bottom:4px}",
        ".desc{font-size:11px;color:#94a3b8;margin-bottom:10px}",
        ".btn1{background:#3b82f6;color:#fff;border:none;border-radius:8px;padding:8px;font-size:12px;font-weight:700;width:100%;margin-bottom:5px;cursor:pointer}",
        ".btn2{background:#1e293b;color:#cbd5e1;border:1px solid #334155;border-radius:8px;padding:6px;font-size:11px;width:100%;cursor:pointer}",
        "</style></head><body>",
        "<div class='hdr'><h1>NEXASTORE</h1><p>Donat va Avto-Savdo Do'koni</p></div>",
        "<div class='tabs'>",
        "<div class='tab active' onclick=\"fCat('all',this)\">Barchasi</div>",
        "<div class='tab' onclick=\"fCat('pubg',this)\">PUBG UC</div>",
        "<div class='tab' onclick=\"fCat('premium',this)\">TG Premium</div>",
        "<div class='tab' onclick=\"fCat('games',this)\">Free Fire</div>",
        "<div class='tab' onclick=\"fCat('other',this)\">Akkauntlar</div>",
        "</div><div class='grid' id='list'></div>",
        tag_open + ">",
        "const tg=window.Telegram.WebApp;tg.expand();tg.ready();",
        "const prods=" + products_json + ";const rate=" + str(rate) + ";",
        "const box=document.getElementById('list');",
        "function show(cat){box.innerHTML='';const arr=cat==='all'?prods:prods.filter(x=>x.category===cat);",
        "arr.forEach(i=>{const uzs=(i.price_stars*rate).toLocaleString('uz-UZ');const d=document.createElement('div');d.className='card';",
        "d.innerHTML='<div><img src=\"'+i.image+'\"><div class=\"title\">'+i.name+'</div><div class=\"desc\">'+i.desc+'</div></div><div><button class=\"btn1\" onclick=\"stars('+i.id+',this)\">⭐ '+i.price_stars+' Stars</button><button class=\"btn2\" onclick=\"card('+i.id+')\">💳 '+uzs+' som</button></div>';",
        "box.appendChild(d);});}",
        "function fCat(c,el){document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));el.classList.add('active');show(c);}",
        "show('all');",
        "async function stars(id,b){b.disabled=true;try{const r=await fetch('/create-invoice',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({product_id:id})});const d=await r.json();if(d.invoice_link){tg.openInvoice(d.invoice_link,s=>{b.disabled=false;if(s==='paid')tg.close();});}else{tg.showAlert('Xatolik');b.disabled=false;}}catch(e){b.disabled=false;}}",
        "function card(id){tg.sendData(JSON.stringify({action:'card_pay',product_id:id}));}",
        tag_close + "</body></html>",
    ]
    return "\n".join(parts)


class AddProd(StatesGroup):
    cat = State()
    dtype = State()
    name = State()
    desc = State()
    price = State()
    img = State()
    secret = State()


class CardPay(StatesGroup):
    receipt = State()


class DonateInput(StatesGroup):
    target = State()


logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def menu_kb(uid: int):
    kb = [
        [InlineKeyboardButton(text="🛍 NexaStore Do'konini ochish", web_app=WebAppInfo(url=WEBAPP_URL))],
        [
            InlineKeyboardButton(text="📦 Katalog (Botda)", callback_data="cat_all"),
            InlineKeyboardButton(text="👨‍💻 Admin", url=f"https://t.me{ADMIN_USERNAME}"),
        ],
    ]
    if uid == ADMIN_ID:
        kb.append([InlineKeyboardButton(text="⚙️ Admin Panel", callback_data="adm")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


@dp.message(CommandStart())
async def cmd_start(msg: types.Message, state: FSMContext):
    await state.clear()
    save_user(msg.from_user)
    await msg.answer(
        f"👋 Assalomu alaykum, <b>{msg.from_user.full_name}</b>!\n\n"
        "<b>NexaStore</b> — O'yin donatlari va raqamli xizmatlar do'koniga xush kelibsiz!",
        reply_markup=menu_kb(msg.from_user.id),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "cat_all")
async def show_cat(cb: types.CallbackQuery):
    prods = get_all_products()
    kb = [[InlineKeyboardButton(text=f"{p['name']} — ⭐ {p['price_stars']}", callback_data=f"vp_{p['id']}")] for p in prods]

