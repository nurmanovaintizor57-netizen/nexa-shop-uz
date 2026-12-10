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

# ================= SOZLAMALAR =================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9026076332:AAG5gnJsmGPg6_Pgv9bT9PuzIVWRktCOk04")
ADMIN_ID = int(os.getenv("ADMIN_ID", "7992918113"))
WEBAPP_URL = os.getenv("RENDER_EXTERNAL_URL", "https://onrender.com")
PORT = int(os.getenv("PORT", 8080))
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "uzs_294")

CARD_NUMBER = os.getenv("CARD_NUMBER", "8600 0000 0000 0000")
CARD_HOLDER = os.getenv("CARD_HOLDER", "NEXASTORE ADMIN")
STAR_RATE_UZS = int(os.getenv("STAR_RATE_UZS", "300"))

# ================= MA'LUMOTLAR BAZASI (SQLite) =================
DB_PATH = "nexastore_v2.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            desc TEXT NOT NULL,
            price_stars INTEGER NOT NULL,
            image TEXT NOT NULL,
            delivery_type TEXT NOT NULL,
            secret_data TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT,
            username TEXT
        )
    """)
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        default_products = [
            (
                "premium",
                "⭐️ Telegram Premium (1 oy)",
                "Profilingizga 1 oylik rasmiy Telegram Premium sovg'a qilinadi",
                180,
                "https://flaticon.com",
                "donate",
                "Telegram @username manzilingizni yuboring (Masalan: @uzs_294):",
            ),
            (
                "premium",
                "✨ 100 Telegram Stars",
                "Akkauntingizga 100 ta Stars tushirib beriladi",
                115,
                "https://flaticon.com",
                "donate",
                "Stars tushirilishi kerak bo'lgan Telegram @username manzilingizni yuboring:",
            ),
            (
                "pubg",
                "🔫 60 UC (PUBG Mobile)",
                "ID orqali 5-15 daqiqada tushirib beriladi (Global)",
                55,
                "https://flaticon.com",
                "donate",
                "PUBG Mobile o'yin ID raqamingizni yuboring (Masalan: 5123456789):",
            ),
            (
                "pubg",
                "🔫 325 UC (PUBG Mobile)",
                "ID orqali tezkor rasmiy to'ldirish (Global)",
                260,
                "https://flaticon.com",
                "donate",
                "PUBG Mobile o'yin ID raqamingizni yuboring (Masalan: 5123456789):",
            ),
            (
                "games",
                "💎 100+10 Almaz (Free Fire)",
                "ID raqam orqali tezkor donat",
                50,
                "https://flaticon.com",
                "donate",
                "Free Fire o'yin ID raqamingizni yuboring:",
            ),
            (
                "other",
                "🤖 ChatGPT Plus (1 oy)",
                "To'lovdan so'ng tayyor login va parol avtomatik beriladi",
                140,
                "https://flaticon.com",
                "auto",
                "Login: nexavip@mail.com | Parol: Nexa2026!#",
            ),
        ]
        c.executemany(
            "INSERT INTO products (category, name, desc, price_stars, image, delivery_type, secret_data) VALUES (?, ?, ?, ?, ?, ?, ?)",
            default_products,
        )
    conn.commit()
    conn.close()

def get_all_products():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM products")
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows

def get_product(prod_id: int):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id = ?", (prod_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def add_product_db(category, name, desc, price_stars, image, delivery_type, secret_data):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO products (category, name, desc, price_stars, image, delivery_type, secret_data) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (category, name, desc, price_stars, image, delivery_type, secret_data),
    )
    conn.commit()
    conn.close()

def delete_product_db(prod_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE id = ?", (prod_id,))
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
    count = c.fetchone()[0]
    conn.close()
    return count

# ================= MINI APP (HTML + CSS + JS) =================
MINI_APP_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
    <title>NexaStore | Donat & Avto-Do'kon</title>
    <script src="https://telegram.org"></script>
    <style>
        :root {
            --bg: #0b0f19;
            --card: #131b2e;
            --border: rgba(56, 189, 248, 0.22);
            --text: #f8fafc;
            --hint: #94a3b8;
            --accent: linear-gradient(135deg, #3b82f6, #8b5cf6);
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
        body { background: var(--bg); color: var(--text); padding: 14px; padding-bottom: 50px; }
        .header {
            text-align: center;
            padding: 14px;
            background: radial-gradient(circle at top, rgba(59,130,246,0.2), transparent 70%);
            border-radius: 18px;
            margin-bottom: 14px;
            border: 1px solid var(--border);
        }
        .header h1 {
            font-size: 22px;
            font-weight: 800;
            background: linear-gradient(90deg, #60a5fa, #c084fc, #fbbf24);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .header p { font-size: 12px; color: var(--hint); margin-top: 3px; }
        .tabs {
            display: flex;
            gap: 8px;
            overflow-x: auto;
            padding-bottom: 10px;
            margin-bottom: 10px;
            scrollbar-width: none;
        }
        .tabs::-webkit-scrollbar { display: none; }
        .tab {
            background: var(--card);
            color: var(--hint);
            border: 1px solid var(--border);
            padding: 8px 14px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            white-space: nowrap;
            cursor: pointer;
        }
        .tab.active {
            background: var(--accent);
            color: #fff;
            border-color: transparent;
        }
        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 11px; }
        .card {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 12px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 6px 16px rgba(0,0,0,0.25);
        }
        .badge {
            font-size: 10px;
            padding: 2px 7px;
            border-radius: 6px;
            background: rgba(251, 191, 36, 0.15);
            color: #fbbf24;
            align-self: flex-start;
            margin-bottom: 6px;
            font-weight: 600;
        }
        .badge.auto { background: rgba(52, 211, 153, 0.15); color: #34d399; }
        .card img { width: 48px; height: 48px; object-fit: contain; margin: 4px auto 8px; display: block; }
        .title { font-size: 13px; font-weight: 700; line-height: 1.3; margin-bottom: 5px; color: #fff; }
        .desc { font-size: 11px; color: var(--hint); margin-bottom: 10px; line-height: 1.3; }
        .btn-group { display: flex; flex-direction: column; gap: 6px; }
        .buy-stars {
            background: var(--accent);
            color: #fff;
            border: none;
            border-radius: 10px;
            padding: 8px;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            width: 100%;
        }
        .buy-card {
            background: rgba(255, 255, 255, 0.06);
            color: #cbd5e1;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 10px;
            padding: 6px;
            font-size: 11px;
            font-weight: 600;
            cursor: pointer;
            width: 100%;
        }
        button:active { transform: scale(0.96); }
        button:disabled { opacity: 0.5; }
    </style>
</head>
<body>
    <div class="header">
        <h1>NEXASTORE</h1>

