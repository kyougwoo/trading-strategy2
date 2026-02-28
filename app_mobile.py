"""
╔══════════════════════════════════════════════════════════════════╗
║   월봉 종가 매매 전략  —  모바일 최적화 v2.0  (Streamlit)           ║
║   스마트폰 전용 UI  |  터치 최적화  |  홈화면 앱처럼 사용 가능         ║
╚══════════════════════════════════════════════════════════════════╝
실행:  streamlit run app_mobile.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import time, os, sys
from datetime import datetime, timedelta
from pathlib import Path

# ── 페이지 설정 ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="📈 월봉 전략",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════════
#  모바일 전용 CSS (완전 재설계)
# ══════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap');

/* ── 전역 초기화 ── */
*, *::before, *::after { box-sizing: border-box; }
html, body, [class*="css"] {
    font-family: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif !important;
    -webkit-tap-highlight-color: transparent;
}

/* ── 레이아웃 여백 최소화 ── */
.block-container {
    padding: 0 0.6rem 2rem !important;
    max-width: 480px !important;
    margin: 0 auto !important;
}
section[data-testid="stSidebar"] { display: none !important; }
header[data-testid="stHeader"]   { display: none !important; }
#MainMenu, footer                 { display: none !important; }

/* ── 상단 앱바 ── */
.appbar {
    position: sticky; top: 0; z-index: 999;
    background: linear-gradient(135deg, #0A1628 0%, #1a3a6e 100%);
    padding: 12px 16px 10px;
    margin: 0 -0.6rem 16px;
    display: flex; align-items: center; justify-content: space-between;
    box-shadow: 0 2px 16px rgba(0,0,0,.35);
}
.appbar-title { color:#fff; font-size:17px; font-weight:900; letter-spacing:-.3px; }
.appbar-sub   { color:rgba(255,255,255,.65); font-size:11px; margin-top:1px; }
.appbar-badge {
    background: #f0c040; color: #1a1a1a;
    font-size: 10px; font-weight: 800;
    padding: 2px 8px; border-radius: 20px;
    white-space: nowrap;
}

/* ── 바텀 네비게이션 ── */
.bottom-nav {
    position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
    width: 100%; max-width: 480px; z-index: 998;
    background: #fff;
    border-top: 1px solid #e8ecf0;
    display: flex; justify-content: space-around; align-items: stretch;
    box-shadow: 0 -4px 20px rgba(0,0,0,.10);
    padding-bottom: env(safe-area-inset-bottom, 0);
}
.nav-btn {
    flex: 1; display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    padding: 8px 4px 6px; gap: 3px;
    cursor: pointer; border: none; background: transparent;
    color: #999; font-size: 10px; font-weight: 600;
    text-decoration: none; transition: color .15s;
    -webkit-tap-highlight-color: transparent;
    min-height: 56px;
}
.nav-btn.active { color: #1a3a6e !important; }
.nav-btn .icon  { font-size: 22px; line-height: 1; }

/* ── 콘텐츠 하단 여백 (네비바 가림 방지) ── */
.content-wrap { padding-bottom: 80px; }

/* ── 섹션 헤더 ── */
.sec-header {
    display: flex; align-items: center; gap: 8px;
    padding: 14px 0 10px;
    border-bottom: 2px solid #edf0f5;
    margin-bottom: 12px;
}
.sec-header .icon { font-size: 20px; }
.sec-header .title {
    font-size: 16px; font-weight: 800;
    color: #0A1628; letter-spacing: -.3px;
}
.sec-header .count {
    margin-left: auto;
    background: #1a3a6e; color: #fff;
    font-size: 11px; font-weight: 700;
    padding: 2px 8px; border-radius: 12px;
}

/* ── 메인 버튼 (터치 최적화) ── */
.stButton > button {
    width: 100% !important;
    min-height: 52px !important;
    font-size: 15px !important; font-weight: 800 !important;
    border-radius: 14px !important; border: none !important;
    background: linear-gradient(135deg, #1a3a6e, #2E75B6) !important;
    color: #fff !important;
    box-shadow: 0 4px 14px rgba(46,117,182,.35) !important;
    margin: 4px 0 !important;
    transition: all .15s !important;
    -webkit-tap-highlight-color: transparent !important;
}
.stButton > button:active {
    transform: scale(0.97) !important;
    box-shadow: 0 2px 6px rgba(46,117,182,.25) !important;
}

/* 보조 버튼 */
.stButton > button[kind="secondary"] {
    background: #f0f4fa !important;
    color: #1a3a6e !important;
    box-shadow: none !important;
}

/* ── 신호 카드 ── */
.sig-card {
    border-radius: 16px; padding: 14px 16px;
    margin-bottom: 12px; position: relative;
    overflow: hidden;
}
.sig-card::before {
    content: ''; position: absolute;
    top: 0; left: 0; bottom: 0; width: 4px;
    border-radius: 4px 0 0 4px;
}
.sig-buy    { background: #f0faf4; }
.sig-buy::before    { background: #22c55e; }
.sig-sell   { background: #fff5f5; }
.sig-sell::before   { background: #ef4444; }
.sig-dolb   { background: #fffbeb; }
.sig-dolb::before   { background: #f59e0b; }
.sig-hold   { background: #f8faff; }
.sig-hold::before   { background: #3b82f6; }

.sig-tag {
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 11px; font-weight: 800;
    padding: 3px 10px; border-radius: 20px;
    margin-bottom: 6px;
}
.tag-buy  { background: #dcfce7; color: #15803d; }
.tag-sell { background: #fee2e2; color: #dc2626; }
.tag-dolb { background: #fef3c7; color: #b45309; }
.tag-hold { background: #dbeafe; color: #1d4ed8; }

.sig-name  { font-size: 16px; font-weight: 800; color: #111; margin-bottom: 4px; }
.sig-code  { font-size: 12px; color: #888; margin-left: 6px; }
.sig-stats { font-size: 13px; color: #444; line-height: 1.6; }
.sig-price { font-size: 20px; font-weight: 900; }
.sig-pct   { font-size: 14px; font-weight: 700; margin-left: 6px; }
.pct-up    { color: #ef4444; }
.pct-dn    { color: #3b82f6; }

/* ── 스크리닝 종목 카드 ── */
.stock-card {
    background: #fff; border-radius: 16px;
    padding: 14px 16px; margin-bottom: 10px;
    box-shadow: 0 1px 8px rgba(0,0,0,.07);
    border: 1px solid #f0f0f0;
    display: flex; align-items: center; gap: 12px;
}
.stock-rank {
    width: 28px; height: 28px; border-radius: 50%;
    background: #edf2ff; color: #1a3a6e;
    font-size: 12px; font-weight: 800;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
}
.stock-rank.buy { background: #dcfce7; color: #15803d; }
.stock-info { flex: 1; min-width: 0; }
.stock-nm   { font-size: 14px; font-weight: 800; color: #111; }
.stock-cd   { font-size: 11px; color: #999; margin-left: 4px; }
.stock-mkt  { font-size: 10px; background: #f0f4fa; color: #666; padding: 1px 6px; border-radius: 6px; display: inline-block; margin-top: 2px; }
.stock-right { text-align: right; flex-shrink: 0; }
.stock-price { font-size: 15px; font-weight: 800; color: #111; }
.stock-disp  { font-size: 12px; color: #22c55e; font-weight: 600; }

/* ── 판정 뱃지 ── */
.verdict {
    display: inline-flex; align-items: center;
    font-size: 11px; font-weight: 700;
    padding: 3px 9px; border-radius: 20px;
}
.v-buy  { background: #dcfce7; color: #15803d; }
.v-lack { background: #fef3c7; color: #b45309; }
.v-wide { background: #dbeafe; color: #1d4ed8; }
.v-out  { background: #fee2e2; color: #dc2626; }

/* ── 포트폴리오 카드 ── */
.pf-card {
    background: #fff; border-radius: 16px;
    padding: 16px; margin-bottom: 12px;
    box-shadow: 0 2px 12px rgba(0,0,0,.08);
    border: 1px solid #f0f0f0;
}
.pf-top    { display: flex; justify-content: space-between; align-items: flex-start; }
.pf-name   { font-size: 15px; font-weight: 800; color: #111; }
.pf-code   { font-size: 11px; color: #999; }
.pf-pct    { font-size: 22px; font-weight: 900; }
.pf-bar-bg { height: 4px; background: #f0f0f0; border-radius: 4px; margin: 10px 0 8px; }
.pf-bar    { height: 4px; border-radius: 4px; transition: width .5s; }
.pf-detail { display: flex; gap: 16px; }
.pf-dt     { font-size: 11px; color: #999; }
.pf-dv     { font-size: 12px; font-weight: 700; color: #333; }

/* ── 돌반지 패턴 카드 ── */
.db-card {
    background: #fff; border-radius: 16px;
    padding: 16px; margin-bottom: 12px;
    box-shadow: 0 2px 12px rgba(0,0,0,.08);
    border: 1px solid #f0f0f0;
}
.db-steps {
    display: flex; align-items: center;
    justify-content: space-between;
    margin-top: 12px; padding-top: 12px;
    border-top: 1px solid #f5f5f5;
}
.db-step {
    flex: 1; display: flex; flex-direction: column;
    align-items: center; gap: 4px;
}
.db-step-icon { font-size: 24px; }
.db-step-lbl  { font-size: 10px; color: #999; font-weight: 600; }
.db-arrow { color: #ddd; font-size: 18px; padding: 0 4px; }
.db-badge {
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 12px; font-weight: 800;
    padding: 4px 12px; border-radius: 20px;
}
.db-done   { background: #fef3c7; color: #b45309; }
.db-wait   { background: #dbeafe; color: #1d4ed8; }
.db-check  { background: #f3f4f6; color: #6b7280; }
.db-none   { background: #f3f4f6; color: #9ca3af; }

/* ── 요약 스탯 그리드 ── */
.stat-grid {
    display: grid; grid-template-columns: repeat(3, 1fr);
    gap: 8px; margin-bottom: 16px;
}
.stat-box {
    background: #fff; border-radius: 14px;
    padding: 12px 8px; text-align: center;
    box-shadow: 0 1px 6px rgba(0,0,0,.07);
    border: 1px solid #f0f0f0;
}
.stat-label { font-size: 10px; color: #999; margin-bottom: 4px; font-weight: 600; }
.stat-value { font-size: 20px; font-weight: 900; color: #0A1628; }
.stat-unit  { font-size: 10px; color: #999; margin-left: 2px; }

/* ── 총계 카드 ── */
.total-card {
    background: linear-gradient(135deg, #0A1628, #1a3a6e);
    border-radius: 20px; padding: 20px;
    margin-bottom: 16px; color: #fff;
}
.total-label { font-size: 12px; opacity: .7; margin-bottom: 4px; }
.total-value { font-size: 28px; font-weight: 900; }
.total-sub   { font-size: 13px; opacity: .8; margin-top: 2px; }
.total-grid  { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 14px; }
.total-item  { background: rgba(255,255,255,.1); border-radius: 12px; padding: 10px 12px; }
.total-it-l  { font-size: 11px; opacity: .7; }
.total-it-v  { font-size: 14px; font-weight: 800; margin-top: 2px; }

/* ── 전략 요약 카드 ── */
.strat-card {
    background: #fff; border-radius: 16px;
    padding: 16px; margin-bottom: 10px;
    box-shadow: 0 1px 8px rgba(0,0,0,.07);
    border: 1px solid #f0f4fb;
}
.strat-row  { display: flex; align-items: flex-start; gap: 10px; margin-bottom: 8px; }
.strat-row:last-child { margin-bottom: 0; }
.strat-icon { font-size: 18px; flex-shrink: 0; margin-top: 1px; }
.strat-text { font-size: 13px; color: #333; line-height: 1.6; }
.strat-bold { font-weight: 800; color: #0A1628; }

/* ── 설정 리스트 ── */
.setting-item {
    background: #fff; border-radius: 14px;
    padding: 14px 16px; margin-bottom: 8px;
    display: flex; align-items: center; gap: 12px;
    box-shadow: 0 1px 6px rgba(0,0,0,.06);
    border: 1px solid #f0f0f0;
}
.setting-icon { font-size: 22px; width: 40px; text-align: center; }
.setting-info { flex: 1; }
.setting-title { font-size: 14px; font-weight: 700; color: #111; }
.setting-desc  { font-size: 12px; color: #999; margin-top: 2px; }

/* ── 입력 필드 ── */
.stTextInput input, .stNumberInput input {
    height: 48px !important;
    font-size: 15px !important;
    border-radius: 12px !important;
    border: 1.5px solid #e0e4ea !important;
    padding: 0 14px !important;
    background: #f8faff !important;
}
.stTextInput input:focus, .stNumberInput input:focus {
    border-color: #2E75B6 !important;
    background: #fff !important;
    box-shadow: 0 0 0 3px rgba(46,117,182,.12) !important;
}

/* ── 슬라이더 ── */
.stSlider > div > div > div { background: #2E75B6 !important; }

/* ── 탭 (숨김 — 네비게이션으로 대체) ── */
.stTabs [data-baseweb="tab-list"] { display: none !important; }
.stTabs [data-baseweb="tab-panel"] { padding: 0 !important; }

/* ── 익스팬더 ── */
.streamlit-expanderHeader {
    font-size: 14px !important; font-weight: 700 !important;
    background: #f8faff !important;
    border-radius: 12px !important;
}

/* ── 알림 박스 ── */
.stSuccess, .stWarning, .stError, .stInfo {
    border-radius: 14px !important;
    font-size: 14px !important;
}

/* ── 스피너 ── */
.stSpinner > div { border-top-color: #2E75B6 !important; }

/* ── 프로그레스 바 ── */
.stProgress > div > div > div { background: #2E75B6 !important; }

/* ── 데이터프레임 ── */
.stDataFrame { font-size: 12px !important; }

/* ── 메트릭 ── */
[data-testid="stMetricValue"] { font-size: 22px !important; font-weight: 900 !important; }
[data-testid="stMetricLabel"] { font-size: 12px !important; }

/* ── 캡션 ── */
.stCaption { font-size: 12px !important; color: #999 !important; }

/* ── select box ── */
.stSelectbox select {
    height: 48px !important;
    font-size: 14px !important;
    border-radius: 12px !important;
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ★ 사용자 설정 (여기만 수정)
# ══════════════════════════════════════════════════════════════════════
DEFAULT_PORTFOLIO = [
    # {"종목코드": "005930", "매수가": 70000,  "수량": 100},
    # {"종목코드": "000660", "매수가": 130000, "수량": 50},
]
DEFAULT_DOLBANJI = [
    # "005930", "000660",
]
KAKAO_TOKEN  = ""   # 카카오 액세스 토큰
EMAIL_SENDER = ""   # Gmail 주소
EMAIL_PW     = ""   # Gmail 앱 비밀번호
EMAIL_TO     = ""   # 받는 이메일


# ══════════════════════════════════════════════════════════════════════
#  KOSPI200 / KOSDAQ150 폴백 종목 리스트 (API 실패 시 사용)
# ══════════════════════════════════════════════════════════════════════
FALLBACK_KOSPI200 = [
    '005930','000660','005380','035420','005490','051910','006400',
    '207940','373220','003550','096770','017670','034730','105560',
    '055550','000270','066570','009540','032830','012330','011200',
    '010130','316140','024110','003490','028260','003670','018880',
    '259960','036570','323410','000100','011790','030200','015760',
    '086280','078930','000810','011170','010950','009830','090430',
    '042660','003600','034020','021240','049770','006800','004020',
    '047050','009420','033780','002790','161390','006360','086790',
    '010140','001040','000720','004170','180640','024830','014680',
    '007070','003010','025840','005940','010620','032640','068270',
    '012750','002380','007575','000240','011070','002550','139480',
    '097950','001680','002240','071050','251270','018260','009150',
    '004490','029780','000157','001800','001045','004990','010060',
    '000880','069960','030000','002420','008770','001270','007310',
]
FALLBACK_KOSDAQ150 = [
    '086520','196170','247540','035900','263750','041510','145020',
    '068760','091990','214150','095340','112040','039030','064760',
    '122870','083790','357780','251970','263720','036830','293490',
    '096530','131030','218410','107640','137310','089890','161570',
    '319400','039440','241560','950130','039200','091620','226340',
    '032940','237690','078600','060280','065500','030520','145210',
    '038110','065060','054620','033290','042000','016360','041920',
    '036000','263860','119860','048870','214420','054040','087030',
    '228760','302920','950200','308080','356860','066970','067630',
]


# ══════════════════════════════════════════════════════════════════════
#  데이터 수집 함수 (캐싱)
# ══════════════════════════════════════════════════════════════════════
def _trading_day():
    t = datetime.today()
    for _ in range(7):
        if t.weekday() < 5:
            return t.strftime("%Y%m%d")
        t -= timedelta(days=1)
    return t.strftime("%Y%m%d")

@st.cache_data(ttl=300)
def cached_ohlcv(ticker, days=350):
    try:
        from pykrx import stock
        end   = _trading_day()
        start = (datetime.today()-timedelta(days=days+70)).strftime("%Y%m%d")
        df = stock.get_market_ohlcv_by_date(start, end, ticker)
        return df if df is not None and not df.empty else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def cached_monthly(ticker, months=36):
    try:
        from pykrx import stock
        end   = _trading_day()
        start = (datetime.today()-timedelta(days=months*31+60)).strftime("%Y%m%d")
        df = stock.get_market_ohlcv_by_date(start, end, ticker, freq='m')
        return df if df is not None and not df.empty else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def cached_k200():
    try:
        from pykrx import stock
        r = stock.get_index_portfolio_deposit_file("1028")
        if r and len(r) > 10: return r
    except Exception: pass
    return FALLBACK_KOSPI200

@st.cache_data(ttl=3600)
def cached_kq150():
    try:
        from pykrx import stock
        r = stock.get_index_portfolio_deposit_file("2203")
        if r and len(r) > 10: return r
    except Exception: pass
    return FALLBACK_KOSDAQ150

@st.cache_data(ttl=3600)
def cached_name(ticker):
    try:
        from pykrx import stock
        n = stock.get_market_ticker_name(ticker)
        return n if n else ticker
    except Exception:
        return ticker


# ══════════════════════════════════════════════════════════════════════
#  분석 로직
# ══════════════════════════════════════════════════════════════════════
MA        = 201
DISP_LIM  = 10.0
VOL_MIN   = 300.0
VOL_PERIOD= 30

def calc_screen(ticker, name, market):
    df = cached_ohlcv(ticker)
    if df is None or len(df) < MA:
        return None
    closes  = df["종가"]
    volumes = df["거래량"]
    ma201   = closes.rolling(MA).mean().iloc[-1]
    cur     = closes.iloc[-1]
    disp    = (cur - ma201) / ma201 * 100
    avg_vol = volumes.rolling(VOL_PERIOD).mean().iloc[-1]
    vol_rt  = volumes.iloc[-1] / avg_vol * 100 if avg_vol > 0 else 0
    c1 = cur >= ma201
    c2 = 0 <= disp <= DISP_LIM
    c3 = vol_rt >= VOL_MIN
    if   c1 and c2 and c3: verdict = "✅ 매수후보"
    elif c1 and c2:         verdict = "🔶 거래량부족"
    elif c1:                verdict = "🔷 이격과다"
    else:                   verdict = "❌ 이탈"
    return {"종목코드":ticker,"종목명":name,"시장":market,
            "현재가":int(cur),"201일선":int(ma201),
            "이격도":round(disp,2),"거래량비율":round(vol_rt,1),
            "판정":verdict}

def calc_portfolio_item(h):
    tk  = h["종목코드"]; buy = h["매수가"]; qty = h["수량"]
    nm  = h.get("종목명", cached_name(tk))
    df  = cached_ohlcv(tk, days=350)   # 201일선 계산에 충분한 기간 확보
    if df is None or len(df) < MA: return None
    ma_series = df["종가"].rolling(MA).mean()
    ma_val    = ma_series.iloc[-1]
    if pd.isna(ma_val): return None     # NaN 방어
    cur   = int(df["종가"].iloc[-1])
    ma201 = int(ma_val)
    pnl   = (cur - buy) * qty
    pct   = (cur - buy) / buy * 100
    return {"종목코드":tk,"종목명":nm,
            "매수가":buy,"현재가":cur,"수량":qty,
            "매수금액":buy*qty,"평가금액":cur*qty,
            "평가손익":pnl,"수익률":round(pct,2),
            "201일선":ma201,
            "판정":"📈 보유" if cur >= ma201 else "🔴 매도"}

def calc_dolbanji(ticker):
    name = cached_name(ticker)
    mdf  = cached_monthly(ticker, months=36)
    if mdf is None or len(mdf) < 26:
        return {"종목코드":ticker,"종목명":name,
                "1단계":"❌","2단계":"❌","3단계":"❌","종합":"데이터부족"}
    mdf = mdf.rename(columns={"시가":"o","고가":"h","저가":"l","종가":"c","거래량":"v"})
    mdf["ma24"]  = mdf["c"].rolling(24).mean()
    mdf["vma30"] = mdf["v"].rolling(30).mean()
    s1=s2=s3=False
    for i in range(-3,0):
        try:
            r=mdf.iloc[i]; p=mdf.iloc[i-1]
            if pd.notna(r["ma24"]) and p["c"]<p["ma24"] and r["c"]>r["ma24"]:
                if r["vma30"]>0 and r["v"]/r["vma30"]*100>=300:
                    s1=True; break
        except: pass
    lows = mdf["l"].iloc[-6:].values
    if len(lows) >= 4:
        ll=[(i,lows[i]) for i in range(1,len(lows)-1)
            if lows[i]<lows[i-1] and lows[i]<lows[i+1]]
        if len(ll) >= 2:
            l1,l2 = ll[-2],ll[-1]
            if l2[1] > l1[1]:
                v1=mdf["v"].iloc[-6+l1[0]]; v2=mdf["v"].iloc[-6+l2[0]]
                vr = v2/v1*100 if v1>0 else 0
                if 70 <= vr <= 200: s2=True
    ddf = cached_ohlcv(ticker, days=30)
    if ddf is not None and len(ddf) >= 10:
        ddf["ma10"] = ddf["종가"].rolling(10).mean()
        lat = ddf.iloc[-1]
        if pd.notna(lat["ma10"]) and lat["종가"] > lat["ma10"]: s3=True
    if   s1 and s2 and s3: verdict="🏆 완성"
    elif s1 and s2:         verdict="🔶 반등대기"
    elif s1:                verdict="🔷 지지확인중"
    else:                   verdict="⬜ 미충족"
    return {"종목코드":ticker,"종목명":name,
            "1단계":"✅" if s1 else "❌",
            "2단계":"✅" if s2 else "❌",
            "3단계":"✅" if s3 else "❌",
            "종합":verdict}

def get_monthly_chart_data(ticker):
    df = cached_monthly(ticker, months=24)
    if df is None or len(df) < 2: return None
    df = df.rename(columns={"시가":"o","고가":"h","저가":"l","종가":"c","거래량":"v"})
    df["ma12"] = df["c"].rolling(12).mean()
    return df


# ══════════════════════════════════════════════════════════════════════
#  알림 발송
# ══════════════════════════════════════════════════════════════════════
def send_kakao(text):
    import requests, json as _j
    if not KAKAO_TOKEN: return False, "토큰 없음"
    try:
        r = requests.post(
            "https://kapi.kakao.com/v2/api/talk/memo/default/send",
            headers={"Authorization":f"Bearer {KAKAO_TOKEN}",
                     "Content-Type":"application/x-www-form-urlencoded"},
            data={"template_object":_j.dumps({
                "object_type":"text","text":text,
                "link":{"web_url":"","mobile_web_url":""}})},
            timeout=10)
        return r.status_code==200, r.text[:60]
    except Exception as e:
        return False, str(e)

def send_email_simple(subject, body):
    import smtplib
    from email.mime.text import MIMEText
    if not EMAIL_SENDER or not EMAIL_PW: return False, "계정 없음"
    try:
        msg = MIMEText(body, "html", "utf-8")
        msg["Subject"] = subject
        msg["From"]    = EMAIL_SENDER
        msg["To"]      = EMAIL_TO or EMAIL_SENDER
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
            s.login(EMAIL_SENDER, EMAIL_PW)
            s.sendmail(EMAIL_SENDER, EMAIL_TO or EMAIL_SENDER, msg.as_bytes())
        return True, "성공"
    except Exception as e:
        return False, str(e)


# ══════════════════════════════════════════════════════════════════════
#  세션 상태 초기화
# ══════════════════════════════════════════════════════════════════════
_defaults = {
    "page":         "home",
    "portfolio":    list(DEFAULT_PORTFOLIO),
    "dolbanji_list":list(DEFAULT_DOLBANJI),
    "screen_df":    None,
    "screen_cnt":   30,
    "pf_df":        None,
    "db_list":      [],
    "last_run":     None,
    "signals":      [],
    "kakao_token":  KAKAO_TOKEN,
    "email_sender": EMAIL_SENDER,
    "email_pw":     EMAIL_PW,
    "email_to":     EMAIL_TO,
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ══════════════════════════════════════════════════════════════════════
#  헬퍼 — 페이지 전환
# ══════════════════════════════════════════════════════════════════════
def go(page):
    st.session_state.page = page
    st.rerun()


# ══════════════════════════════════════════════════════════════════════
#  상단 앱바
# ══════════════════════════════════════════════════════════════════════
page_titles = {
    "home":    ("홈 대시보드",  "코스피200·코스닥150 추세 추종"),
    "screen":  ("종목 스크리닝", "201일선 · 이격도 · 거래량 3조건"),
    "portfolio":("포트폴리오",  "보유 종목 실시간 손익"),
    "dolbanji":("돌반지 패턴",  "돌파 → 지지 → 반등 3단계"),
    "settings":("설정",        "알림 · 앱 정보"),
}
pg = st.session_state.page
title, subtitle = page_titles.get(pg, ("월봉 전략",""))

sig_cnt = len(st.session_state.signals)
badge_html = (f'<span class="appbar-badge">🔔 {sig_cnt}</span>' if sig_cnt > 0 else "")

now_str = datetime.now().strftime("%m.%d %H:%M")
st.markdown(f"""
<div class="appbar">
  <div>
    <div class="appbar-title">📈 {title}</div>
    <div class="appbar-sub">{subtitle} &nbsp;·&nbsp; {now_str}</div>
  </div>
  {badge_html}
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  탭 컨테이너 (5페이지)
# ══════════════════════════════════════════════════════════════════════
tab_home, tab_screen, tab_pf, tab_db, tab_set = st.tabs([
    "home","screen","portfolio","dolbanji","settings"
])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  PAGE 1 — 홈 대시보드
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_home:
  st.markdown('<div class="content-wrap">', unsafe_allow_html=True)

  # ── 전략 요약 ────────────────────────────────────────────────────────
  st.markdown("""
  <div class="strat-card">
    <div class="strat-row">
      <span class="strat-icon">🟢</span>
      <span class="strat-text">
        <span class="strat-bold">매수</span>: 종가 ≥ 201일선 &amp; 이격도 ≤ 10% &amp; 거래량 ≥ 300%
      </span>
    </div>
    <div class="strat-row">
      <span class="strat-icon">🔴</span>
      <span class="strat-text">
        <span class="strat-bold">매도</span>: 월봉 종가가 201일선 하향 이탈 시 즉시 전량 매도
      </span>
    </div>
    <div class="strat-row">
      <span class="strat-icon">📅</span>
      <span class="strat-text">
        <span class="strat-bold">매매 시점</span>: 매월 말일 종가 기준 신호 확인
      </span>
    </div>
  </div>
  """, unsafe_allow_html=True)

  # ── 현황 스탯 ────────────────────────────────────────────────────────
  n_pf  = len(st.session_state.portfolio)
  n_db  = len(st.session_state.dolbanji_list)
  n_sig = len(st.session_state.signals)
  n_sc  = len(st.session_state.screen_df) if st.session_state.screen_df is not None else 0

  buy_cnt = 0
  if st.session_state.screen_df is not None:
      buy_cnt = len(st.session_state.screen_df[st.session_state.screen_df["판정"]=="✅ 매수후보"])

  st.markdown(f"""
  <div class="stat-grid">
    <div class="stat-box">
      <div class="stat-label">신호 발생</div>
      <div class="stat-value" style="color:{'#ef4444' if n_sig>0 else '#0A1628'}">{n_sig}<span class="stat-unit">건</span></div>
    </div>
    <div class="stat-box">
      <div class="stat-label">매수 후보</div>
      <div class="stat-value" style="color:{'#22c55e' if buy_cnt>0 else '#0A1628'}">{buy_cnt}<span class="stat-unit">종목</span></div>
    </div>
    <div class="stat-box">
      <div class="stat-label">포트폴리오</div>
      <div class="stat-value">{n_pf}<span class="stat-unit">종목</span></div>
    </div>
  </div>
  """, unsafe_allow_html=True)

  # ── 전체 분석 실행 버튼 ──────────────────────────────────────────────
  if st.session_state.last_run:
      st.caption(f"🕐 마지막 분석: {st.session_state.last_run}")

  if st.button("🔄 전체 분석 실행", key="run_all"):
      signals = []
      progress = st.progress(0, "분석 시작...")

      progress.progress(15, "💼 포트폴리오 분석 중...")
      pf_rows = []
      for h in st.session_state.portfolio:
          r = calc_portfolio_item(h)
          if r:
              pf_rows.append(r)
              if r["판정"] == "🔴 매도":
                  signals.append({"type":"PORT_SELL","name":r["종목명"],
                                  "ticker":r["종목코드"],"price":r["현재가"],
                                  "pnl":r["수익률"]})
      st.session_state.pf_df = pd.DataFrame(pf_rows) if pf_rows else None

      progress.progress(45, "📋 스크리닝 중... (30초~1분 소요)")
      k200=cached_k200(); kq150=cached_kq150()
      n60=18; n40=12
      tms = [(tk,cached_name(tk),"코스피200") for tk in k200[:n60]]
      tms += [(tk,cached_name(tk),"코스닥150") for tk in kq150[:n40]]
      sc_rows=[]
      for tk,nm,mkt in tms:
          r = calc_screen(tk,nm,mkt)
          if r:
              sc_rows.append(r)
              if r["판정"]=="✅ 매수후보":
                  signals.append({"type":"BUY","name":nm,"ticker":tk,
                                  "price":r["현재가"],"disp":r["이격도"],
                                  "vol":r["거래량비율"]})
          time.sleep(0.03)
      st.session_state.screen_df = pd.DataFrame(sc_rows) if sc_rows else None

      progress.progress(80, "🔎 돌반지 패턴 분석 중...")
      db_rows=[]
      for tk in st.session_state.dolbanji_list:
          r = calc_dolbanji(tk)
          db_rows.append(r)
          if r["종합"]=="🏆 완성":
              signals.append({"type":"DOLBANJI","name":r["종목명"],"ticker":tk})
          time.sleep(0.03)
      st.session_state.db_list = db_rows

      st.session_state.signals  = signals
      st.session_state.last_run = datetime.now().strftime("%Y-%m-%d %H:%M")
      progress.progress(100, "✅ 완료!")
      time.sleep(0.4); progress.empty()
      st.rerun()

  # ── 발생 신호 카드 ───────────────────────────────────────────────────
  if st.session_state.signals:
      st.markdown(f"""
      <div class="sec-header">
        <span class="icon">🔔</span>
        <span class="title">발생 신호</span>
        <span class="count">{len(st.session_state.signals)}건</span>
      </div>""", unsafe_allow_html=True)

      for s in st.session_state.signals:
          t = s["type"]
          if t == "BUY":
              pct_bar = min(s['disp']/10*100, 100)
              st.markdown(f"""
              <div class="sig-card sig-buy">
                <span class="sig-tag tag-buy">🟢 매수후보</span>
                <div class="sig-name">{s['name']}<span class="sig-code">{s['ticker']}</span></div>
                <div class="sig-stats">
                  현재가 <b>{s['price']:,}원</b> &nbsp;·&nbsp;
                  이격도 <b style="color:#22c55e">{s['disp']:.1f}%</b> &nbsp;·&nbsp;
                  거래량비율 <b style="color:#22c55e">{s['vol']:.0f}%</b>
                </div>
              </div>""", unsafe_allow_html=True)
          elif t == "PORT_SELL":
              color = "#ef4444" if s['pnl']<0 else "#22c55e"
              st.markdown(f"""
              <div class="sig-card sig-sell">
                <span class="sig-tag tag-sell">🚨 즉시매도</span>
                <div class="sig-name">{s['name']}<span class="sig-code">{s['ticker']}</span></div>
                <div class="sig-stats">
                  현재가 <b>{s['price']:,}원</b> &nbsp;·&nbsp;
                  수익률 <b style="color:{color}">{s['pnl']:+.1f}%</b>
                </div>
              </div>""", unsafe_allow_html=True)
          elif t == "DOLBANJI":
              st.markdown(f"""
              <div class="sig-card sig-dolb">
                <span class="sig-tag tag-dolb">🏆 돌반지 완성</span>
                <div class="sig-name">{s['name']}<span class="sig-code">{s['ticker']}</span></div>
                <div class="sig-stats">3단계 패턴 완성 → 매수 진입 검토</div>
              </div>""", unsafe_allow_html=True)

      # 알림 발송
      c1, c2 = st.columns(2)
      with c1:
          if st.button("📱 카카오 발송", key="kakao_h"):
              lines=[]
              for s in st.session_state.signals:
                  if   s["type"]=="BUY":       lines.append(f"🟢 매수후보\n{s['name']} {s['price']:,}원")
                  elif s["type"]=="PORT_SELL":  lines.append(f"🚨 즉시매도\n{s['name']} {s['pnl']:+.1f}%")
                  elif s["type"]=="DOLBANJI":   lines.append(f"🏆 돌반지\n{s['name']}")
              msg = f"📈 월봉 전략 알림\n{datetime.now().strftime('%m/%d %H:%M')}\n{'─'*18}\n" + "\n\n".join(lines)
              ok, info = send_kakao(msg)
              st.success("✅ 발송!" if ok else f"❌ {info}")
      with c2:
          if st.button("📧 이메일 발송", key="email_h"):
              rows="".join(f"<tr><td>{s['type']}</td><td>{s['name']}</td><td>{s.get('price','-')}</td></tr>"
                           for s in st.session_state.signals)
              html=f"<h2>월봉 전략 신호</h2><table border=1>{rows}</table>"
              ok, info = send_email_simple(f"[월봉전략] 신호 {len(st.session_state.signals)}건", html)
              st.success("✅ 발송!" if ok else f"❌ {info}")

  else:
      if not st.session_state.last_run:
          st.markdown("""
          <div class="sig-card sig-hold" style="text-align:center;padding:28px 16px">
            <div style="font-size:40px;margin-bottom:12px">🔍</div>
            <div style="font-size:15px;font-weight:700;color:#333">전체 분석을 실행해 주세요</div>
            <div style="font-size:13px;color:#999;margin-top:6px">위 버튼을 누르면 자동으로 분석합니다</div>
          </div>""", unsafe_allow_html=True)
      else:
          st.markdown("""
          <div class="sig-card sig-hold" style="text-align:center;padding:20px">
            <div style="font-size:32px;margin-bottom:8px">✅</div>
            <div style="font-size:14px;font-weight:700;color:#333">현재 발생한 신호 없음</div>
          </div>""", unsafe_allow_html=True)

  st.markdown('</div>', unsafe_allow_html=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  PAGE 2 — 종목 스크리닝
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_screen:
  st.markdown('<div class="content-wrap">', unsafe_allow_html=True)

  cnt = st.slider("분석 종목 수", 10, 100, 30, 10,
                  help="많을수록 정확하지만 시간이 더 걸립니다")

  if st.button("🔍 스크리닝 실행", key="run_sc"):
      k200=cached_k200(); kq150=cached_kq150()
      n60=int(cnt*0.6); n40=cnt-n60
      tms  = [(tk,cached_name(tk),"코스피200") for tk in k200[:n60]]
      tms += [(tk,cached_name(tk),"코스닥150") for tk in kq150[:n40]]
      prog=st.progress(0,"데이터 수집 중...")
      rows=[]
      for i,(tk,nm,mkt) in enumerate(tms):
          r=calc_screen(tk,nm,mkt)
          if r: rows.append(r)
          prog.progress(int((i+1)/len(tms)*100), f"[{i+1}/{len(tms)}] {nm}")
          time.sleep(0.03)
      prog.empty()
      st.session_state.screen_df = pd.DataFrame(rows) if rows else None
      st.rerun()

  df = st.session_state.screen_df
  if df is not None and not df.empty:
      buy_df  = df[df["판정"]=="✅ 매수후보"]
      lack_df = df[df["판정"]=="🔶 거래량부족"]
      wide_df = df[df["판정"]=="🔷 이격과다"]
      out_df  = df[df["판정"]=="❌ 이탈"]

      # 스탯 그리드
      st.markdown(f"""
      <div class="stat-grid">
        <div class="stat-box">
          <div class="stat-label">✅ 매수후보</div>
          <div class="stat-value" style="color:#22c55e">{len(buy_df)}<span class="stat-unit">종</span></div>
        </div>
        <div class="stat-box">
          <div class="stat-label">🔶 거래량부족</div>
          <div class="stat-value" style="color:#f59e0b">{len(lack_df)}<span class="stat-unit">종</span></div>
        </div>
        <div class="stat-box">
          <div class="stat-label">❌ 이탈</div>
          <div class="stat-value" style="color:#ef4444">{len(out_df)}<span class="stat-unit">종</span></div>
        </div>
      </div>""", unsafe_allow_html=True)

      # 판정별 필터 버튼
      filter_opts = ["전체","✅ 매수후보","🔶 거래량부족","🔷 이격과다","❌ 이탈"]
      filt = st.selectbox("필터", filter_opts, label_visibility="collapsed")
      show_df = df if filt=="전체" else df[df["판정"]==filt]

      # 종목 카드 목록
      st.markdown(f"""
      <div class="sec-header">
        <span class="icon">📋</span>
        <span class="title">스크리닝 결과</span>
        <span class="count">{len(show_df)}종목</span>
      </div>""", unsafe_allow_html=True)

      verdict_cls = {"✅ 매수후보":"v-buy","🔶 거래량부족":"v-lack",
                     "🔷 이격과다":"v-wide","❌ 이탈":"v-out"}

      for i, (_, row) in enumerate(show_df.iterrows(), 1):
          is_buy  = row['판정']=="✅ 매수후보"
          vc      = verdict_cls.get(row['판정'], "v-out")
          d_color = "#22c55e" if row['이격도']<=5 else ("#f59e0b" if row['이격도']<=10 else "#ef4444")
          st.markdown(f"""
          <div class="stock-card">
            <div class="stock-rank {'buy' if is_buy else ''}">{i}</div>
            <div class="stock-info">
              <div>
                <span class="stock-nm">{row['종목명']}</span>
                <span class="stock-cd">{row['종목코드']}</span>
              </div>
              <span class="stock-mkt">{row['시장']}</span>
              <div style="margin-top:6px">
                <span class="verdict {vc}">{row['판정']}</span>
              </div>
            </div>
            <div class="stock-right">
              <div class="stock-price">{row['현재가']:,}원</div>
              <div class="stock-disp" style="color:{d_color}">이격 {row['이격도']:+.1f}%</div>
              <div style="font-size:11px;color:#999">거래량 {row['거래량비율']:.0f}%</div>
            </div>
          </div>""", unsafe_allow_html=True)
  else:
      st.markdown("""
      <div class="sig-card sig-hold" style="text-align:center;padding:32px 16px">
        <div style="font-size:40px;margin-bottom:12px">📋</div>
        <div style="font-size:15px;font-weight:700;color:#333">스크리닝을 실행해 주세요</div>
        <div style="font-size:13px;color:#999;margin-top:6px">종목 수 선택 후 버튼을 누르세요</div>
      </div>""", unsafe_allow_html=True)

  st.markdown('</div>', unsafe_allow_html=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  PAGE 3 — 포트폴리오
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_pf:
  st.markdown('<div class="content-wrap">', unsafe_allow_html=True)

  # ── 종목 추가 폼 ───────────────────────────────────────────────────
  with st.expander("➕ 보유 종목 추가"):
      with st.form("add_pf", clear_on_submit=True):
          c1, c2 = st.columns(2)
          tk_in  = c1.text_input("종목코드", placeholder="예) 005930")
          buy_in = c2.number_input("매수가(원)", min_value=1, value=50000, step=100)
          qty_in = st.number_input("수량(주)", min_value=1, value=10, step=1)
          if st.form_submit_button("✅ 추가"):
              if tk_in:
                  nm = cached_name(tk_in.strip())
                  st.session_state.portfolio.append({
                      "종목코드":tk_in.strip(),"종목명":nm,
                      "매수가":buy_in,"수량":qty_in})
                  st.success(f"✅ {nm} 추가됨")
                  st.rerun()

  if st.button("🔄 실시간 갱신", key="ref_pf"):
      if not st.session_state.portfolio:
          st.warning("먼저 종목을 추가해 주세요.")
      else:
          prog=st.progress(0)
          rows=[]
          for i,h in enumerate(st.session_state.portfolio):
              r=calc_portfolio_item(h)
              if r: rows.append(r)
              prog.progress(int((i+1)/len(st.session_state.portfolio)*100))
              time.sleep(0.05)
          prog.empty()
          st.session_state.pf_df = pd.DataFrame(rows) if rows else None
          st.rerun()

  df = st.session_state.pf_df
  if df is not None and not df.empty:
      tb = df["매수금액"].sum()
      te = df["평가금액"].sum()
      tp = te - tb
      tc = tp / tb * 100 if tb > 0 else 0

      # 총계 카드
      pnl_color = "#4ade80" if tp >= 0 else "#f87171"
      sign      = "+" if tp >= 0 else ""
      st.markdown(f"""
      <div class="total-card">
        <div class="total-label">총 평가손익</div>
        <div class="total-value" style="color:{pnl_color}">{sign}{tp:,.0f}원</div>
        <div class="total-sub">{sign}{tc:.2f}% &nbsp;·&nbsp; {len(df)}종목</div>
        <div class="total-grid">
          <div class="total-item">
            <div class="total-it-l">총 투자금</div>
            <div class="total-it-v">{tb:,.0f}원</div>
          </div>
          <div class="total-item">
            <div class="total-it-l">총 평가금</div>
            <div class="total-it-v">{te:,.0f}원</div>
          </div>
        </div>
      </div>""", unsafe_allow_html=True)

      # 종목별 카드
      for _, row in df.iterrows():
          pct    = row["수익률"]
          is_buy = row["판정"] == "📈 보유"
          pcolor = "#ef4444" if pct >= 0 else "#3b82f6"   # 한국식: 상승=빨강
          sign   = "+" if pct >= 0 else ""
          bar_w  = min(abs(pct)/20*100, 100)
          bar_c  = "#ef4444" if pct >= 0 else "#3b82f6"
          ma_ok  = "✅" if is_buy else "🔴"
          st.markdown(f"""
          <div class="pf-card">
            <div class="pf-top">
              <div>
                <div class="pf-name">{row['종목명']}</div>
                <div class="pf-code">{row['종목코드']} &nbsp;·&nbsp; {row['수량']}주</div>
              </div>
              <div style="text-align:right">
                <div class="pf-pct" style="color:{pcolor}">{sign}{pct:.1f}%</div>
                <div style="font-size:11px;color:#999">{row['판정']}</div>
              </div>
            </div>
            <div class="pf-bar-bg">
              <div class="pf-bar" style="width:{bar_w}%;background:{bar_c}"></div>
            </div>
            <div class="pf-detail">
              <div>
                <div class="pf-dt">매수가</div>
                <div class="pf-dv">{row['매수가']:,}원</div>
              </div>
              <div>
                <div class="pf-dt">현재가</div>
                <div class="pf-dv">{row['현재가']:,}원</div>
              </div>
              <div>
                <div class="pf-dt">201일선</div>
                <div class="pf-dv">{row['201일선']:,}원 {ma_ok}</div>
              </div>
              <div>
                <div class="pf-dt">평가손익</div>
                <div class="pf-dv" style="color:{pcolor}">{sign}{row['평가손익']:,.0f}원</div>
              </div>
            </div>
          </div>""", unsafe_allow_html=True)

      # 즉시 매도 경고
      sell_list = df[df["판정"]=="🔴 매도"]
      if not sell_list.empty:
          names = ", ".join(sell_list["종목명"].tolist())
          st.error(f"🚨 201일선 이탈 — 즉시 매도 필요: {names}")

      # 수익률 차트
      try:
          import plotly.express as px
          fig = px.bar(df, x="종목명", y="수익률",
                       color="수익률",
                       color_continuous_scale=["#3b82f6","#f3f4f6","#ef4444"],
                       range_color=[-20,20],
                       text=df["수익률"].apply(lambda x:f"{x:+.1f}%"))
          fig.update_layout(
              height=230, margin=dict(l=0,r=0,t=10,b=0),
              showlegend=False, plot_bgcolor="white",
              yaxis_title="", xaxis_title="",
              coloraxis_showscale=False)
          fig.update_traces(textposition="outside", textfont_size=11)
          st.plotly_chart(fig, use_container_width=True)
      except: pass

  elif st.session_state.portfolio:
      st.info("🔄 실시간 갱신 버튼을 눌러주세요.")
  else:
      st.markdown("""
      <div class="sig-card sig-hold" style="text-align:center;padding:32px 16px">
        <div style="font-size:40px;margin-bottom:12px">💼</div>
        <div style="font-size:15px;font-weight:700;color:#333">보유 종목을 추가해 주세요</div>
        <div style="font-size:13px;color:#999;margin-top:6px">위의 ➕ 버튼을 눌러 종목을 입력하세요</div>
      </div>""", unsafe_allow_html=True)

  # 종목 삭제
  if st.session_state.portfolio:
      with st.expander("🗑️ 종목 삭제"):
          names = [f"{h['종목명']} ({h['종목코드']})"
                   for h in st.session_state.portfolio]
          del_idx = st.selectbox("삭제할 종목", range(len(names)),
                                 format_func=lambda i: names[i])
          if st.button("삭제 확인", key="del_pf"):
              st.session_state.portfolio.pop(del_idx)
              st.session_state.pf_df = None
              st.rerun()

  st.markdown('</div>', unsafe_allow_html=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  PAGE 4 — 돌반지 패턴
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_db:
  st.markdown('<div class="content-wrap">', unsafe_allow_html=True)

  # 설명 카드
  st.markdown("""
  <div class="strat-card">
    <div class="strat-row"><span class="strat-icon">1️⃣</span>
      <span class="strat-text"><span class="strat-bold">돌파</span>: 24개월 이평선 상향 돌파 + 거래량 300% 이상</span></div>
    <div class="strat-row"><span class="strat-icon">2️⃣</span>
      <span class="strat-text"><span class="strat-bold">지지</span>: 눌림목 저점이 이전 저점보다 높은 쌍바닥</span></div>
    <div class="strat-row"><span class="strat-icon">3️⃣</span>
      <span class="strat-text"><span class="strat-bold">반등</span>: 일봉 10일선 위에서 종가 마감</span></div>
  </div>
  """, unsafe_allow_html=True)

  # 종목 추가
  with st.expander("➕ 분석 종목 추가"):
      with st.form("add_db", clear_on_submit=True):
          tk_d = st.text_input("종목코드", placeholder="예) 005930")
          if st.form_submit_button("✅ 추가"):
              if tk_d and tk_d.strip() not in st.session_state.dolbanji_list:
                  st.session_state.dolbanji_list.append(tk_d.strip())
                  st.success(f"✅ {cached_name(tk_d.strip())} 추가")
                  st.rerun()

  if st.button("🔍 패턴 분석 실행", key="run_db"):
      if not st.session_state.dolbanji_list:
          st.warning("먼저 종목코드를 추가해 주세요.")
      else:
          prog=st.progress(0)
          rows=[]
          for i,tk in enumerate(st.session_state.dolbanji_list):
              rows.append(calc_dolbanji(tk))
              prog.progress(int((i+1)/len(st.session_state.dolbanji_list)*100))
              time.sleep(0.05)
          prog.empty()
          st.session_state.db_list = rows
          st.rerun()

  # 결과 카드
  if st.session_state.db_list:
      for r in st.session_state.db_list:
          vs  = r["종합"]
          if   vs=="🏆 완성":      bc,cls = "#b45309","db-done"
          elif "대기" in vs:       bc,cls = "#1d4ed8","db-wait"
          elif "확인" in vs:       bc,cls = "#6b7280","db-check"
          else:                    bc,cls = "#9ca3af","db-none"

          s1c = "✅" if r["1단계"]=="✅" else "⬜"
          s2c = "✅" if r["2단계"]=="✅" else "⬜"
          s3c = "✅" if r["3단계"]=="✅" else "⬜"

          st.markdown(f"""
          <div class="db-card">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <div>
                <div style="font-size:16px;font-weight:800;color:#111">{r['종목명']}</div>
                <div style="font-size:12px;color:#999">{r['종목코드']}</div>
              </div>
              <span class="db-badge {cls}">{vs}</span>
            </div>
            <div class="db-steps">
              <div class="db-step">
                <div class="db-step-icon">{s1c}</div>
                <div class="db-step-lbl">1단계<br>돌파</div>
              </div>
              <div class="db-arrow">→</div>
              <div class="db-step">
                <div class="db-step-icon">{s2c}</div>
                <div class="db-step-lbl">2단계<br>지지</div>
              </div>
              <div class="db-arrow">→</div>
              <div class="db-step">
                <div class="db-step-icon">{s3c}</div>
                <div class="db-step-lbl">3단계<br>반등</div>
              </div>
            </div>
          </div>""", unsafe_allow_html=True)

      # 종목 삭제
      with st.expander("🗑️ 종목 삭제"):
          names = [f"{cached_name(tk)} ({tk})" for tk in st.session_state.dolbanji_list]
          del_i = st.selectbox("삭제", range(len(names)), format_func=lambda i:names[i])
          if st.button("삭제 확인", key="del_db"):
              st.session_state.dolbanji_list.pop(del_i)
              st.session_state.db_list = []
              st.rerun()

  elif st.session_state.dolbanji_list:
      st.info("분석 실행 버튼을 눌러주세요.")
  else:
      st.markdown("""
      <div class="sig-card sig-hold" style="text-align:center;padding:32px 16px">
        <div style="font-size:40px;margin-bottom:12px">🔎</div>
        <div style="font-size:15px;font-weight:700;color:#333">분석할 종목을 추가하세요</div>
        <div style="font-size:13px;color:#999;margin-top:6px">위의 ➕ 버튼으로 종목코드를 입력하세요</div>
      </div>""", unsafe_allow_html=True)

  # 월봉 차트
  st.markdown("""
  <div class="sec-header">
    <span class="icon">📈</span>
    <span class="title">월봉 차트 조회</span>
  </div>""", unsafe_allow_html=True)

  chart_tk = st.text_input("종목코드", placeholder="예) 005930", key="chart_tk")
  if chart_tk and st.button("📊 차트 보기", key="show_chart"):
      df_c = get_monthly_chart_data(chart_tk.strip())
      if df_c is not None and not df_c.empty:
          nm_c = cached_name(chart_tk.strip())
          try:
              import plotly.graph_objects as go
              fig = go.Figure()
              fig.add_trace(go.Candlestick(
                  x=df_c.index.astype(str).str[:7],
                  open=df_c["o"], high=df_c["h"],
                  low=df_c["l"],  close=df_c["c"],
                  name="월봉",
                  increasing_line_color="#ef4444",
                  decreasing_line_color="#3b82f6"))
              fig.add_trace(go.Scatter(
                  x=df_c.index.astype(str).str[:7], y=df_c["ma12"],
                  name="12개월MA", line=dict(color="#f59e0b",width=2)))
              fig.update_layout(
                  title=dict(text=f"{nm_c} 월봉", font=dict(size=14)),
                  height=300, margin=dict(l=0,r=0,t=36,b=0),
                  xaxis_rangeslider_visible=False,
                  legend=dict(orientation="h",y=1.05,font=dict(size=11)),
                  plot_bgcolor="white", paper_bgcolor="white")
              st.plotly_chart(fig, use_container_width=True)
          except Exception as e:
              st.error(f"차트 오류: {e}")
      else:
          st.warning("데이터를 불러올 수 없습니다.")

  st.markdown('</div>', unsafe_allow_html=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  PAGE 5 — 설정
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_set:
  st.markdown('<div class="content-wrap">', unsafe_allow_html=True)

  # ── 카카오 설정 ────────────────────────────────────────────────────
  with st.expander("📱 카카오톡 알림 설정"):
      new_tok = st.text_input("카카오 액세스 토큰", value=st.session_state.kakao_token,
                              type="password", placeholder="카카오 액세스 토큰 입력")
      c1,c2 = st.columns(2)
      with c1:
          if st.button("💾 저장", key="save_kk"):
              st.session_state.kakao_token = new_tok
              st.success("✅ 저장됨")
      with c2:
          if st.button("📤 테스트", key="test_kk"):
              ok,info = send_kakao(f"📈 월봉 전략 테스트\n{datetime.now().strftime('%m/%d %H:%M')}\n정상 연결!")
              st.success("✅ 발송 성공!" if ok else f"❌ {info}")

  # ── 이메일 설정 ─────────────────────────────────────────────────────
  with st.expander("📧 이메일 알림 설정"):
      em_s  = st.text_input("Gmail 주소",  value=st.session_state.email_sender, placeholder="example@gmail.com")
      em_pw = st.text_input("앱 비밀번호", value=st.session_state.email_pw, type="password", placeholder="16자리 앱 비밀번호")
      em_to = st.text_input("받는 주소",   value=st.session_state.email_to, placeholder="receive@email.com")
      c1,c2 = st.columns(2)
      with c1:
          if st.button("💾 저장", key="save_em"):
              st.session_state.email_sender = em_s
              st.session_state.email_pw     = em_pw
              st.session_state.email_to     = em_to
              st.success("✅ 저장됨")
      with c2:
          if st.button("📤 테스트", key="test_em"):
              ok,info = send_email_simple("[월봉전략] 테스트","<h2>✅ 정상!</h2>")
              st.success("✅ 발송 성공!" if ok else f"❌ {info}")

  # ── 앱 정보 ───────────────────────────────────────────────────────
  st.markdown("""
  <div class="sec-header">
    <span class="icon">ℹ️</span>
    <span class="title">앱 정보</span>
  </div>""", unsafe_allow_html=True)

  st.markdown("""
  <div class="setting-item">
    <div class="setting-icon">📊</div>
    <div class="setting-info">
      <div class="setting-title">데이터 출처</div>
      <div class="setting-desc">pykrx (KRX 공식) · 5분 자동 갱신</div>
    </div>
  </div>
  <div class="setting-item">
    <div class="setting-icon">📅</div>
    <div class="setting-info">
      <div class="setting-title">매매 시점</div>
      <div class="setting-desc">매월 말일 종가 기준 신호 확인</div>
    </div>
  </div>
  <div class="setting-item">
    <div class="setting-icon">📐</div>
    <div class="setting-info">
      <div class="setting-title">핵심 지표</div>
      <div class="setting-desc">월봉 12평선 = 일봉 201일선</div>
    </div>
  </div>
  <div class="setting-item">
    <div class="setting-icon">🔔</div>
    <div class="setting-info">
      <div class="setting-title">알림 조건</div>
      <div class="setting-desc">매수후보 · 즉시매도 · 돌반지 완성</div>
    </div>
  </div>
  """, unsafe_allow_html=True)

  # ── 홈화면 추가 안내 ───────────────────────────────────────────────
  st.markdown("""
  <div class="sec-header">
    <span class="icon">📲</span>
    <span class="title">홈화면에 앱 추가</span>
  </div>""", unsafe_allow_html=True)

  st.markdown("""
  <div class="strat-card">
    <div class="strat-row">
      <span class="strat-icon">🍎</span>
      <span class="strat-text">
        <span class="strat-bold">iPhone (Safari)</span><br>
        하단 공유 버튼 → <b>홈 화면에 추가</b> 탭
      </span>
    </div>
    <div class="strat-row">
      <span class="strat-icon">🤖</span>
      <span class="strat-text">
        <span class="strat-bold">Android (Chrome)</span><br>
        주소창 오른쪽 ⋮ 메뉴 → <b>홈 화면에 추가</b>
      </span>
    </div>
    <div class="strat-row">
      <span class="strat-icon">💡</span>
      <span class="strat-text">
        홈화면에 추가하면 앱 아이콘으로 바로 실행 가능
      </span>
    </div>
  </div>
  """, unsafe_allow_html=True)

  if st.button("🔄 캐시 초기화", key="clear_cache"):
      st.cache_data.clear()
      st.success("✅ 캐시가 초기화되었습니다.")

  st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  바텀 네비게이션 바 (JavaScript로 탭 전환)
# ══════════════════════════════════════════════════════════════════════
# 현재 페이지 인덱스
page_idx = {"home":0,"screen":1,"portfolio":2,"dolbanji":3,"settings":4}
cur_idx  = page_idx.get(st.session_state.page, 0)

st.markdown(f"""
<div class="bottom-nav">
  <button class="nav-btn {'active' if cur_idx==0 else ''}" onclick="switchTab(0)">
    <span class="icon">🏠</span><span>홈</span>
  </button>
  <button class="nav-btn {'active' if cur_idx==1 else ''}" onclick="switchTab(1)">
    <span class="icon">📋</span><span>스크리닝</span>
  </button>
  <button class="nav-btn {'active' if cur_idx==2 else ''}" onclick="switchTab(2)">
    <span class="icon">💼</span><span>포트폴리오</span>
  </button>
  <button class="nav-btn {'active' if cur_idx==3 else ''}" onclick="switchTab(3)">
    <span class="icon">🔎</span><span>돌반지</span>
  </button>
  <button class="nav-btn {'active' if cur_idx==4 else ''}" onclick="switchTab(4)">
    <span class="icon">⚙️</span><span>설정</span>
  </button>
</div>

<script>
function switchTab(idx) {{
  // Streamlit 탭 버튼 클릭 트리거
  const tabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
  if (tabs && tabs[idx]) {{
    tabs[idx].click();
  }}
}}
// 현재 활성 탭 자동 감지 후 네비 하이라이트
(function() {{
  const observer = new MutationObserver(function() {{
    const active = window.parent.document.querySelector('[data-baseweb="tab"][aria-selected="true"]');
    if (!active) return;
    const all = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
    let idx = 0;
    all.forEach((t, i) => {{ if (t === active) idx = i; }});
    document.querySelectorAll('.nav-btn').forEach((b, i) => {{
      b.classList.toggle('active', i === idx);
    }});
  }});
  observer.observe(window.parent.document.body, {{subtree:true, attributes:true, attributeFilter:['aria-selected']}});
}})();
</script>
""", unsafe_allow_html=True)
