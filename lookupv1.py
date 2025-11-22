import requests
import uuid
import json
import time
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import random

TOKEN = '8541493170:AAF20WPxKCOjCTlvyCw9Lyn6XaA5cbvtdGE'
bot = telebot.TeleBot(TOKEN)

user_states = {}
user_last_time = {}
USER_COOLDOWN = 6

# ضع هنا كوكيز حساب إنستغرام عادي (جديد أو قديم ما يهم)
# كيف تجيب الكوكيز؟ افتح إنستغرام على الكروم → سجل دخول → F12 → Application → Cookies → انسخ كل القيم
COOKIES = {
    "sessionid": "7018196990%3A1a2b3c4d5e6f7g8h9i0j%3A10",   # غيرها بجلستك
    "csrftoken": "AbCdEfGhIjKlMnOpQrStUv",
    "mid": "ZabcdE-FgHiJkLmNoPqRsT",
    "ig_did": "12345678-ABCD-EFGH-IJKL-MNOPQR",
    "ds_user_id": "7018196990",
}

headers = {
    "User-Agent": "Instagram 219.0.0.12.117 Android",
    "X-IG-App-ID": "567067343352427",
    "X-CSRFToken": COOKIES["csrftoken"],
    "Cookie": "; ".join([f"{k}={v}" for k, v in COOKIES.items()])
}

def lookup(username):
    try:
        # أول شيء نجيب user_id من الويب (أسرع وأضمن)
        web_url = f"https://www.instagram.com/{username}/?__a=1&__d=dis"
        r = requests.get(web_url, headers=headers, timeout=10)
        
        if r.status_code == 200:
            data = r.json()
            user = data["graphql"]["user"]
            
            output = f"""User ID: {user['id']}
Full Name: {user['full_name']}
Username: @{user['username']}
Bio: {user.get('biography', 'N/A')}
Posts: {user['edge_owner_to_timeline_media']['count']}
Followers: {user['edge_followed_by']['count']}
Following: {user['edge_follow']['count']}
Is Private: {'Yes' if user['is_private'] else 'No'}
Is Verified: {'Yes' if user['is_verified'] else 'No'}
External URL: {user.get('external_url', 'N/A')}"""

            avatar = user['profile_pic_url_hd']
            return output, avatar

        # لو الويب ما اشتغل نجرب الـ lookup القديم
        url = "https://i.instagram.com:443/api/v1/users/lookup/"
        data = {
            "q": username,
        }
        r = requests.post(url, headers=headers, data=data, timeout=10)
        if r.status_code == 200:
            res = r.json().get("user", {})
            if res:
                pk = res["pk"]
                info_url = f"https://i.instagram.com:443/api/v1/users/{pk}/info/"
                info = requests.get(info_url, headers=headers).json().get("user", {})
                
                output = f"""User ID: {pk}
Full Name: {res.get('full_name')}
Email Sent: {r.json().get('email_sent')}
SMS Sent: {r.json().get('sms_sent')}
Obfuscated Phone: {r.json().get('obfuscated_phone', 'N/A')}
Is Verified: {'Yes' if res.get('is_verified') else 'No'}
Privacy: {'Private' if res.get('is_private') else 'Public'}
"""
                
                avatar = info.get("hd_profile_pic_url_info", {}).get("url") or info.get("profile_pic_url")
                return output, avatar
                
        return "Failed", None
        
    except:
        return "Failed", None

@bot.message_handler(commands=['start'])
def start(m):
    bot.send_message(m.chat.id, "Send Username")
    user_states[m.chat.id] = "wait"

@bot.message_handler(func=lambda m: True)
def all(m):
    cid = m.chat.id
    if cid not in user_states: return
    
    now = time.time()
    if cid in user_last_time and now - user_last_time[cid] < USER_COOLDOWN:
        bot.reply_to(m, "Wait Please 6s")
        return
    user_last_time[cid] = now
    
    username = m.text.strip().replace("@", "")
    msg = bot.reply_to(m, "Grabbing Info's")
    
    result, avatar = lookup(username)
    
    markup = InlineKeyboardMarkup()
    if avatar and "Failed" not in result:
        markup.add(InlineKeyboardButton("Avatar URL", url=avatar))
    markup.add(InlineKeyboardButton("RESERVIED", url="https://instagram.com/reservied"))
    
    bot.edit_message_text(result, cid, msg.message_id, reply_markup=markup)
    del user_states[cid]

bot.polling(non_stop=True)