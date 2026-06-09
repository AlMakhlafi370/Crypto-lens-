import logging
import numpy as np
from typing import Optional, Dict, List
import aiohttp

logger = logging.getLogger(__name__)
BINANCE_API = "https://api.binance.com/api/v3"

class BinanceAnalyzer:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self):
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def _get(self, endpoint, params=None):
        session = await self._get_session()
        url = f"{BINANCE_API}{endpoint}"
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            return await resp.json()

    async def get_usdt_symbols(self):
        data = await self._get("/exchangeInfo")
        exclude = ["UP", "DOWN", "BEAR", "BULL"]
        return [s["symbol"] for s in data["symbols"]
                if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"
                and s["isSpotTradingAllowed"] and not any(k in s["symbol"] for k in exclude)]

    async def get_klines(self, symbol, interval, limit=250):
        data = await self._get("/klines", {"symbol": symbol, "interval": interval, "limit": limit})
        return [{
            "open": float(d[1]), "high": float(d[2]), "low": float(d[3]),
            "close": float(d[4]), "volume": float(d[5]), "quote_volume": float(d[7]),
        } for d in data]

    # ==============================
    # السيولة
    # ==============================
    def detect_volume_spike(self, candles, lookback, threshold):
        if len(candles) < lookback + 1:
            return False, 0, 0
        vols = [c["quote_volume"] for c in candles]
        recent = vols[-1]
        avg = np.mean(vols[-lookback-1:-1])
        if avg == 0:
            return False, 0, 0
        ratio = recent / avg
        return ratio >= threshold, ratio, recent

    # ==============================
    # تدفق الأموال الذكية
    # ==============================
    def calculate_money_flow(self, candles):
        buy_vol = sell_vol = 0
        for c in candles[-20:]:
            if c["close"] >= c["open"]:
                buy_vol += c["quote_volume"]
            else:
                sell_vol += c["quote_volume"]
        total = buy_vol + sell_vol
        buy_pct = (buy_vol / total * 100) if total > 0 else 50
        sell_pct = 100 - buy_pct
        cvd = buy_vol - sell_vol

        if buy_pct >= 70:
            strength = "قوي جداً 🔥"
            direction = "شراء"
        elif buy_pct >= 60:
            strength = "قوي"
            direction = "شراء"
        elif buy_pct >= 53:
            strength = "ضعيف"
            direction = "شراء"
        elif sell_pct >= 70:
            strength = "قوي جداً 🔥"
            direction = "بيع"
        elif sell_pct >= 60:
            strength = "قوي"
            direction = "بيع"
        elif sell_pct >= 53:
            strength = "ضعيف"
            direction = "بيع"
        else:
            strength = "محايد"
            direction = "محايد"

        return {
            "buy_pct": round(buy_pct, 1),
            "sell_pct": round(sell_pct, 1),
            "cvd": cvd,
            "direction": direction,
            "strength": strength,
            "buy_volume": buy_vol,
            "sell_volume": sell_vol,
        }

    # ==============================
    # RSI
    # ==============================
    def calculate_rsi(self, closes, period=14):
        if len(closes) < period + 1:
            return 50.0
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        if avg_loss == 0:
            return 100.0
        return 100 - (100 / (1 + avg_gain / avg_loss))

    # ==============================
    # MACD
    # ==============================
    def calculate_macd(self, closes):
        if len(closes) < 26:
            return None, None, None
        def ema(data, p):
            k = 2 / (p + 1)
            r = [data[0]]
            for x in data[1:]:
                r.append(x * k + r[-1] * (1 - k))
            return r
        e12 = ema(closes, 12)
        e26 = ema(closes, 26)
        macd = [a - b for a, b in zip(e12[-len(e26):], e26)]
        if len(macd) < 9:
            return macd[-1], 0, None
        sig = ema(macd, 9)
        cross = None
        if macd[-2] - sig[-2] < 0 and macd[-1] - sig[-1] > 0:
            cross = "bullish"
        elif macd[-2] - sig[-2] > 0 and macd[-1] - sig[-1] < 0:
            cross = "bearish"
        return macd[-1], sig[-1], cross

    # ==============================
    # المتوسطات المتحركة + التقاطعات + فيبوناتشي
    # ==============================
    def calculate_mas_with_crossovers(self, closes):
        def ma(p):
            return float(np.mean(closes[-p:])) if len(closes) >= p else None
        
        ma50  = ma(50)
        ma100 = ma(100)
        ma200 = ma(200)
        
        crossovers = []
        price = closes[-1]
        
        # التقاطعات
        if len(closes) >= 200:
            prev_closes = closes[:-1]
            prev_ma50  = float(np.mean(prev_closes[-50:])) if len(prev_closes) >= 50 else None
            prev_ma100 = float(np.mean(prev_closes[-100:])) if len(prev_closes) >= 100 else None
            prev_ma200 = float(np.mean(prev_closes[-200:])) if len(prev_closes) >= 200 else None

            # Golden/Death Cross
            if prev_ma50 and prev_ma200:
                if prev_ma50 < prev_ma200 and ma50 > ma200:
                    crossovers.append({
                        "type": "Golden Cross",
                        "signal": "✅ MA50 قطع MA200 للأعلى (إيجابي 🚀)",
                        "sentiment": "bullish"
                    })
                elif prev_ma50 > prev_ma200 and ma50 < ma200:
                    crossovers.append({
                        "type": "Death Cross",
                        "signal": "❌ MA50 قطع MA200 للأسفل (سلبي ☠️)",
                        "sentiment": "bearish"
                    })

            # MA50/100 Cross
            if prev_ma50 and prev_ma100:
                if prev_ma50 < prev_ma100 and ma50 > ma100:
                    crossovers.append({
                        "type": "MA50/100",
                        "signal": "✅ MA50 قطع MA100 للأعلى (إيجابي)",
                        "sentiment": "bullish"
                    })
                elif prev_ma50 > prev_ma100 and ma50 < ma100:
                    crossovers.append({
                        "type": "MA50/100",
                        "signal": "❌ MA50 قطع MA100 للأسفل (سلبي)",
                        "sentiment": "bearish"
                    })

            # MA100/200 Cross
            if prev_ma100 and prev_ma200:
                if prev_ma100 < prev_ma200 and ma100 > ma200:
                    crossovers.append({
                        "type": "MA100/200",
                        "signal": "✅ MA100 قطع MA200 للأعلى (إيجابي)",
                        "sentiment": "bullish"
                    })
                elif prev_ma100 > prev_ma200 and ma100 < ma200:
                    crossovers.append({
                        "type": "MA100/200",
                        "signal": "❌ MA100 قطع MA200 للأسفل (سلبي)",
                        "sentiment": "bearish"
                    })

        # مستويات فيبوناتشي من آخر قاع/قمة
        support_fib = self._calculate_fibonacci_levels(closes)

        return {
            "ma50": ma50, "ma100": ma100, "ma200": ma200,
            "crossovers": crossovers,
            "fib_levels": support_fib,
        }

    def _calculate_fibonacci_levels(self, closes):
        highs = [c for c in closes[-100:]]
        high = max(highs[-50:])
        low = min(highs[-50:])
        diff = high - low
        
        levels = {
            "fib_0": low,
            "fib_236": low + diff * 0.236,
            "fib_382": low + diff * 0.382,
            "fib_50": low + diff * 0.5,
            "fib_618": low + diff * 0.618,
            "fib_100": high,
        }
        return {k: round(v, 6) for k, v in levels.items()}

    # ==============================
    # الدعم والمقاومة
    # ==============================
    def find_support_resistance(self, candles, price):
        highs = [c["high"] for c in candles[-100:]]
        lows  = [c["low"]  for c in candles[-100:]]
        
        ph, pl = [], []
        for i in range(3, len(highs) - 3):
            if highs[i] == max(highs[i-3:i+4]):
                ph.append(highs[i])
            if lows[i] == min(lows[i-3:i+4]):
                pl.append(lows[i])

        def cluster(levels, thr=0.005):
            if not levels:
                return []
            levels = sorted(levels)
            clusters = [[levels[0]]]
            for l in levels[1:]:
                if (l - clusters[-1][-1]) / clusters[-1][-1] < thr:
                    clusters[-1].append(l)
                else:
                    clusters.append([l])
            return [float(np.mean(c)) for c in clusters]

        res_levels = cluster([h for h in ph if h > price * 1.002])
        sup_levels = cluster([l for l in pl if l < price * 0.998])

        resistance = min(res_levels) if res_levels else price * 1.03
        support    = max(sup_levels) if sup_levels else price * 0.97

        if resistance < price * 1.005:
            resistance = price * 1.03
        if support > price * 0.995:
            support = price * 0.97

        return round(support, 6), round(resistance, 6)

    # ==============================
    # الاتجاه
    # ==============================
    def detect_trend(self, closes, rsi, ma50, ma200):
        price = closes[-1]
        if ma50 and ma200:
            if price > ma50 and ma50 > ma200 and rsi > 50:
                return "Bullish"
            if price < ma50 and ma50 < ma200 and rsi < 50:
                return "Bearish"
        if ma50:
            avg5 = np.mean(closes[-5:])
            if avg5 > ma50 * 1.005 and rsi > 52:
                return "Bullish"
            if avg5 < ma50 * 0.995 and rsi < 48:
                return "Bearish"
        return "Sideways"

    # ==============================
    # الأهداف (محسّنة)
    # ==============================
    def calculate_targets(self, price, support, resistance, trend):
        if trend == "Bullish":
            # صاعد: أهداف فوق السعر
            target1 = round(resistance, 8) if resistance > price else round(price * 1.03, 8)
            target2 = round(price * 1.06, 8)
            stop_loss = round(support * 0.995, 8)
            return target1, target2, stop_loss
        elif trend == "Bearish":
            # هابط: أهداف تحت السعر
            target1 = round(support, 8) if support < price else round(price * 0.97, 8)
            target2 = round(price * 0.94, 8)
            stop_loss = round(resistance * 1.005, 8)
            return target1, target2, stop_loss
        else:  # Sideways
            # عرضي: لا توجهة واضحة
            return round(resistance, 8), round(support, 8), round(support * 0.99, 8)

    # ==============================
    # الدايفرجنس
    # ==============================
    def detect_divergence(self, closes, rsi):
        if len(closes) < 20:
            return None
        rc = closes[-20:]
        ri = np.argmin(rc[-10:]) + 10
        pi = np.argmin(rc[:10])
        lower_low = rc[ri] < rc[pi]
        prev_rsi = self.calculate_rsi(closes[-30:-10], 14)
        if lower_low and rsi > prev_rsi + 5:
            return "bullish"
        rhi = np.argmax(rc[-10:]) + 10
        phi = np.argmax(rc[:10])
        higher_high = rc[rhi] > rc[phi]
        if higher_high and rsi < prev_rsi - 5:
            return "bearish"
        return None

    # ==============================
    # OB (Oversold/Overbought)
    # ==============================
    def detect_overbought_oversold(self, rsi):
        if rsi < 30:
            return "oversold"
        elif rsi > 70:
            return "overbought"
        return None

    # ==============================
    # النماذج الفنية
    # ==============================
    def detect_patterns(self, candles, volume_ratio):
        patterns = []
        closes = [c["close"] for c in candles[-30:]]
        highs  = [c["high"]  for c in candles[-30:]]
        lows   = [c["low"]   for c in candles[-30:]]
        vols   = [c["quote_volume"] for c in candles[-30:]]
        n = len(highs)
        
        if n < 20:
            return patterns

        recent_vol = np.mean(vols[-5:])
        avg_vol = np.mean(vols[:-5])
        vol_confirmation = recent_vol > avg_vol * 1.3

        # Head & Shoulders
        if n >= 20:
            ls = max(highs[:7])
            hd = max(highs[7:17])
            rs = max(highs[17:]) if n > 17 else highs[-1]
            if (hd > ls * 1.03 and hd > rs * 1.03 and 
                abs(ls - rs) / ls < 0.02 and closes[-1] < min(ls, rs) * 0.98):
                status = "✅ قوي" if vol_confirmation else "⚠️ ضعيف"
                patterns.append({
                    "name": "Head & Shoulders 📉",
                    "type": "reversal",
                    "sentiment": "bearish",
                    "breakout_confirmed": vol_confirmation,
                    "status": status
                })

        # Double Top / Bottom
        if n >= 20:
            t1, t2 = max(highs[:10]), max(highs[10:])
            if (abs(t1 - t2) / t1 < 0.015 and closes[-1] < min(t1, t2) * 0.985):
                status = "✅ قوي" if vol_confirmation else "⚠️ ضعيف"
                patterns.append({
                    "name": "Double Top 🔝",
                    "type": "reversal",
                    "sentiment": "bearish",
                    "breakout_confirmed": vol_confirmation,
                    "status": status
                })
            b1, b2 = min(lows[:10]), min(lows[10:])
            if (abs(b1 - b2) / b1 < 0.015 and closes[-1] > max(b1, b2) * 1.015):
                status = "✅ قوي" if vol_confirmation else "⚠️ ضعيف"
                patterns.append({
                    "name": "Double Bottom 🔻",
                    "type": "reversal",
                    "sentiment": "bullish",
                    "breakout_confirmed": vol_confirmation,
                    "status": status
                })

        # المثلثات
        rh, rl = highs[-15:], lows[-15:]
        if np.std(rh) / np.mean(rh) < 0.008 and np.polyfit(range(len(rl)), rl, 1)[0] > 0:
            status = "✅ قوي" if vol_confirmation else "⚠️ ضعيف"
            patterns.append({
                "name": "Ascending Triangle 📐",
                "type": "continuation",
                "sentiment": "bullish",
                "breakout_confirmed": vol_confirmation,
                "status": status
            })
        if np.std(rl) / np.mean(rl) < 0.008 and np.polyfit(range(len(rh)), rh, 1)[0] < 0:
            status = "✅ قوي" if vol_confirmation else "⚠️ ضعيف"
            patterns.append({
                "name": "Descending Triangle 📐",
                "type": "continuation",
                "sentiment": "bearish",
                "breakout_confirmed": vol_confirmation,
                "status": status
            })

        # قنوات
        r2 = np.corrcoef(range(len(closes)), closes)[0, 1] ** 2
        if r2 > 0.85:
            slope = np.polyfit(range(len(closes)), closes, 1)[0]
            status = "✅ قوي" if vol_confirmation else "⚠️ ضعيف"
            pattern_name = "Bullish Channel 📈" if slope > 0 else "Bearish Channel 📉"
            sentiment = "bullish" if slope > 0 else "bearish"
            patterns.append({
                "name": pattern_name,
                "type": "continuation",
                "sentiment": sentiment,
                "breakout_confirmed": vol_confirmation,
                "status": status
            })

        return patterns

    # ==============================
    # التحليل الكامل
    # ==============================
    async def analyze_symbol(self, symbol, timeframe, lookback, threshold, min_liquidity):
        try:
            candles = await self.get_klines(symbol, timeframe, limit=250)
            if len(candles) < 50:
                return None

            is_spike, ratio, liquidity_usd = self.detect_volume_spike(candles, lookback, threshold)
            if not is_spike or liquidity_usd < min_liquidity:
                return None

            closes = [c["close"] for c in candles]
            price  = closes[-1]

            rsi          = self.calculate_rsi(closes)
            macd_val, _, macd_cross = self.calculate_macd(closes)
            mas          = self.calculate_mas_with_crossovers(closes)
            trend        = self.detect_trend(closes, rsi, mas["ma50"], mas["ma200"])
            support, resistance = self.find_support_resistance(candles, price)
            divergence   = self.detect_divergence(closes, rsi)
            ob_os        = self.detect_overbought_oversold(rsi)
            patterns     = self.detect_patterns(candles, ratio)
            money_flow   = self.calculate_money_flow(candles)
            t1, t2, inv  = self.calculate_targets(price, support, resistance, trend)

            return {
                "alert": True,
                "symbol": symbol,
                "timeframe": timeframe,
                "price": price,
                "liquidity_usd": liquidity_usd,
                "volume_ratio": ratio,
                "trend": trend,
                "support": support,
                "resistance": resistance,
                "rsi": rsi,
                "rsi_condition": ob_os,
                "macd_value": round(macd_val, 8) if macd_val else 0,
                "macd_cross": macd_cross,
                "mas": mas,
                "divergence": divergence,
                "patterns": patterns,
                "money_flow": money_flow,
                "target1": t1,
                "target2": t2,
                "invalidation": inv,
            }
        except Exception as e:
            logger.debug(f"تخطي {symbol}/{timeframe}: {e}")
            return None
