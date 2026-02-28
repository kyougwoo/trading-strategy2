"""
╔══════════════════════════════════════════════════════════════╗
║   월봉 종가 매매 전략  자동화 프로그램  v2.0                    ║
║   ✅ 카카오톡 알림 (카카오 나에게 보내기)                        ║
║   ✅ 이메일 알림  (Gmail SMTP)                                 ║
║   ✅ 매수/매도/돌반지 신호 자동 감지 → 즉시 알림                 ║
╚══════════════════════════════════════════════════════════════╝
"""

import sys, os, warnings, time, json, smtplib, requests
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
warnings.filterwarnings('ignore')

# ── 패키지 자동 설치 ───────────────────────────────────────────────
for pkg in ['pykrx', 'openpyxl', 'pandas', 'numpy', 'requests']:
    try:
        __import__(pkg)
    except ImportError:
        os.system(f"{sys.executable} -m pip install {pkg} -q")

import pandas as pd
import numpy as np
from pykrx import stock
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ════════════════════════════════════════════════════════════════════
#  ★ 알림 설정  (여기만 수정하세요!)
# ════════════════════════════════════════════════════════════════════
NOTIFY_CONFIG = {
    # ── 카카오톡 ──────────────────────────────────────────────────
    # 발급 방법: https://developers.kakao.com → 내 애플리케이션
    # → REST API 키 복사 후 아래에 입력
    "KAKAO_ACCESS_TOKEN": "",   # ← 여기에 카카오 액세스 토큰 입력

    # ── 이메일 (Gmail) ────────────────────────────────────────────
    # 앱 비밀번호 발급: Google 계정 → 보안 → 2단계 인증 → 앱 비밀번호
    "EMAIL_SENDER"    : "",     # ← 보내는 Gmail 주소  예) myemail@gmail.com
    "EMAIL_PASSWORD"  : "",     # ← Gmail 앱 비밀번호  예) abcd efgh ijkl mnop
    "EMAIL_RECEIVER"  : "",     # ← 받는 이메일 주소  (본인 or 다른 주소)

    # ── 알림 ON/OFF ───────────────────────────────────────────────
    "USE_KAKAO"       : True,   # 카카오톡 알림 사용 여부
    "USE_EMAIL"       : True,   # 이메일 알림 사용 여부

    # ── 알림 조건 ─────────────────────────────────────────────────
    "ALERT_BUY"       : True,   # 매수 신호 알림
    "ALERT_SELL"      : True,   # 매도 신호 알림
    "ALERT_DOLBANJI"  : True,   # 돌반지 패턴 완성 알림
    "ALERT_PORTFOLIO" : True,   # 포트폴리오 즉시매도 경고 알림
}

# ════════════════════════════════════════════════════════════════════
#  전략 설정값
# ════════════════════════════════════════════════════════════════════
CONFIG = {
    "MA_PERIOD"         : 201,
    "DISPARITY_LIMIT"   : 10.0,
    "VOLUME_RATIO_MIN"  : 300.0,
    "VOLUME_MA_PERIOD"  : 30,
    "MONTHLY_MA"        : 12,
    "DOLBANJI_MA"       : 24,
    "DOLBANJI_VOL_MIN"  : 300,
    "DOUBLE_BOTTOM_VOL" : (70, 200),
    "OUTPUT_FILE"       : "월봉전략_자동분석결과.xlsx",
    # 중복 알림 방지: 같은 신호는 N시간 이내 재발송 안 함
    "ALERT_COOLDOWN_H"  : 24,
    "ALERT_LOG_FILE"    : "alert_log.json",
}

# ════════════════════════════════════════════════════════════════════
#  색상 팔레트
# ════════════════════════════════════════════════════════════════════
C = {
    "header_bg": "1F3864", "header_fg": "FFFFFF",
    "title_bg" : "2E75B6", "title_fg" : "FFFFFF",
    "buy_bg"   : "E2EFDA", "sell_bg"  : "FFE0E0",
    "hold_bg"  : "FFF2CC", "row_even" : "F2F2F2",
    "row_odd"  : "FFFFFF", "green"    : "00B050",
    "red"      : "FF0000", "border"   : "BFBFBF",
}
def fill(h): return PatternFill("solid", fgColor=h)
def font(bold=False, color="000000", size=10):
    return Font(bold=bold, color=color, size=size, name="맑은 고딕")
def center(): return Alignment(horizontal="center", vertical="center", wrap_text=True)
def left()  : return Alignment(horizontal="left",   vertical="center", wrap_text=True)
def bthin():
    s = Side(style="thin", color=C["border"])
    return Border(left=s, right=s, top=s, bottom=s)


# ════════════════════════════════════════════════════════════════════
#  📣  알림 엔진
# ════════════════════════════════════════════════════════════════════

class AlertManager:
    """카카오톡 + 이메일 알림 통합 관리자"""

    def __init__(self):
        self.log = self._load_log()
        self.pending: list[dict] = []   # 수집된 신호 임시 저장

    # ── 중복 방지 로그 ─────────────────────────────────────────────
    def _load_log(self):
        try:
            with open(CONFIG["ALERT_LOG_FILE"], "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}

    def _save_log(self):
        try:
            with open(CONFIG["ALERT_LOG_FILE"], "w", encoding="utf-8") as f:
                json.dump(self.log, f, ensure_ascii=False, indent=2)
        except:
            pass

    def _is_duplicate(self, key: str) -> bool:
        """동일 key 가 쿨다운 시간 내 이미 발송되었으면 True"""
        if key not in self.log:
            return False
        last = datetime.fromisoformat(self.log[key])
        return (datetime.now() - last).total_seconds() < CONFIG["ALERT_COOLDOWN_H"] * 3600

    def _mark_sent(self, key: str):
        self.log[key] = datetime.now().isoformat()
        self._save_log()

    # ── 신호 수집 ──────────────────────────────────────────────────
    def add_signal(self, signal_type: str, ticker: str, name: str,
                   price: int = None, ma: int = None,
                   disparity: float = None, vol_ratio: float = None,
                   pnl_pct: float = None, extra: str = ""):
        """
        signal_type: 'BUY' | 'SELL' | 'DOLBANJI' | 'PORT_SELL'
        """
        key = f"{signal_type}_{ticker}_{datetime.now().strftime('%Y%m%d')}"
        if self._is_duplicate(key):
            return  # 오늘 이미 보낸 신호면 스킵

        self.pending.append({
            "type": signal_type, "ticker": ticker, "name": name,
            "price": price, "ma": ma, "disparity": disparity,
            "vol_ratio": vol_ratio, "pnl_pct": pnl_pct,
            "extra": extra, "key": key,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

    # ── 메시지 포맷터 ──────────────────────────────────────────────
    def _format_signal(self, s: dict, mode: str = "kakao") -> str:
        t = s["type"]
        sep = "\n" if mode == "kakao" else "<br>"
        bold_s = "<b>" if mode == "email" else ""
        bold_e = "</b>" if mode == "email" else ""

        if t == "BUY":
            icon = "🟢 매수 신호 발생"
            lines = [
                f"{bold_s}{icon}{bold_e}",
                f"종목: {s['name']} ({s['ticker']})",
                f"현재가: {s['price']:,}원",
                f"201일선: {s['ma']:,}원",
                f"이격도: {s['disparity']:.1f}% (≤10% ✅)",
                f"거래량비율: {s['vol_ratio']:.0f}% (≥300% ✅)",
                f"⏰ {s['time']}",
            ]
        elif t == "SELL":
            icon = "🔴 매도 신호 (이탈)"
            lines = [
                f"{bold_s}{icon}{bold_e}",
                f"종목: {s['name']} ({s['ticker']})",
                f"현재가: {s['price']:,}원",
                f"201일선: {s['ma']:,}원",
                f"⚠️ 종가 < 201일선 이탈 → 즉시 전량 매도",
                f"⏰ {s['time']}",
            ]
        elif t == "DOLBANJI":
            icon = "🏆 돌반지 패턴 완성!"
            lines = [
                f"{bold_s}{icon}{bold_e}",
                f"종목: {s['name']} ({s['ticker']})",
                f"현재가: {s['price']:,}원",
                f"✅ 1단계 돌파 → ✅ 2단계 지지 → ✅ 3단계 반등",
                f"🎯 일봉 10일선 돌파 → 매수 진입 검토",
                f"⏰ {s['time']}",
            ]
        elif t == "PORT_SELL":
            icon = "🚨 포트폴리오 긴급 매도 경고"
            sign = "+" if (s['pnl_pct'] or 0) >= 0 else ""
            lines = [
                f"{bold_s}{icon}{bold_e}",
                f"종목: {s['name']} ({s['ticker']})",
                f"현재가: {s['price']:,}원  < 201일선 {s['ma']:,}원",
                f"수익률: {sign}{s['pnl_pct']:.1f}%",
                f"⚠️ 이탈 확인! 즉시 전량 매도 필요",
                f"⏰ {s['time']}",
            ]
        else:
            lines = [f"[{t}] {s['name']} ({s['ticker']})", s['extra']]

        return sep.join(lines)

    # ── 카카오톡 발송 ──────────────────────────────────────────────
    def _send_kakao_single(self, text: str) -> bool:
        token = NOTIFY_CONFIG.get("KAKAO_ACCESS_TOKEN", "")
        if not token:
            print("  ⚠️  카카오 액세스 토큰이 없습니다.")
            return False
        try:
            url = "https://kapi.kakao.com/v2/api/talk/memo/default/send"
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/x-www-form-urlencoded",
            }
            template = {
                "object_type": "text",
                "text": text,
                "link": {"web_url": "", "mobile_web_url": ""},
            }
            res = requests.post(url, headers=headers,
                                data={"template_object": json.dumps(template)},
                                timeout=10)
            if res.status_code == 200:
                return True
            elif res.status_code == 401:
                print("  ❌ 카카오 토큰 만료 → 재발급 필요")
                self._kakao_refresh()
                return False
            else:
                print(f"  ❌ 카카오 오류: {res.status_code} {res.text[:80]}")
                return False
        except Exception as e:
            print(f"  ❌ 카카오 예외: {e}")
            return False

    def _kakao_refresh(self):
        """리프레시 토큰으로 액세스 토큰 갱신 시도"""
        rt = NOTIFY_CONFIG.get("KAKAO_REFRESH_TOKEN", "")
        app_key = NOTIFY_CONFIG.get("KAKAO_APP_KEY", "")
        if not rt or not app_key:
            return
        try:
            res = requests.post(
                "https://kauth.kakao.com/oauth/token",
                data={"grant_type": "refresh_token",
                      "client_id": app_key,
                      "refresh_token": rt},
                timeout=10
            )
            if res.status_code == 200:
                data = res.json()
                NOTIFY_CONFIG["KAKAO_ACCESS_TOKEN"] = data.get("access_token", "")
                if "refresh_token" in data:
                    NOTIFY_CONFIG["KAKAO_REFRESH_TOKEN"] = data["refresh_token"]
                print("  ✅ 카카오 토큰 갱신 성공")
        except Exception as e:
            print(f"  ❌ 토큰 갱신 실패: {e}")

    def send_kakao_summary(self, signals: list) -> bool:
        """여러 신호를 하나의 카카오톡 메시지로 통합 발송"""
        if not signals:
            return True
        today = datetime.now().strftime("%Y년 %m월 %d일")
        header = f"📈 월봉 매매 전략 알림 [{today}]\n{'─'*28}\n"
        parts  = []
        for s in signals:
            parts.append(self._format_signal(s, mode="kakao"))
        body = f"\n{'─'*28}\n".join(parts)
        footer = f"\n{'─'*28}\n총 {len(signals)}개 신호 발생"
        full_msg = header + body + footer

        # 카카오 메시지 최대 길이 = 1000자 → 초과 시 분할 발송
        MAX_LEN = 950
        if len(full_msg) <= MAX_LEN:
            return self._send_kakao_single(full_msg)
        else:
            ok = True
            for i, s in enumerate(signals, 1):
                msg = f"📈 월봉 매매 알림 [{today}] ({i}/{len(signals)})\n{'─'*28}\n"
                msg += self._format_signal(s, mode="kakao")
                if not self._send_kakao_single(msg):
                    ok = False
                time.sleep(0.5)
            return ok

    # ── 이메일 발송 ────────────────────────────────────────────────
    def send_email(self, signals: list, xlsx_path: str = None) -> bool:
        """신호 목록을 HTML 이메일로 발송 + Excel 파일 첨부"""
        sender   = NOTIFY_CONFIG.get("EMAIL_SENDER", "")
        password = NOTIFY_CONFIG.get("EMAIL_PASSWORD", "")
        receiver = NOTIFY_CONFIG.get("EMAIL_RECEIVER", "") or sender
        if not sender or not password:
            print("  ⚠️  이메일 계정 정보가 없습니다.")
            return False

        today = datetime.now().strftime("%Y년 %m월 %d일 %H:%M")
        subject = f"[월봉 매매 전략] 신호 발생 알림 - {today}"

        # ── HTML 본문 ─────────────────────────────────────────────
        html_parts = []
        html_parts.append(f"""
<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  body {{ font-family: '맑은 고딕', Arial, sans-serif; background:#f5f7fa; margin:0; padding:20px; }}
  .wrap {{ max-width:680px; margin:auto; }}
  .header {{ background:linear-gradient(135deg,#1F3864,#2E75B6); color:#fff;
             padding:24px 28px; border-radius:12px 12px 0 0; }}
  .header h1 {{ margin:0; font-size:20px; }}
  .header p  {{ margin:6px 0 0; font-size:13px; opacity:.85; }}
  .card {{ background:#fff; border-radius:0 0 12px 12px;
           box-shadow:0 2px 12px rgba(0,0,0,.08); overflow:hidden; }}
  .signal {{ padding:20px 28px; border-bottom:1px solid #eef0f4; }}
  .signal:last-child {{ border-bottom:none; }}
  .signal-title {{ font-size:15px; font-weight:700; margin-bottom:10px; }}
  .buy   {{ border-left:4px solid #00B050; }}
  .sell  {{ border-left:4px solid #FF0000; }}
  .dolbanji {{ border-left:4px solid #FFD700; }}
  .port_sell{{ border-left:4px solid #FF6600; }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; }}
  td {{ padding:5px 8px; font-size:13px; color:#333; }}
  td:first-child {{ color:#888; width:120px; }}
  .badge {{ display:inline-block; padding:3px 10px; border-radius:20px;
            font-size:12px; font-weight:600; }}
  .badge-buy  {{ background:#e2efda; color:#007b2e; }}
  .badge-sell {{ background:#ffe0e0; color:#cc0000; }}
  .badge-dolbanji {{ background:#fff2cc; color:#856404; }}
  .badge-port {{ background:#fce4d6; color:#c55a11; }}
  .footer {{ text-align:center; color:#aaa; font-size:12px; padding:16px; }}
</style></head><body><div class="wrap">
<div class="header">
  <h1>📈 월봉 종가 매매 전략 알림</h1>
  <p>분석일시: {today} &nbsp;|&nbsp; 신호 {len(signals)}건 발생</p>
</div>
<div class="card">
""")

        type_meta = {
            "BUY"      : ("buy",      "badge-buy",      "🟢 매수 신호"),
            "SELL"     : ("sell",     "badge-sell",      "🔴 매도 신호"),
            "DOLBANJI" : ("dolbanji", "badge-dolbanji",  "🏆 돌반지 완성"),
            "PORT_SELL": ("port_sell","badge-port",      "🚨 포트 매도 경고"),
        }

        for s in signals:
            cls, badge_cls, label = type_meta.get(s["type"],
                                    ("sell","badge-sell",s["type"]))
            sign = "+" if (s.get("pnl_pct") or 0) >= 0 else ""
            rows = [
                ("종목", f"{s['name']} ({s['ticker']})"),
                ("현재가", f"{s['price']:,}원" if s.get("price") else "-"),
                ("201일선", f"{s['ma']:,}원" if s.get("ma") else "-"),
            ]
            if s["type"] == "BUY":
                rows += [
                    ("이격도", f"{s['disparity']:.1f}%  ✅"),
                    ("거래량비율", f"{s['vol_ratio']:.0f}%  ✅"),
                ]
            elif s["type"] in ("SELL","PORT_SELL"):
                if s.get("pnl_pct") is not None:
                    rows.append(("수익률", f"{sign}{s['pnl_pct']:.1f}%"))
            elif s["type"] == "DOLBANJI":
                rows.append(("패턴", "1단계✅ → 2단계✅ → 3단계✅"))

            trs = "".join(f"<tr><td>{k}</td><td><b>{v}</b></td></tr>" for k, v in rows)
            html_parts.append(f"""
<div class="signal {cls}">
  <div class="signal-title">
    <span class="badge {badge_cls}">{label}</span>
  </div>
  <table>{trs}</table>
  <div style="color:#aaa;font-size:11px;margin-top:8px;">⏰ {s['time']}</div>
</div>
""")

        html_parts.append("""
</div>
<div class="footer">
  이 메일은 월봉 종가 매매 전략 자동화 프로그램에서 발송되었습니다.<br>
  투자는 본인 판단 하에 신중하게 결정하세요.
</div>
</div></body></html>""")

        html_body = "".join(html_parts)

        # ── MIMEMultipart 조립 ────────────────────────────────────
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"]    = sender
        msg["To"]      = receiver

        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(html_body, "html", "utf-8"))
        msg.attach(alt)

        # Excel 파일 첨부
        if xlsx_path and os.path.exists(xlsx_path):
            try:
                with open(xlsx_path, "rb") as f:
                    part = MIMEBase("application",
                                   "vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                    part.set_payload(f.read())
                encoders.encode_base64(part)
                fname = os.path.basename(xlsx_path)
                part.add_header("Content-Disposition", "attachment",
                                filename=("utf-8", "", fname))
                msg.attach(part)
            except Exception as e:
                print(f"  ⚠️  첨부파일 오류: {e}")

        # ── Gmail SMTP 발송 ───────────────────────────────────────
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as srv:
                srv.login(sender, password)
                srv.sendmail(sender, receiver, msg.as_bytes())
            return True
        except smtplib.SMTPAuthenticationError:
            print("  ❌ Gmail 인증 실패 → 앱 비밀번호 확인 필요")
            return False
        except Exception as e:
            print(f"  ❌ 이메일 발송 실패: {e}")
            return False

    # ── 통합 발송 ──────────────────────────────────────────────────
    def flush(self, xlsx_path: str = None):
        """수집된 신호를 카카오/이메일로 일괄 발송"""
        if not self.pending:
            print("  ℹ️  발생한 신호가 없습니다.")
            return

        print(f"\n{'─'*55}")
        print(f"  📣  알림 발송 시작  (신호 {len(self.pending)}건)")

        # 필터링
        buy_signals  = [s for s in self.pending if s["type"] == "BUY"
                        and NOTIFY_CONFIG["ALERT_BUY"]]
        sell_signals = [s for s in self.pending if s["type"] == "SELL"
                        and NOTIFY_CONFIG["ALERT_SELL"]]
        dolb_signals = [s for s in self.pending if s["type"] == "DOLBANJI"
                        and NOTIFY_CONFIG["ALERT_DOLBANJI"]]
        port_signals = [s for s in self.pending if s["type"] == "PORT_SELL"
                        and NOTIFY_CONFIG["ALERT_PORTFOLIO"]]

        all_signals = buy_signals + sell_signals + dolb_signals + port_signals
        if not all_signals:
            print("  ℹ️  설정된 알림 조건에 해당하는 신호 없음")
            return

        # ── 카카오톡 ─────────────────────────────────────────────
        if NOTIFY_CONFIG["USE_KAKAO"]:
            print(f"  📱 카카오톡 발송 중...", end=" ")
            ok = self.send_kakao_summary(all_signals)
            print("✅" if ok else "❌")

        # ── 이메일 ───────────────────────────────────────────────
        if NOTIFY_CONFIG["USE_EMAIL"]:
            print(f"  📧 이메일 발송 중...", end=" ")
            ok = self.send_email(all_signals, xlsx_path)
            print("✅" if ok else "❌")

        # 발송 성공 기록 (쿨다운)
        for s in all_signals:
            self._mark_sent(s["key"])

        self.pending.clear()
        print(f"{'─'*55}")


# ════════════════════════════════════════════════════════════════════
#  데이터 수집 유틸
# ════════════════════════════════════════════════════════════════════

def get_today():
    today = datetime.today()
    while today.weekday() >= 5:
        today -= timedelta(days=1)
    return today.strftime("%Y%m%d")

def get_ohlcv(ticker, days=300):
    end   = get_today()
    start = (datetime.today() - timedelta(days=days+50)).strftime("%Y%m%d")
    try:
        return stock.get_market_ohlcv(start, end, ticker)
    except:
        return pd.DataFrame()

def get_monthly_ohlcv(ticker, months=36):
    end   = get_today()
    start = (datetime.today() - timedelta(days=months*31+10)).strftime("%Y%m%d")
    try:
        return stock.get_market_ohlcv(start, end, ticker, freq='m')
    except:
        return pd.DataFrame()

def get_ticker_name(ticker):
    try:
        return stock.get_market_ticker_name(ticker)
    except:
        return ticker

def get_kospi200_tickers():
    try:
        return stock.get_index_portfolio_deposit_file("1028")
    except:
        return []

def get_kosdaq150_tickers():
    try:
        return stock.get_index_portfolio_deposit_file("2203")
    except:
        return []


# ════════════════════════════════════════════════════════════════════
#  스크리닝
# ════════════════════════════════════════════════════════════════════

def screen_single(ticker, name, market, alert: AlertManager):
    result = {
        "종목코드": ticker, "종목명": name, "시장": market,
        "현재가": None, "201일선": None, "이격도": None,
        "당일거래량": None, "평균거래량30": None, "거래량비율": None,
        "판정": "데이터없음"
    }
    df = get_ohlcv(ticker, days=260)
    if df is None or len(df) < CONFIG["MA_PERIOD"]:
        return result

    closes  = df["종가"]
    volumes = df["거래량"]
    ma201   = closes.rolling(CONFIG["MA_PERIOD"]).mean().iloc[-1]
    cur     = closes.iloc[-1]
    disp    = (cur - ma201) / ma201 * 100
    avg_vol = volumes.rolling(CONFIG["VOLUME_MA_PERIOD"]).mean().iloc[-1]
    cur_vol = volumes.iloc[-1]
    vol_rt  = cur_vol / avg_vol * 100 if avg_vol > 0 else 0

    result.update({
        "현재가": int(cur), "201일선": int(ma201),
        "이격도": round(disp, 2), "당일거래량": int(cur_vol),
        "평균거래량30": int(avg_vol), "거래량비율": round(vol_rt, 1),
    })

    cond1 = cur >= ma201
    cond2 = 0 <= disp <= CONFIG["DISPARITY_LIMIT"]
    cond3 = vol_rt >= CONFIG["VOLUME_RATIO_MIN"]

    if cond1 and cond2 and cond3:
        result["판정"] = "✅ 매수후보"
        # 🔔 매수 신호 등록
        alert.add_signal("BUY", ticker, name,
                         price=int(cur), ma=int(ma201),
                         disparity=round(disp,2), vol_ratio=round(vol_rt,1))
    elif cond1 and cond2:
        result["판정"] = "🔶 이평선위(거래량부족)"
    elif cond1:
        result["판정"] = "🔷 이평선위(이격과다)"
    else:
        result["판정"] = "❌ 이평선 이탈"
        # 🔔 매도 신호 등록
        alert.add_signal("SELL", ticker, name,
                         price=int(cur), ma=int(ma201))

    return result

def run_screening(tickers_market, max_count, alert):
    print(f"\n📋 종목 스크리닝 시작 (최대 {max_count}개)")
    rows = []
    for i, (tk, nm, mkt) in enumerate(tickers_market[:max_count]):
        print(f"  [{i+1}/{min(len(tickers_market),max_count)}] {tk} {nm}...", end="\r")
        r = screen_single(tk, nm, mkt, alert)
        rows.append(r)
        time.sleep(0.05)
    print()
    return pd.DataFrame(rows)


# ════════════════════════════════════════════════════════════════════
#  월봉 분석
# ════════════════════════════════════════════════════════════════════

def analyze_monthly(ticker, name):
    df = get_monthly_ohlcv(ticker, months=30)
    if df is None or len(df) < 2:
        return pd.DataFrame()
    df = df.rename(columns={"시가":"open","고가":"high","저가":"low","종가":"close","거래량":"volume"})
    df["ma12"]    = df["close"].rolling(CONFIG["MONTHLY_MA"]).mean()
    df["disp"]    = (df["close"] - df["ma12"]) / df["ma12"] * 100
    df["pct_chg"] = df["close"].pct_change() * 100

    def sig(row):
        if pd.isna(row["ma12"]): return "데이터부족"
        if row["close"] >= row["ma12"]:
            return "🟢 매수검토" if row["disp"] <= CONFIG["DISPARITY_LIMIT"] else "📈 상승추세"
        return "🔴 매도신호"
    df["신호"] = df.apply(sig, axis=1)
    df["종목코드"] = ticker
    df["종목명"]   = name
    return df


# ════════════════════════════════════════════════════════════════════
#  돌반지 패턴
# ════════════════════════════════════════════════════════════════════

def detect_dolbanji(ticker, name, alert: AlertManager):
    result = {
        "종목코드": ticker, "종목명": name,
        "1단계_돌파": "❌", "2단계_지지": "❌", "3단계_반등": "❌",
        "종합판정": "미충족", "비고": ""
    }
    mdf = get_monthly_ohlcv(ticker, months=36)
    if mdf is None or len(mdf) < CONFIG["DOLBANJI_MA"]+2:
        result["비고"] = "데이터부족"; return result

    mdf = mdf.rename(columns={"시가":"open","고가":"high","저가":"low","종가":"close","거래량":"volume"})
    mdf["ma24"]     = mdf["close"].rolling(CONFIG["DOLBANJI_MA"]).mean()
    mdf["vol_ma30"] = mdf["volume"].rolling(30).mean()

    step1 = False
    for i in range(-3, 0):
        try:
            row = mdf.iloc[i]; prev = mdf.iloc[i-1]
            if (pd.notna(row["ma24"]) and
                prev["close"] < prev["ma24"] and row["close"] > row["ma24"]):
                vr = row["volume"] / row["vol_ma30"] * 100 if row["vol_ma30"] > 0 else 0
                if vr >= CONFIG["DOLBANJI_VOL_MIN"]:
                    step1 = True; break
        except: pass
    if step1: result["1단계_돌파"] = "✅"

    step2 = False
    lows = mdf["low"].iloc[-6:].values
    if len(lows) >= 4:
        local_lows = [(i, lows[i]) for i in range(1, len(lows)-1)
                      if lows[i] < lows[i-1] and lows[i] < lows[i+1]]
        if len(local_lows) >= 2:
            l1, l2 = local_lows[-2], local_lows[-1]
            if l2[1] > l1[1]:
                v1 = mdf["volume"].iloc[-6+l1[0]]
                v2 = mdf["volume"].iloc[-6+l2[0]]
                vr = v2/v1*100 if v1 > 0 else 0
                lo, hi = CONFIG["DOUBLE_BOTTOM_VOL"]
                if lo <= vr <= hi: step2 = True
    if step2: result["2단계_지지"] = "✅"

    step3 = False
    ddf = get_ohlcv(ticker, days=30)
    if ddf is not None and len(ddf) >= 10:
        ddf["ma10"] = ddf["종가"].rolling(10).mean()
        lat = ddf.iloc[-1]
        if pd.notna(lat["ma10"]) and lat["종가"] > lat["ma10"]:
            step3 = True
    if step3: result["3단계_반등"] = "✅"

    if step1 and step2 and step3:
        result["종합판정"] = "🏆 돌반지 완성"
        cur = int(ddf["종가"].iloc[-1]) if ddf is not None and len(ddf) > 0 else None
        # 🔔 돌반지 신호 등록
        alert.add_signal("DOLBANJI", ticker, name, price=cur)
    elif step1 and step2:
        result["종합판정"] = "🔶 반등 대기"
    elif step1:
        result["종합판정"] = "🔷 지지 확인 중"
    else:
        result["종합판정"] = "⬜ 미충족"
    return result


# ════════════════════════════════════════════════════════════════════
#  포트폴리오 분석
# ════════════════════════════════════════════════════════════════════

def analyze_portfolio(holdings, alert: AlertManager):
    rows = []
    for h in holdings:
        tk  = h["종목코드"]
        nm  = h.get("종목명", get_ticker_name(tk))
        buy = h["매수가"]
        qty = h["수량"]
        df  = get_ohlcv(tk, days=220)
        if df is None or len(df) < CONFIG["MA_PERIOD"]:
            continue
        cur   = int(df["종가"].iloc[-1])
        ma201 = int(df["종가"].rolling(CONFIG["MA_PERIOD"]).mean().iloc[-1])
        pnl   = (cur - buy) * qty
        pct   = (cur - buy) / buy * 100
        sig   = "📈 보유유지" if cur >= ma201 else "🔴 즉시매도"

        # 🔔 즉시매도 신호 등록
        if cur < ma201:
            alert.add_signal("PORT_SELL", tk, nm,
                             price=cur, ma=ma201, pnl_pct=round(pct, 2))

        rows.append({
            "종목코드": tk, "종목명": nm,
            "매수가": buy, "현재가": cur, "수량": qty,
            "매수금액": buy*qty, "평가금액": cur*qty,
            "평가손익": pnl, "수익률(%)": round(pct, 2),
            "201일선": ma201, "판정": sig,
        })
    return pd.DataFrame(rows)


# ════════════════════════════════════════════════════════════════════
#  Excel 출력 유틸
# ════════════════════════════════════════════════════════════════════

def auto_col_width(ws):
    for col in ws.columns:
        ml = 0
        cl = get_column_letter(col[0].column)
        for cell in col:
            try:
                ml = max(ml, len(str(cell.value or "").encode("euc-kr", errors="replace")))
            except: pass
        ws.column_dimensions[cl].width = min(max(ml+2, 8), 32)

def write_title(ws, title, subtitle=""):
    ws.row_dimensions[1].height = 30
    c = ws.cell(1, 1, title)
    c.font = Font(name="맑은 고딕", bold=True, size=14, color="FFFFFF")
    c.fill = fill(C["header_bg"]); c.alignment = center()
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=12)
    if subtitle:
        c2 = ws.cell(2, 1, subtitle)
        c2.font = Font(name="맑은 고딕", size=9, color="555555")
        c2.alignment = center()
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=12)

def write_df(ws, df, start_row=4):
    for ci, col in enumerate(df.columns, 1):
        c = ws.cell(start_row, ci, col)
        c.font = font(bold=True, color="FFFFFF"); c.fill = fill(C["title_bg"])
        c.alignment = center(); c.border = bthin()
    for ri, (_, row) in enumerate(df.iterrows(), 1):
        bg = C["row_even"] if ri%2==0 else C["row_odd"]
        for ci, val in enumerate(row, 1):
            c = ws.cell(start_row+ri, ci, val)
            c.border = bthin(); c.alignment = center()
            cn = df.columns[ci-1]
            if cn in ("판정","종합판정","신호","매매신호"):
                v = str(val)
                c.fill = fill(C["buy_bg"] if ("매수" in v or "✅" in v or "완성" in v)
                              else C["sell_bg"] if ("매도" in v or "이탈" in v or "🔴" in v)
                              else C["hold_bg"] if ("🔶" in v or "🔷" in v or "대기" in v)
                              else bg)
            elif cn in ("수익률(%)","이격도","거래량비율"):
                try:
                    fv = float(val)
                    c.font = font(color=C["green"] if fv>0 else C["red"] if fv<0 else "000000")
                except: pass
                c.fill = fill(bg)
            else:
                c.fill = fill(bg)


# ════════════════════════════════════════════════════════════════════
#  메인
# ════════════════════════════════════════════════════════════════════

def main(
    portfolio        : list = None,
    screening_count  : int  = 30,
    monthly_ticker   : str  = None,
    dolbanji_tickers : list = None,
    output           : str  = None,
    send_alert       : bool = True,
):
    """
    Parameters
    ----------
    portfolio        : [{"종목코드":..., "매수가":..., "수량":...}, ...]
    screening_count  : 스크리닝 종목 수
    monthly_ticker   : 월봉 상세 분석 종목코드
    dolbanji_tickers : 돌반지 패턴 분석 종목코드 리스트
    output           : 출력 Excel 파일명
    send_alert       : 알림 발송 여부 (False 면 분석만)
    """
    if output is None:
        output = CONFIG["OUTPUT_FILE"]

    print("=" * 55)
    print("  📈  월봉 종가 매매 전략  v2.0  시작")
    print("=" * 55)
    today_str = datetime.today().strftime("%Y-%m-%d %H:%M")
    print(f"  분석 시각: {today_str}")

    alert = AlertManager()
    wb    = openpyxl.Workbook()

    # ── 1. 대시보드 ─────────────────────────────────────────────────
    ws_d = wb.active; ws_d.title = "🏠대시보드"
    write_title(ws_d, "📈  월봉 종가 매매 전략  자동화 시스템  v2.0",
                f"분석일시: {today_str}  |  알림: {'ON' if send_alert else 'OFF'}")
    info = [
        ["항목","내용"],
        ["매수 조건","종가 ≥ 201일선  +  이격도 ≤ 10%  +  거래량 ≥ 300%"],
        ["매도 조건","종가 < 201일선 이탈 시 즉시 전량 매도"],
        ["알림 채널","카카오톡(나에게 보내기) + Gmail"],
        ["중복 방지","동일 신호 24시간 이내 재발송 차단"],
    ]
    for ri, row in enumerate(info, 4):
        for ci, val in enumerate(row, 2):
            c = ws_d.cell(ri, ci, val); c.border = bthin(); c.alignment = left()
            c.font = font(bold=True, color="FFFFFF") if ri==4 else font()
            c.fill = fill(C["title_bg"]) if ri==4 else fill(C["row_even"] if ri%2==0 else C["row_odd"])
    ws_d.column_dimensions["B"].width = 18
    ws_d.column_dimensions["C"].width = 58

    # ── 2. 스크리닝 ─────────────────────────────────────────────────
    print("\n📡 코스피200 / 코스닥150 종목 수집...")
    k200 = get_kospi200_tickers(); kq150 = get_kosdaq150_tickers()
    print(f"  코스피200: {len(k200)}개  /  코스닥150: {len(kq150)}개")

    tickers_market = []
    for tk in k200[:int(screening_count*0.6)]:
        tickers_market.append((tk, get_ticker_name(tk), "코스피200")); time.sleep(0.02)
    for tk in kq150[:int(screening_count*0.4)]:
        tickers_market.append((tk, get_ticker_name(tk), "코스닥150")); time.sleep(0.02)

    df_sc = run_screening(tickers_market, screening_count, alert)
    ws_sc = wb.create_sheet("📋종목스크리닝")
    write_title(ws_sc, "📋  종목 스크리닝  —  조건 검색식 자동 필터",
                "코스피200/코스닥150  |  201일선 돌파  |  이격도 ≤10%  |  거래량 ≥300%")
    rmap = {"종목코드":"종목코드","종목명":"종목명","시장":"시장",
            "현재가":"현재가(원)","201일선":"201일선(원)","이격도":"이격도(%)",
            "당일거래량":"당일거래량","평균거래량30":"평균거래량(30일)",
            "거래량비율":"거래량비율(%)","판정":"종합판정"}
    write_df(ws_sc, df_sc.rename(columns=rmap), 4)
    auto_col_width(ws_sc)
    buy_cnt  = len(df_sc[df_sc["판정"] == "✅ 매수후보"])
    sell_cnt = len(df_sc[df_sc["판정"] == "❌ 이평선 이탈"])
    print(f"  ✅ 스크리닝 완료  |  매수후보: {buy_cnt}개  매도신호: {sell_cnt}개")

    # ── 3. 월봉분석 ─────────────────────────────────────────────────
    ws_ma = wb.create_sheet("📅월봉분석")
    if monthly_ticker:
        mn = get_ticker_name(monthly_ticker)
        print(f"\n📅 월봉 분석: {monthly_ticker} {mn}")
        df_mo = analyze_monthly(monthly_ticker, mn)
        write_title(ws_ma, f"📅  월봉 분석  —  {mn}({monthly_ticker})",
                    "월봉 12평선 = 일봉 201일선  |  종가 < 12평선 이탈 시 즉시 매도")
        if not df_mo.empty:
            df_sh = df_mo[["open","high","low","close","volume","ma12","disp","pct_chg","신호"]].copy()
            df_sh.index = [str(x)[:7] for x in df_sh.index]
            df_sh.reset_index(inplace=True)
            df_sh.columns = ["날짜","시가","고가","저가","종가","거래량","12개월MA","이격도(%)","전월비(%)","매매신호"]
            write_df(ws_ma, df_sh, 4)
        print("  ✅ 월봉분석 완료")
    else:
        write_title(ws_ma, "📅  월봉 분석", "monthly_ticker 파라미터에 종목코드를 지정하세요.")
    auto_col_width(ws_ma)

    # ── 4. 돌반지 패턴 ──────────────────────────────────────────────
    ws_db = wb.create_sheet("🔎돌반지패턴")
    write_title(ws_db, "🔎  돌반지 패턴  —  3단계 자동 감지",
                "월봉 24평선 돌파 → 쌍바닥 지지 → 일봉 10일선 돌파")
    if dolbanji_tickers:
        print(f"\n🔎 돌반지 패턴 분석: {dolbanji_tickers}")
        db_rows = []
        for tk in dolbanji_tickers:
            nm = get_ticker_name(tk)
            db_rows.append(detect_dolbanji(tk, nm, alert))
            time.sleep(0.05)
        df_db = pd.DataFrame(db_rows)
        write_df(ws_db, df_db, 4)
        print("  ✅ 돌반지 분석 완료")
    else:
        ws_db.cell(5, 1, "dolbanji_tickers=['종목코드1','종목코드2'] 형식으로 입력하세요.")
    auto_col_width(ws_db)

    # ── 5. 포트폴리오 ───────────────────────────────────────────────
    ws_pf = wb.create_sheet("💼포트폴리오")
    write_title(ws_pf, "💼  포트폴리오  —  보유 종목 실시간 평가 + 알림",
                "평가손익 | 201일선 대비 | 즉시매도 경고 알림")
    if portfolio:
        print(f"\n💼 포트폴리오 분석: {len(portfolio)}종목")
        df_pf = analyze_portfolio(portfolio, alert)
        if not df_pf.empty:
            tb = df_pf["매수금액"].sum(); te = df_pf["평가금액"].sum()
            tp = te - tb; tc = tp/tb*100
            summary = [
                ["💰 총 투자금", f"{tb:,.0f}원"],
                ["📈 평가금액",  f"{te:,.0f}원"],
                ["💵 평가손익",  f"{'+' if tp>=0 else ''}{tp:,.0f}원"],
                ["📊 수익률",    f"{'+' if tc>=0 else ''}{tc:.2f}%"],
                ["🏆 보유종목",  f"{len(df_pf)}종목"],
            ]
            for ri, (k, v) in enumerate(summary, 4):
                ws_pf.cell(ri,2,k).font = font(bold=True)
                ws_pf.cell(ri,3,v).font = font(
                    color=C["green"] if "+" in v else C["red"] if "-" in v else "000000")
            write_df(ws_pf, df_pf, 10)
        print("  ✅ 포트폴리오 분석 완료")
    else:
        ws_pf.cell(5,1,'portfolio=[{"종목코드":"005930","매수가":70000,"수량":100}] 형식으로 입력')
    auto_col_width(ws_pf)

    # ── 알림 시트 ───────────────────────────────────────────────────
    ws_al = wb.create_sheet("📣알림내역")
    write_title(ws_al, "📣  알림 발송 내역",
                "이번 실행에서 발생한 매매 신호 및 알림 현황")
    if alert.pending:
        df_al = pd.DataFrame([{
            "신호유형": s["type"], "종목코드": s["ticker"],
            "종목명": s["name"], "현재가": s.get("price",""),
            "201일선": s.get("ma",""),
            "이격도(%)": s.get("disparity",""),
            "거래량비율(%)": s.get("vol_ratio",""),
            "수익률(%)": s.get("pnl_pct",""),
            "발생시각": s["time"],
        } for s in alert.pending])
        write_df(ws_al, df_al, 4)
    else:
        ws_al.cell(5, 1, "이번 실행에서 발생한 신호가 없습니다.")
    auto_col_width(ws_al)

    # ── Excel 저장 ──────────────────────────────────────────────────
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), output)
    wb.save(out_path)
    print(f"\n  ✅ Excel 저장: {out_path}")

    # ── 알림 발송 ───────────────────────────────────────────────────
    if send_alert:
        alert.flush(xlsx_path=out_path)
    else:
        print("  ℹ️  알림 발송 OFF (send_alert=False)")

    print(f"\n{'='*55}")
    print(f"  🏁  분석 완료!")
    print(f"{'='*55}")
    return out_path


# ════════════════════════════════════════════════════════════════════
#  ▶  실행 설정  (여기를 수정해서 사용하세요)
# ════════════════════════════════════════════════════════════════════
if __name__ == "__main__":

    # ────────────────────────────────────────────────────────────────
    #  ★ 알림 설정  ← 반드시 입력!
    # ────────────────────────────────────────────────────────────────
    NOTIFY_CONFIG["KAKAO_ACCESS_TOKEN"] = ""   # 카카오 액세스 토큰
    NOTIFY_CONFIG["EMAIL_SENDER"]       = ""   # 보내는 Gmail
    NOTIFY_CONFIG["EMAIL_PASSWORD"]     = ""   # Gmail 앱 비밀번호
    NOTIFY_CONFIG["EMAIL_RECEIVER"]     = ""   # 받는 이메일

    # ────────────────────────────────────────────────────────────────
    #  ★ 포트폴리오  ← 보유 종목 입력
    # ────────────────────────────────────────────────────────────────
    MY_PORTFOLIO = [
        # {"종목코드": "005930", "매수가": 70000,  "수량": 100},  # 삼성전자
        # {"종목코드": "000660", "매수가": 130000, "수량": 50},   # SK하이닉스
    ]

    # ────────────────────────────────────────────────────────────────
    #  ★ 돌반지 패턴 체크 종목
    # ────────────────────────────────────────────────────────────────
    DOLBANJI_LIST = [
        # "005930",  # 삼성전자
        # "000660",  # SK하이닉스
    ]

    # ────────────────────────────────────────────────────────────────
    #  ★ 월봉 상세 분석 종목 (1개)
    # ────────────────────────────────────────────────────────────────
    MONTHLY_TICKER = None   # 예: "005930"

    # ────────────────────────────────────────────────────────────────
    main(
        portfolio        = MY_PORTFOLIO,
        screening_count  = 30,
        monthly_ticker   = MONTHLY_TICKER,
        dolbanji_tickers = DOLBANJI_LIST,
        output           = "월봉전략_자동분석결과.xlsx",
        send_alert       = True,   # False 로 바꾸면 알림 없이 분석만
    )
