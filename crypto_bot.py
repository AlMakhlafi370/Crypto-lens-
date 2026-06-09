import asyncio
import logging
import os
from datetime import datetime
from binance_analyzer import BinanceAnalyzer
from telegram_sender import TelegramSender

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = "8737549536:AAFIVP6ILWjl9j9XNnLq2sdTg31HE_SfwP0"
TELEGRAM_CHANNEL_ID = "@Cryptolens2"

VOLUME_SPIKE_THRESHOLD = 1.5
LIQUIDITY_MIN_USD = 50_000
SCAN_INTERVAL = 5
TIMEFRAMES = ["15m", "1h", "4h"]
LOOKBACK_CANDLES = 20

async def main():
    logger.info("🚀 تشغيل بوت Smart Money...")
    
    analyzer = BinanceAnalyzer()
    sender = TelegramSender(TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID)
    
    await sender.send_message(
        "✅ *بوت Smart Money* تم تشغيله بنجاح!\n"
        f"🔍 يراقب جميع أزواج USDT على Binance Spot\n"
        f"⏱️ فترة الفحص: كل {SCAN_INTERVAL} ثواني"
    )
    
    while True:
        try:
            start_time = datetime.now()
            symbols = await analyzer.get_usdt_symbols()
            logger.info(f"🔍 فحص {len(symbols)} عملة...")
            
            for symbol in symbols:
                # ==============================
                # المرحلة 1: فحص السيولة (مستقل)
                # ==============================
                try:
                    for tf in TIMEFRAMES:
                        result = await analyzer.analyze_symbol(
                            symbol, tf, LOOKBACK_CANDLES,
                            VOLUME_SPIKE_THRESHOLD, LIQUIDITY_MIN_USD
                        )
                        
                        if result and result.get("alert"):
                            # ✅ فقط إذا كان الاتجاه صاعد (Long)
                            if result.get("trend") == "Bullish":
                                msg = format_liquidity_alert(result)
                                await sender.send_message(msg)
                                await asyncio.sleep(1)
                            break
                except Exception as e:
                    logger.debug(f"خطأ السيولة {symbol}: {e}")
                
                # ==============================
                # المرحلة 2: فحص النماذج (مستقل)
                # ==============================
                try:
                    for tf in TIMEFRAMES:
                        result = await analyzer.analyze_symbol(
                            symbol, tf, LOOKBACK_CANDLES,
                            VOLUME_SPIKE_THRESHOLD, 1
                        )
                        
                        if result and result.get("alert"):
                            # ✅ فقط التقاطعات الإيجابية
                            crossovers = result.get("mas", {}).get("crossovers", [])
                            bullish_crossovers = [c for c in crossovers if c.get("sentiment") == "bullish"]
                            
                            if bullish_crossovers:
                                msg = format_ma_crossover_alert(result)
                                await sender.send_message(msg)
                                await asyncio.sleep(1)
                            
                            # ✅ فقط الدايفرجنس الإيجابي (شراء)
                            if result.get("divergence") == "bullish" and result.get("rsi_condition") == "oversold":
                                msg = format_divergence_alert(result)
                                await sender.send_message(msg)
                                await asyncio.sleep(1)
                            
                            # ✅ فقط النماذج الصاعدة
                            patterns = result.get("patterns", [])
                            bullish_patterns = [p for p in patterns if p.get("sentiment") == "bullish"]
                            
                            if bullish_patterns:
                                msg = format_pattern_alert(result)
                                await sender.send_message(msg)
                                await asyncio.sleep(1)
                except Exception as e:
                    logger.debug(f"خطأ النماذج {symbol}: {e}")
            
            elapsed = (datetime.now() - start_time).seconds
            wait_time = max(1, SCAN_INTERVAL - elapsed)
            await asyncio.sleep(wait_time)
            
        except Exception as e:
            logger.error(f"❌ خطأ: {e}")
            await asyncio.sleep(30)

# ==============================
# رسالة السيولة
# ==============================
def format_liquidity_alert(data: dict) -> str:
    mf = data.get("money_flow", {})
    liquidity = data.get("liquidity_usd", 0)
    price = data['price']
    target1 = data['target1']
    target2 = data['target2']
    invalidation = data['invalidation']
    
    if liquidity >= 1_000_000:
        liquidity_str = f"+{liquidity/1_000_000:.1f}M USDT"
    else:
        liquidity_str = f"+{liquidity/1_000:.0f}K USDT"
    
    volume_pct = data.get("volume_ratio", 0) * 100
    
    # حساب النسبة
    if target2 > price:
        profit_pct = ((target2 - price) / price) * 100
        loss_pct = abs((price - invalidation) / price) * 100
    else:
        profit_pct = abs((price - target2) / price) * 100
        loss_pct = abs((invalidation - price) / price) * 100
    
    risk_reward = f"{profit_pct:.1f}% الربح / {loss_pct:.1f}% الخسارة"
    
    msg = (
        f"📡 *تنبيه سيولة*\n"
        f"👤 @Makhlafi2\n"
        f"{'─'*35}\n"
        f"💎 *العملة:* `{data['symbol']}`\n"
        f"💵 *السيولة الداخلة:* `{liquidity_str}`\n"
        f"📊 *الإطار:* `{data['timeframe'].upper()}`\n"
        f"📈 *نسبة الحجم:* `{volume_pct:.0f}% من المتوسط`\n"
        f"{'─'*35}\n"
        f"💹 *تدفق الأموال:*\n"
        f"    • اتجاه: `{mf.get('direction', 'N/A')}`\n"
        f"    • قوة: `{mf.get('strength', 'N/A')}`\n"
        f"    • شراء: `{mf.get('buy_pct', 0):.1f}%` | بيع: `{mf.get('sell_pct', 0):.1f}%`\n"
        f"{'─'*35}\n"
        f"💰 *خطة الدخول والخروج:*\n"
        f"    🟢 سعر الدخول: `{price:,.8f}`\n"
        f"    🎯 الهدف 1: `{target1:,.8f}`\n"
        f"    🎯 الهدف 2: `{target2:,.8f}`\n"
        f"    🛑 وقف الخسارة: `{invalidation:,.8f}`\n"
        f"    📊 نسبة الربح/الخسارة: `{risk_reward}`\n"
        f"{'─'*35}\n"
        f"⚠️ *تحذير المخاطر:*\n"
        f"    • هذا تحليل آلي وليس توصية استثمارية\n"
        f"    • ادخل بحجم آمن من رأس المال\n"
        f"    • لا تتجاوز نسبة المخاطرة 2% من رصيدك\n"
        f"    • استخدم وقف الخسارة دائماً"
    )
    return msg

# ==============================
# رسالة التقاطعات
# ==============================
def format_ma_crossover_alert(data: dict) -> str:
    mas = data.get("mas", {})
    crossovers = mas.get("crossovers", [])
    fib = mas.get("fib_levels", {})
    price = data["price"]
    target1 = data['target1']
    target2 = data['target2']
    invalidation = data['invalidation']
    
    if not crossovers:
        return ""
    
    signals = "\n".join([f"    {c['signal']}" for c in crossovers])
    
    fib_text = "📊 *مستويات فيبوناتشي (التصحيح):*\n"
    fib_text += f"    23.6%: `{fib.get('fib_236', 0):.8f}`\n"
    fib_text += f"    38.2%: `{fib.get('fib_382', 0):.8f}`\n"
    fib_text += f"    50.0%: `{fib.get('fib_50', 0):.8f}`\n"
    fib_text += f"    61.8%: `{fib.get('fib_618', 0):.8f}`"
    
    if target2 > price:
        profit_pct = ((target2 - price) / price) * 100
        loss_pct = abs((price - invalidation) / price) * 100
    else:
        profit_pct = abs((price - target2) / price) * 100
        loss_pct = abs((invalidation - price) / price) * 100
    
    risk_reward = f"{profit_pct:.1f}% الربح / {loss_pct:.1f}% الخسارة"
    
    msg = (
        f"📈 *تقاطع الموفينجات*\n"
        f"👤 @Makhlafi2\n"
        f"{'─'*35}\n"
        f"💎 *العملة:* `{data['symbol']}`\n"
        f"📊 *الإطار:* `{data['timeframe'].upper()}`\n"
        f"{'─'*35}\n"
        f"📍 *التقاطعات:*\n"
        f"{signals}\n"
        f"{'─'*35}\n"
        f"{fib_text}\n"
        f"{'─'*35}\n"
        f"💰 *خطة الدخول والخروج:*\n"
        f"    🟢 سعر الدخول: `{price:,.8f}`\n"
        f"    🎯 الهدف 1: `{target1:,.8f}`\n"
        f"    🎯 الهدف 2: `{target2:,.8f}`\n"
        f"    🛑 وقف الخسارة: `{invalidation:,.8f}`\n"
        f"    📊 نسبة الربح/الخسارة: `{risk_reward}`"
    )
    return msg

# ==============================
# رسالة الدايفرجنس
# ==============================
def format_divergence_alert(data: dict) -> str:
    div_type = data.get("divergence", "")
    rsi = data.get("rsi", 0)
    price = data["price"]
    target1 = data['target1']
    target2 = data['target2']
    invalidation = data['invalidation']
    
    if div_type == "bullish":
        div_signal = "🟢 دايفرجنس إيجابي (Bullish Divergence)"
        interpretation = "إشارة شراء قوية - السعر قد ينعكس للأعلى"
    else:
        div_signal = "🔴 دايفرجنس سلبي (Bearish Divergence)"
        interpretation = "إشارة بيع قوية - السعر قد ينعكس للأسفل"
    
    if target2 > price:
        profit_pct = ((target2 - price) / price) * 100
        loss_pct = abs((price - invalidation) / price) * 100
    else:
        profit_pct = abs((price - target2) / price) * 100
        loss_pct = abs((invalidation - price) / price) * 100
    
    risk_reward = f"{profit_pct:.1f}% الربح / {loss_pct:.1f}% الخسارة"
    
    msg = (
        f"⚡ *دايفرجنس + تشبع*\n"
        f"👤 @Makhlafi2\n"
        f"{'─'*35}\n"
        f"💎 *العملة:* `{data['symbol']}`\n"
        f"📊 *الإطار:* `{data['timeframe'].upper()}`\n"
        f"{'─'*35}\n"
        f"{div_signal}\n"
        f"🔥 *RSI:* `{rsi:.1f}` (تشبع {'بيعي' if div_type == 'bullish' else 'شرائي'})\n"
        f"💡 *التفسير:* {interpretation}\n"
        f"{'─'*35}\n"
        f"💰 *خطة الدخول والخروج:*\n"
        f"    🟢 سعر الدخول: `{price:,.8f}`\n"
        f"    🎯 الهدف 1: `{target1:,.8f}`\n"
        f"    🎯 الهدف 2: `{target2:,.8f}`\n"
        f"    🛑 وقف الخسارة: `{invalidation:,.8f}`\n"
        f"    📊 نسبة الربح/الخسارة: `{risk_reward}`"
    )
    return msg

# ==============================
# رسالة النماذج
# ==============================
def format_pattern_alert(data: dict) -> str:
    patterns = data.get("patterns", [])
    price = data["price"]
    target1 = data['target1']
    target2 = data['target2']
    invalidation = data['invalidation']
    
    if not patterns:
        return ""
    
    pattern_list = ""
    for p in patterns:
        name = p.get("name", "Unknown")
        status = p.get("status", "")
        pattern_type = f"({p.get('type', '')})"
        pattern_list += f"    • {name} {pattern_type} {status}\n"
    
    if target2 > price:
        profit_pct = ((target2 - price) / price) * 100
        loss_pct = abs((price - invalidation) / price) * 100
    else:
        profit_pct = abs((price - target2) / price) * 100
        loss_pct = abs((invalidation - price) / price) * 100
    
    risk_reward = f"{profit_pct:.1f}% الربح / {loss_pct:.1f}% الخسارة"
    
    msg = (
        f"🔷 *نموذج فني*\n"
        f"👤 @Makhlafi2\n"
        f"{'─'*35}\n"
        f"💎 *العملة:* `{data['symbol']}`\n"
        f"📊 *الإطار:* `{data['timeframe'].upper()}`\n"
        f"{'─'*35}\n"
        f"📍 *النماذج المكتشفة:*\n"
        f"{pattern_list}"
        f"{'─'*35}\n"
        f"💰 *خطة الدخول والخروج:*\n"
        f"    🟢 سعر الدخول: `{price:,.8f}`\n"
        f"    🎯 الهدف 1: `{target1:,.8f}`\n"
        f"    🎯 الهدف 2: `{target2:,.8f}`\n"
        f"    🛑 وقف الخسارة: `{invalidation:,.8f}`\n"
        f"    📊 نسبة الربح/الخسارة: `{risk_reward}`\n"
        f"{'─'*35}\n"
        f"⚠️ *تحذير المخاطر:*\n"
        f"    • النموذج لم يكتمل - راقب الاختراق\n"
        f"    • ادخل بعد التأكيد مع حجم عالي\n"
        f"    • تجنب الاختراقات الوهمية"
    )
    return msg

if __name__ == "__main__":
    asyncio.run(main())
