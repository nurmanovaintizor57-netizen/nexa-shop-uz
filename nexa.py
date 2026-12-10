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
WEBAPP_URL = "https://" + "nexa-shop-uz" + ".onrender.com"
PORT = int(os.getenv("PORT", 8080))
CARD_NUMBER = os.getenv("CARD_NUMBER", "8600 0000 0000 0000")
CARD_HOLDER = os.getenv("CARD_HOLDER", "NEXASTORE ADMIN")
STAR_RATE_UZS = int(os.getenv("STAR_RATE_UZS", "300"))
DB_PATH = "nexastore_v3.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, name TEXT, desc TEXT, price_stars INTEGER, image TEXT, delivery_type TEXT, secret_data TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, full_name TEXT, username TEXT, balance_uzs INTEGER DEFAULT 0, purchases_count INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, product_name TEXT, price_uzs INTEGER, status TEXT, target TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS promos (code TEXT PRIMARY KEY, bonus_uzs INTEGER)")
    c.execute("INSERT OR IGNORE INTO promos (code, bonus_uzs) VALUES ('NEXA2026', 5000)")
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
        c.executemany("INSERT INTO products (category, name, desc, price_stars, image, delivery_type, secret_data) VALUES (?, ?, ?, ?, ?, ?, ?)", items)
    conn.commit()
    conn.close()

def get_user_data(uid: int, name: str = "Foydalanuvchi", uname: str = ""):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, full_name, username) VALUES (?, ?, ?)", (uid, name, uname))
    conn.commit()
    c.execute("SELECT * FROM users WHERE user_id = ?", (uid,))
    u = dict(c.fetchone())
    c.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 20", (uid,))
    ords = [dict(r) for r in c.fetchall()]
    c.execute("SELECT full_name, purchases_count FROM users ORDER BY purchases_count DESC LIMIT 10")
    top = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"user": u, "orders": ords, "top": top}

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
    c.execute("INSERT INTO products (category, name, desc, price_stars, image, delivery_type, secret_data) VALUES (?, ?, ?, ?, ?, ?, ?)", (cat, name, desc, price, img, dtype, secret))
    conn.commit()
    conn.close()

def delete_product_db(pid: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE id = ?", (pid,))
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
    s1 = chr(60) + "script"
    s2 = chr(60) + "/script" + chr(62)
    lines = [
        "<!DOCTYPE html><html lang='uz'><head><meta charset='UTF-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1.0,user-scalable=no'>",
        "<title>NexaStore</title>",
        s1 + " src='https://telegram.org'>" + s2,
        "<style>",
        "*{box-sizing:border-box;margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,sans-serif;}",
        "body{background:#090b10;color:#fff;padding:14px;padding-bottom:85px;}",
        ".top-bar{display:flex;justify-content:space-between;align-items:center;background:#131722;padding:10px 14px;border-radius:16px;margin-bottom:14px;border:1px solid #1f2636;}",
        ".top-title{font-weight:700;font-size:16px;}",
        ".bal-pill{display:flex;align-items:center;gap:6px;background:#1c2232;padding:5px 10px;border-radius:20px;font-size:13px;font-weight:700;}",
        ".plus-btn{background:#3b82f6;color:#fff;border:none;width:22px;height:22px;border-radius:50%;font-weight:700;cursor:pointer;}",
        ".bal-card{background:linear-gradient(135deg,#1e2538,#2a1f45);border:1px solid rgba(139,92,246,0.3);border-radius:20px;padding:18px;margin-bottom:14px;}",
        ".bal-lbl{font-size:12px;color:#94a3b8;margin-bottom:4px;}",
        ".bal-val{font-size:28px;font-weight:800;margin-bottom:14px;}",
        ".bal-btns{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;}",
        ".b-act{background:rgba(255,255,255,0.08);border:none;color:#fff;padding:10px 6px;border-radius:12px;font-size:12px;font-weight:600;cursor:pointer;}",
        ".b-act.pri{background:#3b82f6;}",
        ".stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-bottom:16px;}",
        ".st-box{background:#131722;border:1px solid #1f2636;border-radius:14px;padding:12px;text-align:center;}",
        ".st-num{font-size:16px;font-weight:700;}.st-txt{font-size:11px;color:#94a3b8;margin-top:2px;}",
        ".sec-lbl{font-size:11px;color:#64748b;font-weight:700;margin:14px 0 8px 4px;text-transform:uppercase;}",
        ".menu-list{background:#131722;border:1px solid #1f2636;border-radius:18px;overflow:hidden;margin-bottom:14px;}",
        ".m-item{display:flex;align-items:center;justify-content:space-between;padding:14px;border-bottom:1px solid #1f2636;cursor:pointer;}",
        ".m-left{display:flex;align-items:center;gap:12px;}",
        ".m-ico{width:36px;height:36px;border-radius:10px;background:#1c2232;display:flex;align-items:center;justify-content:center;font-size:18px;}",
        ".m-t{font-size:14px;font-weight:600;}.m-s{font-size:11px;color:#94a3b8;margin-top:2px;}",
        ".tabs{display:flex;gap:8px;overflow-x:auto;padding-bottom:10px;margin-bottom:10px;}",
        ".tab{background:#131722;color:#94a3b8;border:1px solid #1f2636;padding:8px 14px;border-radius:12px;font-size:12px;white-space:nowrap;cursor:pointer;}",
        ".tab.active{background:#3b82f6;color:#fff;}",
        ".grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;}",
        ".card{background:#131722;border:1px solid #1f2636;border-radius:16px;padding:12px;display:flex;flex-direction:column;justify-content:space-between;}",
        ".card img{width:46px;height:46px;object-fit:contain;margin:4px auto 8px;display:block;}",
        ".title{font-size:13px;font-weight:700;margin-bottom:4px;}.desc{font-size:11px;color:#94a3b8;margin-bottom:10px;}",
        ".btn1{background:#3b82f6;color:#fff;border:none;border-radius:10px;padding:8px;font-size:12px;font-weight:700;width:100%;margin-bottom:5px;cursor:pointer;}",
        ".btn2{background:#1c2232;color:#cbd5e1;border:1px solid #2d3748;border-radius:10px;padding:6px;font-size:11px;width:100%;cursor:pointer;}",
        ".nav{position:fixed;bottom:0;left:0;right:0;background:#111520;border-top:1px solid #1f2636;display:grid;grid-template-columns:repeat(5,1fr);padding:8px 4px 12px;z-index:99;}",
        ".n-btn{display:flex;flex-direction:column;align-items:center;gap:3px;color:#64748b;font-size:10px;font-weight:600;cursor:pointer;border:none;background:none;}",
        ".n-btn.active{color:#3b82f6;}.n-ico{font-size:18px;}.page{display:none;}.page.active{display:block;}",
        "</style></head><body>",
        "<div class='top-bar'><span class='top-title' id='p-title'>Dokon</span><div class='bal-pill'><span style='color:#22c55e'>●</span><span id='top-bal'>0</span><button class='plus-btn' onclick=\"openTab('balans')\">+</button></div></div>",
        "<div id='pg-shop' class='page active'><div class='tabs'><div class='tab active' onclick=\"fCat('all',this)\">🔥 Barchasi</div><div class='tab' onclick=\"fCat('pubg',this)\">🔫 PUBG UC</div><div class='tab' onclick=\"fCat('premium',this)\">⭐️ Premium</div><div class='tab' onclick=\"fCat('games',this)\">💎 Free Fire</div><div class='tab' onclick=\"fCat('other',this)\">🤖 Akkaunt</div></div><div class='grid' id='list'></div></div>",
        "<div id='pg-orders' class='page'><div class='sec-lbl'>Mening buyurtmalarim</div><div id='ord-list' class='menu-list'></div></div>",
        "<div id='pg-cart' class='page'><div class='sec-lbl'>Savatdagi mahsulotlar</div><div id='cart-list' class='menu-list'></div></div>",
        "<div id='pg-top' class='page'><div class='sec-lbl'>Top xaridorlar reytingi</div><div id='top-list' class='menu-list'></div></div>",
        "<div id='pg-balans' class='page'>",
        "<div style='display:flex;align-items:center;gap:12px;margin-bottom:14px;'><div style='width:48px;height:48px;border-radius:50%;background:#1e293b;display:flex;align-items:center;justify-content:center;font-size:20px;'>👤</div><div><div id='u-name' style='font-weight:700;font-size:16px;'>Foydalanuvchi</div><div style='font-size:12px;color:#94a3b8;'>🌱 Boshlangich</div></div></div>",
        "<div class='bal-card'><div class='bal-lbl'>Joriy balans</div><div class='bal-val'><span id='main-bal'>0</span> som</div>",
        "<div class='bal-btns'><button class='b-act pri' onclick='topUp()'>+ Toldirish</button><button class='b-act' onclick='promoCode()'>🎟 Promokod</button><button class='b-act' onclick='tg.close()'>💬 Botga</button></div></div>",
        "<div class='stats'><div class='st-box'><div class='st-num' id='st-buy'>0</div><div class='st-txt'>xarid</div></div><div class='st-box'><div class='st-num' id='st-ok'>0</div><div class='st-txt'>toldirilgan</div></div><div class='st-box'><div class='st-num'>0</div><div class='st-txt'>navbatda</div></div></div>",
        "<div class='sec-lbl'>HISOB VA QULAYLIKLAR</div><div class='menu-list'>",
        "<div class='m-item' onclick='promoCode()'><div class='m-left'><div class='m-ico'>🎟</div><div><div class='m-t'>Promokod</div><div class='m-s'>Bonus kod (NEXA2026)</div></div></div><span>›</span></div>",
        "<div class='m-item' onclick=\"openTab('orders')\"><div class='m-left'><div class='m-ico'>📦</div><div><div class='m-t'>Buyurtmalarim</div><div class='m-s'>Xaridlar tarixi</div></div></div><span>›</span></div>",
        "<div class='m-item' onclick=\"openTab('top')\"><div class='m-left'><div class='m-ico'>🏆</div><div><div class='m-t'>Top reyting</div><div class='m-s'>Eng faol xaridorlar</div></div></div><span>›</span></div>",
        "<div class='m-item' onclick='tg.close()'><div class='m-left'><div class='m-ico'>🆘</div><div><div class='m-t'>Support</div><div class='m-s'>Adminga murojaat</div></div></div><span>›</span></div>",
        "</div></div>",
        "<div class='nav'>",
        "<button class='n-btn active' id='nb-shop' onclick=\"openTab('shop')\"><span class='n-ico'>🏠</span>Dokon</button>",
        "<button class='n-btn' id='nb-top' onclick=\"openTab('top')\"><span class='n-ico'>🏆</span>Reyting</button>",
        "<button class='n-btn' id='nb-cart' onclick=\"openTab('cart')\"><span class='n-ico'>🛒</span>Savat</button>",
        "<button class='n-btn' id='nb-orders' onclick=\"openTab('orders')\"><span class='n-ico'>🛍</span>Buyurtma</button>",
        "<button class='n-btn' id='nb-balans' onclick=\"openTab('balans')\"><span class='n-ico'>💳</span>Balans</button>",
        "</div>",
        s1 + ">",
        "const tg=window.Telegram.WebApp;tg.expand();tg.ready();",
        "const prods=" + products_json + ";const rate=" + str(rate) + ";let cart=[];",
        "const u=tg.initDataUnsafe.user||{id:0,first_name:'Mijoz',username:''};",
        "document.getElementById('u-name').innerText=u.first_name+(u.username?' (@'+u.username+')':'');",
        "function openTab(t){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));document.querySelectorAll('.n-btn').forEach(b=>b.classList.remove('active'));document.getElementById('pg-'+t).classList.add('active');document.getElementById('nb-'+t).classList.add('active');const names={shop:'Dokon',top:'Top reyting',cart:'Savat',orders:'Buyurtmalarim',balans:'Balansim'};document.getElementById('p-title').innerText=names[t];if(t==='cart')renderCart();}",
        "function show(cat){const box=document.getElementById('list');box.innerHTML='';const arr=cat==='all'?prods:prods.filter(x=>x.category===cat);",
        "arr.forEach(i=>{const uzs=(i.price_stars*rate).toLocaleString('uz-UZ');const d=document.createElement('div');d.className='card';",
        "d.innerHTML='<div><img src=\"'+i.image+'\"><div class=\"title\">'+i.name+'</div><div class=\"desc\">'+i.desc+'</div></div><div><button class=\"btn1\" onclick=\"stars('+i.id+',this)\">⭐ '+i.price_stars+' Stars</button><button class=\"btn2\" onclick=\"card('+i.id+')\">💳 '+uzs+' som</button><button class=\"btn2\" style=\"margin-top:4px\" onclick=\"addCart('+i.id+')\">🛒 Savatga</button></div>';",
        "box.appendChild(d);});}",
        "function fCat(c,el){document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));el.classList.add('active');show(c);}",

