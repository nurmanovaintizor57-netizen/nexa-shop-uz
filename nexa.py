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
    s1 = chr(60) + "script"
    s2 = chr(60) + "/script" + chr(62)
    parts = [
        "<!DOCTYPE html><html lang='uz'><head><meta charset='UTF-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1.0,user-scalable=no'>",
        "<title>NexaStore</title>",
        s1 + " src='https://telegram.org'>" + s2,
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
        s1 + ">",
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
        s2 + "</body></html>",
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
    kb.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="home")])
    await cb.message.edit_text("📦 <b>Mahsulotlar:</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")


@dp.callback_query(F.data.startswith("vp_"))
async def view_prod(cb: types.CallbackQuery):
    pid = int(cb.data.split("_")[1])
    p = get_product(pid)
    if not p:
        return
    uzs = p["price_stars"] * STAR_RATE_UZS
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⭐ Stars ({p['price_stars']} ⭐)", callback_data=f"ps_{p['id']}")],
        [InlineKeyboardButton(text=f"💳 Karta ({uzs:,} so'm)", callback_data=f"pc_{p['id']}")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="cat_all")],
    ])
    await cb.message.edit_text(f"📦 <b>{p['name']}</b>\n\n{p['desc']}\n💰 Narxi: {p['price_stars']} ⭐ / {uzs:,} so'm", reply_markup=kb, parse_mode="HTML")


@dp.callback_query(F.data == "home")
async def go_home(cb: types.CallbackQuery):
    await cb.message.edit_text("🏠 <b>Asosiy menyu:</b>", reply_markup=menu_kb(cb.from_user.id), parse_mode="HTML")


@dp.callback_query(F.data.startswith("ps_"))
async def pay_stars(cb: types.CallbackQuery):
    pid = int(cb.data.split("_")[1])
    p = get_product(pid)
    if not p:
        return
    await bot.send_invoice(
        chat_id=cb.from_user.id,
        title=p["name"],
        description=p["desc"],
        payload=str(p["id"]),
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=p["name"], amount=p["price_stars"])],
    )
    await cb.answer()


@dp.pre_checkout_query()
async def pre_chk(q: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(q.id, ok=True)


@dp.message(F.successful_payment)
async def paid_stars(msg: types.Message, state: FSMContext):
    pay = msg.successful_payment
    pid = int(pay.invoice_payload)
    p = get_product(pid)
    if not p:
        return
    if p["delivery_type"] == "auto":
        await msg.answer(f"✅ <b>To'lov qabul qilindi!</b>\n📦 {p['name']}\n🔑 <code>{p['secret_data']}</code>", parse_mode="HTML")
    else:
        await state.set_state(DonateInput.target)
        await state.update_data(pid=pid, method=f"⭐ {pay.total_amount} Stars")
        await msg.answer(f"✅ <b>To'lov qabul qilindi!</b>\n📦 {p['name']}\n✍️ <b>{p['secret_data']}</b>", parse_mode="HTML")


@dp.message(DonateInput.target)
async def got_target(msg: types.Message, state: FSMContext):
    d = await state.get_data()
    pid = d.get("pid")
    p = get_product(pid)
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Bajarildi", callback_data=f"okd_{msg.from_user.id}_{pid}")]])
    await bot.send_message(ADMIN_ID, f"🔥 <b>Yangi buyurtma!</b>\n👤 {msg.from_user.full_name} ({msg.from_user.id})\n📦 {p['name']}\n🎯 Manzil: <code>{msg.text}</code>\n💳 {d.get('method')}", reply_markup=kb, parse_mode="HTML")
    await msg.answer("🚀 <b>Buyurtmangiz qabul qilindi!</b> 5-15 daqiqada tushiriladi.", reply_markup=menu_kb(msg.from_user.id), parse_mode="HTML")


@dp.callback_query(F.data.startswith("okd_"))
async def done_don(cb: types.CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    parts = cb.data.split("_")
    uid = int(parts[1])
    await bot.send_message(uid, "🎉 <b>Buyurtmangiz bajarildi!</b> Tekshirib ko'rishingiz mumkin.", parse_mode="HTML")
    await cb.message.edit_text(cb.message.text + "\n\n✅ BAJARILDI", parse_mode="HTML")


@dp.message(F.web_app_data)
async def webapp_msg(msg: types.Message, state: FSMContext):
    data = json.loads(msg.web_app_data.data)
    if data.get("action") == "card_pay":
        await start_card(msg, state, int(data["product_id"]))


@dp.callback_query(F.data.startswith("pc_"))
async def cb_card(cb: types.CallbackQuery, state: FSMContext):
    pid = int(cb.data.split("_")[1])
    await cb.message.delete()
    await start_card(cb.message, state, pid)


async def start_card(msg: types.Message, state: FSMContext, pid: int):
    p = get_product(pid)
    if not p:
        return
    uzs = p["price_stars"] * STAR_RATE_UZS
    await state.set_state(CardPay.receipt)
    await state.update_data(pid=pid)
    await msg.answer(f"💳 <b>Karta orqali to'lov</b>\n📦 {p['name']}\n💵 Summa: {uzs:,} so'm\n🏦 Karta: <code>{CARD_NUMBER}</code> ({CARD_HOLDER})\n\n📸 Chek rasmini yuboring:", parse_mode="HTML")


@dp.message(CardPay.receipt, F.photo)
async def got_receipt(msg: types.Message, state: FSMContext):
    d = await state.get_data()
    pid = d.get("pid")
    p = get_product(pid)
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"app_{msg.from_user.id}_{pid}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"rej_{msg.from_user.id}"),
    ]])
    await bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=f"💳 Chek: {p['name']}\n👤 {msg.from_user.full_name} ({msg.from_user.id})", reply_markup=kb, parse_mode="HTML")
    await msg.answer("⏳ Chek adminga yuborildi, kuting...")


@dp.callback_query(F.data.startswith("app_"))
async def app_pay(cb: types.CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    parts = cb.data.split("_")
    uid, pid = int(parts[1]), int(parts[2])
    p = get_product(pid)
    if p["delivery_type"] == "auto":
        await bot.send_message(uid, f"✅ <b>Tasdiqlandi!</b>\n🔑 <code>{p['secret_data']}</code>", parse_mode="HTML")
    else:
        st = dp.fsm.get_context(bot=bot, chat_id=uid, user_id=uid)
        await st.set_state(DonateInput.target)
        await st.update_data(pid=pid, method="💳 Karta orqali")
        await bot.send_message(uid, f"✅ <b>To'lov tasdiqlandi!</b>\n✍️ <b>{p['secret_data']}</b>", parse_mode="HTML")
    await cb.message.edit_caption(caption=cb.message.caption + "\n✅ TASDIQLANDI")


@dp.callback_query(F.data.startswith("rej_"))
async def rej_pay(cb: types.CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    uid = int(cb.data.split("_")[1])
    await bot.send_message(uid, "❌ To'lov rad etildi.")
    await cb.message.edit_caption(caption=cb.message.caption + "\n❌ RAD ETILDI")


@dp.callback_query(F.data == "adm")
async def adm_panel(cb: types.CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Tovar qo'shish", callback_data="addp")],
        [InlineKeyboardButton(text="🗑 Tovar o'chirish", callback_data="delp")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="home")],
    ])
    await cb.message.edit_text(f"⚙️ <b>Admin Panel</b>\n👥 Userlar: {get_users_count()}", reply_markup=kb, parse_mode="HTML")


@dp.callback_query(F.data == "addp")
async def addp_1(cb: types.CallbackQuery, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="PUBG UC", callback_data="c_pubg"), InlineKeyboardButton(text="TG Premium", callback_data="c_premium")],
        [InlineKeyboardButton(text="Free Fire", callback_data="c_games"), InlineKeyboardButton(text="Akkaunt", callback_data="c_other")],
    ])
    await state.set_state(AddProd.cat)
    await cb.message.edit_text("Kategoriyani tanlang:", reply_markup=kb)


@dp.callback_query(AddProd.cat, F.data.startswith("c_"))
async def addp_2(cb: types.CallbackQuery, state: FSMContext):
    await state.update_data(cat=cb.data.split("_")[1])
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Donat (ID so'raydi)", callback_data="t_donate")],
        [InlineKeyboardButton(text="Avto (Kod beradi)", callback_data="t_auto")],
    ])
    await state.set_state(AddProd.dtype)
    await cb.message.edit_text("Turini tanlang:", reply_markup=kb)


@dp.callback_query(AddProd.dtype, F.data.startswith("t_"))
async def addp_3(cb: types.CallbackQuery, state: FSMContext):
    await state.update_data(dtype=cb.data.split("_")[1])
    await state.set_state(AddProd.name)
    await cb.message.edit_text("Tovar nomini yozing:")


@dp.message(AddProd.name)
async def addp_4(msg: types.Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(AddProd.desc)
    await msg.answer("Tavsif yozing:")


@dp.message(AddProd.desc)
async def addp_5(msg: types.Message, state: FSMContext):
@dp.message(AddProd.desc)
async def addp_5(msg: types.Message, state: FSMContext):
    await state.update_data(desc=msg.text)
    await state.set_state(AddProd.price)
    await msg.answer("Narxini Stars da yozing (raqam):")


@dp.message(AddProd.price)
async def addp_6(msg: types.Message, state: FSMContext):
    await state.update_data(price=int(msg.text))
    await state.set_state(AddProd.img)
    await msg.answer("Rasm URL yuboring (yoki - yozing):")


@dp.message(AddProd.img)
async def addp_7(msg: types.Message, state: FSMContext):
    img = "https://flaticon.com" if msg.text == "-" else msg.text
    await state.update_data(img=img)
    await state.set_state(AddProd.secret)
    await msg.answer("Maxfiy kod yoki mijozga beriladigan savolni yozing:")


@dp.message(AddProd.secret)
async def addp_8(msg: types.Message, state: FSMContext):
    d = await state.get_data()
    add_product_db(d["cat"], d["name"], d["desc"], d["price"], d["img"], d["dtype"], msg.text)
    await state.clear()
    await msg.answer("✅ Qo'shildi!", reply_markup=menu_kb(msg.from_user.id))


@dp.callback_query(F.data == "delp")
async def delp_list(cb: types.CallbackQuery):
    prods = get_all_products()
    kb = [[InlineKeyboardButton(text=f"❌ {p['name']}", callback_data=f"rm_{p['id']}")] for p in prods]
    kb.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="adm")])
    await cb.message.edit_text("O'chirish uchun tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@dp.callback_query(F.data.startswith("rm_"))
async def delp_ok(cb: types.CallbackQuery):
    parts = cb.data.split("_")
    delete_product_db(int(parts[1]))
    await cb.answer("O'chirildi!")
    await delp_list(cb)


async def idx_page(req):
    prods = get_all_products()
    return web.Response(text=get_html(json.dumps(prods), STAR_RATE_UZS), content_type="text/html")


async def inv_api(req):
    data = await req.json()
    p = get_product(int(data["product_id"]))
    link = await bot.create_invoice_link(
        title=p["name"],
        description=p["desc"],
        payload=str(p["id"]),
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=p["name"], amount=p["price_stars"])],
    )
    return web.json_response({"invoice_link": link})


async def main():
    init_db()
    app = web.Application()
    app.router.add_get("/", idx_page)
    app.router.add_post("/create-invoice", inv_api)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    logging.info("NexaStore ishga tushdi!")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

