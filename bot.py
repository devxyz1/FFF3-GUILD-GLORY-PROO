# -*- coding: utf-8 -*-
# ==============================================================================
#  SABBIR XYZ GLORY — Premium Telegram Bot (Button UI + Generator + Glory)
# ==============================================================================

import asyncio
import json
import os
import sys
import time
import random
import threading
import uuid
import warnings
import hashlib
import hmac
from datetime import datetime

import requests
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.client.default import DefaultBotProperties
from aiohttp import web

# Import main app (for Glory Engine)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app as sami

warnings.filterwarnings("ignore")
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==================== CONFIGURATION ====================
TG_TOKEN = "9157705448:AAHMntbJMuFwII2tv4nYjz5owvmUeAhJ64U"
ADMIN_IDS = {8752830051}

FORCE_CHANNELS = ["@sell_root", "@dev_xyz1", "@sabbirxyz20"]
FORCE_CHANNEL_NAMES = ["Sell Root", "Dev XYZ", "Sabbir XYZ"]
FORCE_CHANNEL_LINKS = ["https://t.me/sell_root", "https://t.me/dev_xyz1", "https://t.me/sabbirxyz20"]

LAUNCH_COST = 5
REFER_BONUS = 1
STARTING_CREDITS = 0 
BOTS_PER_LAUNCH = 4

DB_FILE = os.path.join(sami.CURRENT_DIR, "telegram_users.json")
_user_states = {}

# ==================== FAST GENERATOR ====================
OAUTH_HOST = "100067.connect.garena.com"
LOGIN_HOST = "loginbp.ppmainecoonghj.com"
VER_HOST   = "version.ggwhitehawk.com"
RELEASE_VERSION = "OB55"
APP_VERSION     = "1.134.14"
HKEY    = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
API_KEY = HKEY.encode()
AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
_TLS = threading.local()
_COOKIE_STR = "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7JixXpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv"

def _get_session():
    s = getattr(_TLS, "session", None)
    if s is None:
        s = requests.Session(); s.verify = False
        r = Retry(total=0, connect=0, read=0, redirect=0, status=0, backoff_factor=0.0)
        ad = HTTPAdapter(max_retries=r, pool_connections=120, pool_maxsize=200)
        s.mount("https://", ad); s.mount("http://", ad)
        _TLS.session = s
    return s

def _encode_varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: out.append(b | 0x80)
        else: out.append(b); break
    return bytes(out)

def _build_proto(d):
    out = bytearray()
    for fn, v in d.items():
        k = int(fn)
        if isinstance(v, dict):
            sub = _build_proto(v)
            out.extend(_encode_varint((k << 3) | 2) + _encode_varint(len(sub)) + sub)
        elif isinstance(v, int):
            if v >= 0: out.extend(_encode_varint((k << 3) | 0) + _encode_varint(v))
        elif isinstance(v, (str, bytes)):
            ev = v.encode("utf-8") if isinstance(v, str) else v
            out.extend(_encode_varint((k << 3) | 2) + _encode_varint(len(ev)) + ev)
    return bytes(out)

def _decode_varint(data, offset):
    result = 0; shift = 0
    while offset < len(data):
        b = data[offset]; offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80): return result, offset
        shift += 7
    return None, offset

def _extract_raw_fields(data):
    result = {}; offset = 0
    while offset < len(data):
        header, offset = _decode_varint(data, offset)
        if header is None: break
        fn, wt = header >> 3, header & 0x7
        if wt == 0:
            v, offset = _decode_varint(data, offset)
            if v is not None: result[fn] = v
        elif wt == 2:
            length, offset = _decode_varint(data, offset)
            if length is None or offset + length > len(data): break
            result[fn] = bytes(data[offset:offset + length]); offset += length
        elif wt == 1: offset += 8
        elif wt == 5: offset += 4
        else: break
    return result

def _encrypt_aes(raw_bytes):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw_bytes, AES.block_size))

def _sign(payload_str):
    return hmac.new(API_KEY, payload_str.encode(), hashlib.sha256).hexdigest()

def _check_version(region="BD"):
    try:
        url = f"https://{VER_HOST}/live/ver.php?version={APP_VERSION}&lang=bn&device=android&channel=android&appstore=googleplay&region={region}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
        r = _get_session().get(url, timeout=3.5, verify=False)
        if r.status_code == 200:
            j = r.json()
            return (j.get("latest_release_version", RELEASE_VERSION), j.get("remote_version", APP_VERSION), j.get("server_url", f"https://{LOGIN_HOST}"), f"https://{OAUTH_HOST}", APP_VERSION)
    except: pass
    return (RELEASE_VERSION, APP_VERSION, f"https://{LOGIN_HOST}", f"https://{OAUTH_HOST}", APP_VERSION)

def _build_major_login(open_id, access_token, region="BD", client_ver=None):
    rand_ip = f"{random.randint(10,220)}.{random.randint(1,254)}.{random.randint(1,254)}.{random.randint(1,254)}"
    ZX = {3: datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 4: "free fire", 5: 1, 7: client_ver or APP_VERSION, 8: "Android OS 14", 9: "Handheld", 10: "airtel", 11: "CarrierDataNetwork", 12: 2340, 13: 1080, 15: "ARM64", 16: 5586, 17: "Mali-G57", 19: f"Google|{uuid.uuid4()}", 20: rand_ip, 21: "en", 22: str(open_id), 29: str(access_token), 30: 1, 57: "7428b253defc164018c604a1ebbfebdf"}
    return _encrypt_aes(_build_proto(ZX))

def _extract_major_login(ml_resp):
    if not ml_resp or len(ml_resp) <= 32: return None
    for cand in [ml_resp[64:], ml_resp]:
        rf = _extract_raw_fields(cand)
        if isinstance(rf.get(8), bytes) and len(rf[8]) > 50:
            return {"account_id": rf.get(1), "jwt": rf[8].decode("utf-8", "ignore"), "url": rf.get(10, b"").decode("utf-8", "ignore")}
    return None

def create_one_fast(region="BD", prefix="SABBIR"):
    try:
        rel_ver, remote_v, major_base, api_base, appv = _check_version(region)
        sess = _get_session()
        password = f"SABBIR_{random.randint(1000, 9999)}"
        dev_id = f"02-{uuid.uuid4()}"
        
        reg_payload = '{"app_id":100067,"client_type":2,"password":"%s","source":2}' % password
        rh = {"Content-Type": "application/json; charset=utf-8", "Authorization": f"Signature {_sign(reg_payload)}", "Cookie": _COOKIE_STR}
        
        r = sess.post(f"{api_base}/api/v2/oauth/guest:register", headers=rh, data=reg_payload, timeout=5, verify=False)
        if r.status_code != 200 or r.json().get("code") != 0: return None
        uid = r.json()["data"]["uid"]

        tok_payload = '{"client_id":100067,"client_secret":"%s","client_type":2,"device_id":"%s","password":"%s","response_type":"token","uid":%s}' % (HKEY, dev_id, password, uid)
        th = dict(rh); th["Authorization"] = f"Signature {_sign(tok_payload)}"
        r2 = sess.post(f"{api_base}/api/v2/oauth/guest/token:grant", headers=th, data=tok_payload, timeout=5, verify=False)
        if r2.status_code != 200 or r2.json().get("code") != 0: return None
        
        access_token = r2.json()["data"]["access_token"]
        open_id = r2.json()["data"]["open_id"]
        
        name = f"{prefix}{random.randint(100,999)}"
        proto = _build_proto({1: name, 2: access_token, 3: open_id, 5: 102000007, 6: 4, 7: 1, 13: 1, 15: "bn", 16: 1})
        mh = {"X-GA-SV": str(int(time.time())), "Authorization": f"Bearer {access_token}", "X-GA": "v1 1", "ReleaseVersion": rel_ver, "Content-Type": "application/octet-stream"}
        sess.post(f"{major_base}/MajorRegister", headers=mh, data=_encrypt_aes(proto), timeout=5, verify=False)
        
        enc_login = _build_major_login(open_id, access_token, region=region, client_ver=remote_v)
        r = sess.post(f"{major_base}/MajorLogin", headers=mh, data=enc_login, timeout=5, verify=False)
        parsed = _extract_major_login(r.content)
        
        if parsed and parsed.get("jwt"):
            return {"login_uid": str(uid), "game_uid": str(parsed.get("account_id") or uid), "password": password, "nickname": name, "jwt_token": parsed["jwt"], "region": region}
    except Exception:
        pass
    return None

# ==================== DATABASE ====================
def load_db():
    if not os.path.exists(DB_FILE): return {"users": {}}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except: return {"users": {}}

def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f: json.dump(db, f, indent=2)

def get_user(db, user_id):
    uid = str(user_id)
    if uid not in db["users"]:
        db["users"][uid] = {"id": user_id, "credits": STARTING_CREDITS, "referrals": [], "banned": False, "bots": [], "joined_at": time.time(), "first_name": "Unknown"}
        save_db(db)
    return db["users"][uid]

def is_admin(user_id): return user_id in ADMIN_IDS

# ==================== KEYBOARDS ====================
def kb_main(user_id):
    rows = [
        [InlineKeyboardButton(text="🚀 Launch Bot", callback_data="launch")],
        [InlineKeyboardButton(text="👥 Refer & Earn", callback_data="refer"), 
         InlineKeyboardButton(text="👤 Profile", callback_data="profile")],
        [InlineKeyboardButton(text="🤖 My Bot Status", callback_data="mybot")],
    ]
    if is_admin(user_id): rows.append([InlineKeyboardButton(text="⚙️ Admin Panel", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_join(missing):
    rows = [[InlineKeyboardButton(text=f"📢 {FORCE_CHANNEL_NAMES[i]}", url=FORCE_CHANNEL_LINKS[i])] for i in missing]
    rows.append([InlineKeyboardButton(text="✅ Verify Join", callback_data="verify")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_regions():
    regions = ["BD", "IND", "ID", "VN", "TH", "PK", "TW", "RU", "SAC", "BR", "NA", "SG", "US"]
    rows, row = [], []
    for r in regions:
        row.append(InlineKeyboardButton(text=r, callback_data=f"region_{r}"))
        if len(row) == 4: rows.append(row); row = []
    if row: rows.append(row)
    rows.append([InlineKeyboardButton(text="❌ Cancel", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def kb_back(): return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Main Menu", callback_data="back_main")]])
def kb_cancel(): return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Cancel", callback_data="cancel")]])

# ==================== LAUNCH LOGIC ====================
async def _launch_worker(bot, user_id, guild_id, region):
    try:
        await bot.send_message(user_id, "⏳ <b>Generating Accounts...</b>\n<i>Please wait, this might take a few seconds...</i>", parse_mode="HTML")
        accounts_data = []
        for i in range(BOTS_PER_LAUNCH):
            acc = await asyncio.to_thread(create_one_fast, region=region, prefix="SABBIR")
            if acc: accounts_data.append(acc)
        
        if not accounts_data:
            db = load_db(); get_user(db, user_id)["credits"] += LAUNCH_COST; save_db(db)
            await bot.send_message(user_id, "❌ <b>Generation Failed!</b>\nServer blocked. Credits refunded. Please try again later.", reply_markup=kb_back(), parse_mode="HTML")
            return

        team_accounts = []
        for acc in accounts_data:
            team_accounts.append({
                "uid": acc["login_uid"], "password": acc["password"], "account_id": acc["game_uid"],
                "nickname": acc["nickname"], "jwt_token": acc["jwt_token"], "server_url": "https://loginbp.ppmainecoonghj.com",
                "functional_addrs": "202.81.106.94:39699", "server_time": int(time.time()), "aes_ak": "", "iv_i": ""
            })

        gid = sami.save_team_file(guild_id, region, team_accounts)

        for a in team_accounts:
            task = asyncio.create_task(sami.account_loop_guest(
                a["uid"], a["password"], region_override=region, clan_override=guild_id, group_id=gid
            ))
            sami.bot_state.account_workers[a["uid"]] = task

        db = load_db(); user = get_user(db, user_id)
        user["bots"].append({"guild_id": guild_id, "region": region, "group_id": gid, "launched_at": time.time(), "uids": [a["uid"] for a in team_accounts]})
        save_db(db)

        text = f"✅ <b>Launch Successful!</b>\n\n🏰 <b>Guild:</b> <code>{guild_id}</code>\n🌍 <b>Region:</b> {region}\n🤖 <b>Bots Sent:</b> {len(team_accounts)}\n\n🚀 Bots are now playing matches!"
        await bot.send_message(user_id, text, parse_mode="HTML", reply_markup=kb_back())
    except Exception as e:
        db = load_db(); get_user(db, user_id)["credits"] += LAUNCH_COST; save_db(db)
        await bot.send_message(user_id, f"❌ <b>Error:</b> {str(e)[:100]}\nCredits refunded.", reply_markup=kb_back(), parse_mode="HTML")

# ==================== HANDLERS ====================
dp = Dispatcher()

@dp.message(CommandStart(deep_link=True))
async def start_ref(message: Message, command: CommandObject):
    await _handle_start(message, command.args or "")

@dp.message(CommandStart())
async def start_plain(message: Message):
    await _handle_start(message, "")

async def _handle_start(message: Message, payload: str):
    bot = message.bot; user = message.from_user
    db = load_db(); u = get_user(db, user.id)
    u["first_name"] = user.first_name or "Unknown"
    
    if payload.startswith("ref_") and not u.get("referred_by"):
        try:
            rid = int(payload[4:])
            if rid != user.id and str(rid) in db["users"]:
                u["referred_by"] = rid; db["users"][str(rid)]["credits"] += REFER_BONUS; db["users"][str(rid)].setdefault("referrals", []).append(user.id); save_db(db)
        except: pass

    if u.get("banned"): return await message.answer("🚫 <b>You are banned from using this bot.</b>", parse_mode="HTML")

    missing = []
    for i, ch in enumerate(FORCE_CHANNELS):
        try:
            m = await bot.get_chat_member(chat_id=ch, user_id=user.id)
            if m.status in ("left", "kicked"): missing.append(i)
        except: missing.append(i)
        
    if missing:
        return await message.answer("🔐 <b>You must join our channels to use this bot!</b>\n\n👇 Join the channels below and click Verify.", reply_markup=kb_join(missing), parse_mode="HTML")

    # Premium Welcome Message
    welcome_text = (
        f"✨ <b>WELCOME TO SABBIR XYZ GLORY BOT</b> ✨\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🔥 <b>1 Bot = 10k+ Glory</b> ✅\n"
        f"🎁 <b>Refer and Earn Credits!</b>\n"
        f"🚀 <b>Launch your bot now!</b>\n\n"
        f"👤 <b>Name:</b> {user.first_name}\n"
        f"💳 <b>Credits:</b> <code>{u['credits']}</code>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await message.answer(welcome_text, reply_markup=kb_main(user.id), parse_mode="HTML")

@dp.callback_query(F.data == "verify")
async def cb_verify(cb: CallbackQuery):
    await cb.answer("✅ Verified!")
    await cb.message.delete()
    await _handle_start(cb.message, "")

@dp.callback_query(F.data == "back_main")
async def cb_back(cb: CallbackQuery):
    _user_states.pop(cb.from_user.id, None); await cb.answer(); await cb.message.delete(); await _handle_start(cb.message, "")

@dp.callback_query(F.data == "cancel")
async def cb_cancel(cb: CallbackQuery):
    _user_states.pop(cb.from_user.id, None); await cb.answer("Cancelled"); await cb.message.delete(); await _handle_start(cb.message, "")

@dp.callback_query(F.data == "profile")
async def cb_profile(cb: CallbackQuery):
    db = load_db(); u = get_user(db, cb.from_user.id)
    ref_link = f"https://t.me/{(await cb.bot.me()).username}?start=ref_{cb.from_user.id}"
    text = f"👤 <b>Your Profile</b>\n\n💳 Credits: <code>{u['credits']}</code>\n👥 Referrals: <code>{len(u.get('referrals',[]))}</code>\n\n🔗 <b>Your Referral Link:</b>\n<code>{ref_link}</code>"
    await cb.answer()
    await cb.message.edit_text(text, reply_markup=kb_back(), parse_mode="HTML")

@dp.callback_query(F.data == "refer")
async def cb_refer(cb: CallbackQuery):
    ref_link = f"https://t.me/{(await cb.bot.me()).username}?start=ref_{cb.from_user.id}"
    text = f"👥 <b>Refer & Earn</b>\n\nGet <b>{REFER_BONUS} credit</b> per invite!\n\n🔗 <b>Your Link:</b>\n<code>{ref_link}</code>"
    await cb.answer()
    await cb.message.edit_text(text, reply_markup=kb_back(), parse_mode="HTML")

@dp.callback_query(F.data == "launch")
async def cb_launch(cb: CallbackQuery):
    db = load_db(); u = get_user(db, cb.from_user.id)
    if u["credits"] < LAUNCH_COST: return await cb.answer(f"❌ Insufficient credits! You need {LAUNCH_COST}.", show_alert=True)
    _user_states[cb.from_user.id] = {"state": "wait_guild"}
    await cb.answer()
    await cb.message.edit_text("📝 <b>Launch Bot</b>\n\nPlease send the <b>Guild ID</b>:", reply_markup=kb_cancel(), parse_mode="HTML")

@dp.callback_query(F.data.startswith("region_"))
async def cb_region(cb: CallbackQuery):
    st = _user_states.get(cb.from_user.id)
    if not st: return await cb.answer("Session expired.", show_alert=True)
    region = cb.data.replace("region_", ""); gid = st["data"]["guild"]
    db = load_db(); u = get_user(db, cb.from_user.id)
    if u["credits"] < LAUNCH_COST: return await cb.answer("❌ Insufficient credits!")
    u["credits"] -= LAUNCH_COST; save_db(db); _user_states.pop(cb.from_user.id, None)
    await cb.answer("Launching...")
    await cb.message.edit_text(f"⏳ <b>Launching {BOTS_PER_LAUNCH} Bots...</b>\n\n🏰 Guild: <code>{gid}</code>\n🌍 Region: <code>{region}</code>", parse_mode="HTML")
    asyncio.create_task(_launch_worker(cb.bot, cb.from_user.id, gid, region))

@dp.callback_query(F.data == "mybot")
async def cb_mybot(cb: CallbackQuery):
    db = load_db(); u = get_user(db, cb.from_user.id)
    if not u["bots"]: return await cb.answer("You haven't launched any bots yet.", show_alert=True)
    lines = ["🤖 <b>Your Active Bots</b>\n"]
    for i, b in enumerate(u["bots"][-5:][::-1], 1):
        lines.append(f"#{i} 🏰 Guild: <code>{b['guild_id']}</code> | 🌍 {b['region']}")
    await cb.answer()
    await cb.message.edit_text("\n".join(lines), reply_markup=kb_back(), parse_mode="HTML")


# ==================== ADMIN PANEL ====================
def kb_admin():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Statistics", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 All Users", callback_data="admin_all_users")],
        [InlineKeyboardButton(text="📢 Broadcast/Post", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="🔙 Main Menu", callback_data="back_main")]
    ])

@dp.callback_query(F.data == "admin")
async def cb_admin(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return await cb.answer("⛔ Admin Only", show_alert=True)
    await cb.answer()
    await cb.message.edit_text("⚙️ <b>SABBIR XYZ GLORY - Admin Panel</b>\n\nSelect an option:", reply_markup=kb_admin(), parse_mode="HTML")

@dp.callback_query(F.data == "admin_stats")
async def cb_admin_stats(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    db = load_db(); users = db.get("users", {})
    total_users = len(users)
    total_credits = sum(u.get("credits", 0) for u in users.values())
    total_bots = sum(len(u.get("bots", [])) for u in users.values())
    
    text = f"📊 <b>Bot Statistics</b>\n\n👥 Total Users: <b>{total_users}</b>\n💳 Total Credits: <b>{total_credits}</b>\n🤖 Total Bots Launched: <b>{total_bots}</b>"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Back", callback_data="admin")]])
    await cb.answer()
    await cb.message.edit_text(text, reply_markup=kb, parse_mode="HTML")

@dp.callback_query(F.data == "admin_all_users")
async def cb_admin_all_users(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    db = load_db(); users = db.get("users", {})
    
    rows = []
    for uid, u in list(users.items())[-30:]: # Show last 30
        name = u.get("first_name", "Unknown")
        icon = "🚫" if u.get("banned") else "👤"
        rows.append([InlineKeyboardButton(text=f"{icon} {name} ({uid})", callback_data=f"admin_viewuser_{uid}")])
    
    rows.append([InlineKeyboardButton(text="🔙 Back", callback_data="admin")])
    await cb.answer()
    await cb.message.edit_text("👥 <b>All Users:</b>\nClick on a user to manage them.", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")

@dp.callback_query(F.data.startswith("admin_viewuser_"))
async def cb_admin_viewuser(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    uid = cb.data.split("_")[2]
    db = load_db()
    if uid not in db["users"]: return await cb.answer("User not found", show_alert=True)
    
    u = db["users"][uid]
    name = u.get("first_name", "Unknown")
    credits = u.get("credits", 0)
    bots = len(u.get("bots", []))
    status = "🚫 Banned" if u.get("banned") else "✅ Active"
    
    text = f"👤 <b>User Details</b>\n\n🆔 ID: <code>{uid}</code>\n📛 Name: <b>{name}</b>\n💳 Credits: <b>{credits}</b>\n🤖 Bots: <b>{bots}</b>\n📌 Status: <b>{status}</b>"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎁 +10", callback_data=f"admin_gift_10_{uid}"), 
         InlineKeyboardButton(text="🎁 +50", callback_data=f"admin_gift_50_{uid}"), 
         InlineKeyboardButton(text="🎁 +100", callback_data=f"admin_gift_100_{uid}")],
        [InlineKeyboardButton(text="✏️ Custom Gift", callback_data=f"admin_customgift_{uid}"),
         InlineKeyboardButton(text="🚫 Ban/Unban", callback_data=f"admin_ban_{uid}")],
        [InlineKeyboardButton(text="🔙 Back to Users", callback_data="admin_all_users")]
    ])
    await cb.answer()
    await cb.message.edit_text(text, reply_markup=kb, parse_mode="HTML")

@dp.callback_query(F.data.startswith("admin_gift_"))
async def cb_admin_gift_quick(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    parts = cb.data.split("_")
    amount = int(parts[2])
    uid = parts[3]
    
    db = load_db()
    if uid in db["users"]:
        db["users"][uid]["credits"] += amount
        save_db(db)
        await cb.answer(f"✅ Gifted {amount} credits!", show_alert=True)
        await cb_admin_viewuser(cb)
        try: await cb.bot.send_message(uid, f"🎁 Admin gifted you <b>{amount}</b> credits!", parse_mode="HTML")
        except: pass

@dp.callback_query(F.data.startswith("admin_ban_"))
async def cb_admin_ban(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    uid = cb.data.split("_")[2]
    db = load_db()
    if uid in db["users"]:
        db["users"][uid]["banned"] = not db["users"][uid].get("banned", False)
        save_db(db)
        status = "Banned 🚫" if db["users"][uid]["banned"] else "Unbanned ✅"
        await cb.answer(f"User is now {status}!", show_alert=True)
        await cb_admin_viewuser(cb)

@dp.callback_query(F.data.startswith("admin_customgift_"))
async def cb_admin_customgift(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    uid = cb.data.split("_")[2]
    _user_states[cb.from_user.id] = {"state": "wait_gift_amount", "target_uid": uid}
    await cb.answer()
    await cb.message.edit_text(f"✏️ <b>Custom Gift</b>\n\nSend the amount of credits to gift to <code>{uid}</code>:\n(Send a number)", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Cancel", callback_data="admin")]]), parse_mode="HTML")

@dp.callback_query(F.data == "admin_broadcast")
async def cb_admin_broadcast(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): return
    _user_states[cb.from_user.id] = {"state": "wait_broadcast"}
    await cb.answer()
    await cb.message.edit_text("📢 <b>Broadcast Message</b>\n\nSend the message you want to send to ALL users:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Cancel", callback_data="admin")]]), parse_mode="HTML")

# ==================== TEXT HANDLER (STATES) ====================
@dp.message(F.text)
async def handle_text(message: Message):
    uid = message.from_user.id
    st = _user_states.get(uid)
    
    if not st: 
        return await _handle_start(message, "")
        
    # Normal User Launch State
    if st["state"] == "wait_guild":
        digits = "".join(ch for ch in message.text if ch.isdigit())
        if not digits: return await message.answer("❌ Invalid ID. Send numbers only:")
        st["state"] = "wait_region"; st["data"] = {"guild": digits}
        return await message.answer(f"✅ Guild ID: <code>{digits}</code>\n🌍 Select Region:", reply_markup=kb_regions(), parse_mode="HTML")
        
    # Admin Custom Gift State
    if st["state"] == "wait_gift_amount":
        target_uid = st["target_uid"]
        try:
            amount = int(message.text)
            db = load_db()
            if target_uid in db["users"]:
                db["users"][target_uid]["credits"] += amount
                save_db(db)
                await message.answer(f"✅ Successfully gifted <b>{amount}</b> credits to <code>{target_uid}</code>!", reply_markup=kb_admin(), parse_mode="HTML")
                try: await message.bot.send_message(target_uid, f"🎁 Admin gifted you <b>{amount}</b> credits!", parse_mode="HTML")
                except: pass
            else:
                await message.answer("❌ User not found.", reply_markup=kb_admin())
        except ValueError:
            return await message.answer("❌ Please send a valid number:")
        _user_states.pop(uid, None)
        return

    # Admin Broadcast State
    if st["state"] == "wait_broadcast":
        db = load_db()
        sent = 0; failed = 0
        msg = await message.answer("⏳ <b>Broadcasting message to all users...</b>", parse_mode="HTML")
        for target_uid in db["users"].keys():
            try:
                await message.bot.send_message(target_uid, f"📢 <b>Announcement</b>\n\n{message.text}", parse_mode="HTML")
                sent += 1
                await asyncio.sleep(0.05)
            except Exception:
                failed += 1
        _user_states.pop(uid, None)
        await msg.edit_text(f"✅ <b>Broadcast Complete!</b>\n\nDelivered: {sent}\nFailed/Blocked: {failed}", reply_markup=kb_admin(), parse_mode="HTML")
        return

# ==================== MAIN ====================
async def auto_restart():
    for t in sami.load_all_team_files():
        for acc in t.get("accounts", []):
            uid = str(acc.get("uid"))
            if uid and acc.get("password") and uid not in sami.bot_state.account_workers:
                task = asyncio.create_task(sami.account_loop_guest(uid, acc["password"], region_override=t.get("region"), clan_override=t.get("clan_id"), group_id=t.get("group_id")))
                sami.bot_state.account_workers[uid] = task

async def main():
    print("="*50); print("SABBIR XYZ GLORY MASTER BOT"); print("="*50)
    
    webapp = web.Application()
    r = webapp.router
    r.add_get("/", sami.serve_index); r.add_get("/api/stats", sami.api_stats); r.add_get("/api/ping", sami.api_ping)
    runner = web.AppRunner(webapp); await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", 10000))).start()
    print("[WEB] Server online.")

    asyncio.create_task(auto_restart())

    bot = Bot(token=TG_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    print(f"[TG] @{(await bot.me()).username} Online.")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    asyncio.run(main())