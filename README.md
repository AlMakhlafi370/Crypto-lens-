# 📡 Smart Money Bot - بوت مراقبة سوق العملات الرقمية

بوت تلجرام لمراقبة سيولة وأحجام التداول على منصة Binance Spot مع تحليل فني تلقائي متكامل.

---

## 🚀 المميزات

- ✅ مراقبة جميع أزواج USDT على Binance كل دقيقة
- ✅ اكتشاف السيولة غير الطبيعية وارتفاع الحجم
- ✅ تحليل على 3 أطر زمنية: 15m / 1H / 4H
- ✅ RSI + MACD (مع اكتشاف التقاطعات)
- ✅ MA50 و MA200
- ✅ اكتشاف الدايفرجنس الإيجابي والسلبي
- ✅ اكتشاف النماذج الفنية (H&S، مثلثات، قنوات، Double Top/Bottom)
- ✅ تحديد الدعم والمقاومة + الأهداف + نقطة الإلغاء

---

## 📦 التثبيت

### 1. متطلبات النظام
- Python 3.10+

### 2. تثبيت المكتبات
```bash
pip install -r requirements.txt
```

### 3. إعداد المتغيرات
```bash
cp .env.example .env
```
ثم عدّل ملف `.env` بمعلوماتك:

```env
TELEGRAM_BOT_TOKEN=توكن_البوت_من_BotFather
TELEGRAM_CHANNEL_ID=@اسم_القناة
```

---

## ⚙️ الإعداد

### إنشاء بوت تلجرام:
1. افتح تلجرام وابحث عن **@BotFather**
2. أرسل `/newbot` وأعطه اسماً
3. انسخ التوكن وضعه في `.env`

### إضافة البوت للقناة:
1. افتح إعدادات القناة
2. أضف البوت كـ **Administrator**
3. امنحه صلاحية **Post Messages**

---

## ▶️ التشغيل

```bash
python bot.py
```

### التشغيل كـ Service (Linux):
```bash
# إنشاء الخدمة
sudo nano /etc/systemd/system/smartmoney.service

[Unit]
Description=Smart Money Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/path/to/crypto_bot
ExecStart=/usr/bin/python3 bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target

# تفعيل الخدمة
sudo systemctl enable smartmoney
sudo systemctl start smartmoney
```

---

## 📊 مثال على التنبيه

```
📡 Smart Money Alert
──────────────────────────────
💎 Coin: ETHUSDT
💰 Price: 2,350.0000 USDT
💵 Liquidity Inflow: +4.2M USDT
📊 Timeframe: 1h
📈 Volume Spike: 420% of avg
──────────────────────────────
📈 Trend: صاعد (Bullish)
📍 Support: 2,280.0
📍 Resistance: 2,420.0
🔥 RSI: 58.3
✅ MACD Bullish Cross
📉 MA50: 2,310.0 | MA200: 2,150.0 | 📈 فوق MA50 & MA200
🟢 دايفرجنس إيجابي (Bullish Divergence)
🔷 النماذج: Ascending Triangle 📐
──────────────────────────────
🎯 Target 1: 2,420.0
🎯 Target 2: 2,493.8
❌ Invalidation: 2,265.6
──────────────────────────────
⚠️ هذا تحليل آلي وليس توصية استثمارية.
```

---

## ⚙️ تخصيص الإعدادات

في ملف `bot.py` يمكنك تعديل:

| المتغير | الافتراضي | الوصف |
|---------|-----------|-------|
| `VOLUME_SPIKE_THRESHOLD` | `3.0` | نسبة الحجم (3x = 3 أضعاف المتوسط) |
| `LIQUIDITY_MIN_USD` | `500,000` | الحد الأدنى للسيولة بالدولار |
| `SCAN_INTERVAL` | `60` | فترة الفحص بالثواني |
| `TIMEFRAMES` | `15m, 1h, 4h` | الأطر الزمنية |
| `LOOKBACK_CANDLES` | `20` | عدد الشمعات للمقارنة |

---

## ⚠️ تنبيه
هذا البوت للأغراض التعليمية فقط. لا يُعدّ أي تحليل توصية استثمارية.
