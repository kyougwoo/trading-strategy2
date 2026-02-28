"""
╔══════════════════════════════════════════════════════════════════╗
║   월봉 종가 매매 전략  —  자동 스케줄러                             ║
║   매일 장 마감 후 자동 실행 + 카카오톡/이메일 알림                   ║
║   평일(월~금) 오후 4시 자동 분석  |  월말 특별 실행                  ║
╚══════════════════════════════════════════════════════════════════╝

사용법:
  python 스케줄러.py            # 백그라운드 스케줄러 실행
  python 스케줄러.py --now      # 즉시 1회 실행 (테스트용)
  python 스케줄러.py --test     # 알림 테스트만 발송
"""

import sys, os, time, json, logging, argparse
from datetime import datetime, date
from pathlib import Path

# ── 로그 설정 ──────────────────────────────────────────────────────
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_DIR / "scheduler.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("scheduler")

# ── schedule 패키지 자동 설치 ─────────────────────────────────────
try:
    import schedule
except ImportError:
    log.info("schedule 패키지 설치 중...")
    os.system(f"{sys.executable} -m pip install schedule -q")
    import schedule

# ── 메인 모듈 경로 설정 ────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))


# ════════════════════════════════════════════════════════════════════
#  ★ 스케줄 설정  (원하는 시간으로 변경하세요)
# ════════════════════════════════════════════════════════════════════
SCHEDULE_CONFIG = {
    # 매일 실행 시각 (24시간 형식 "HH:MM")
    "DAILY_TIME"       : "16:05",   # 장 마감(15:30) 후 여유있게 16:05

    # 월말 특별 실행 (월봉 종가 확정 후)
    "MONTH_END_TIME"   : "16:10",   # 월말에는 10분 더 늦게

    # 주말·공휴일 건너뛰기
    "SKIP_WEEKEND"     : True,
    "SKIP_HOLIDAY"     : True,      # 한국 공휴일 자동 감지

    # 실행 재시도 (실패 시)
    "RETRY_COUNT"      : 3,
    "RETRY_DELAY_SEC"  : 60,

    # 헬스체크 로그 (X분마다 "실행 중" 확인)
    "HEARTBEAT_MIN"    : 60,
}

# ── 한국 공휴일 목록 (매년 업데이트 필요) ──────────────────────────
KR_HOLIDAYS_2025 = {
    "2025-01-01","2025-01-27","2025-01-28","2025-01-29","2025-01-30",
    "2025-03-01","2025-05-05","2025-05-06","2025-06-06",
    "2025-08-15","2025-10-03","2025-10-06","2025-10-07","2025-10-08",
    "2025-10-09","2025-12-25",
}
KR_HOLIDAYS_2026 = {
    "2026-01-01","2026-02-16","2026-02-17","2026-02-18","2026-02-19",
    "2026-03-01","2026-05-05","2026-06-06","2026-08-17",
    "2026-09-24","2026-09-25","2026-10-03","2026-10-09","2026-12-25",
}
KR_HOLIDAYS = KR_HOLIDAYS_2025 | KR_HOLIDAYS_2026


# ════════════════════════════════════════════════════════════════════
#  ★ 분석 실행 파라미터  (여기를 수정하세요)
# ════════════════════════════════════════════════════════════════════
RUN_CONFIG = {
    "portfolio": [
        # 보유 종목 입력
        # {"종목코드": "005930", "매수가": 70000,  "수량": 100},
        # {"종목코드": "000660", "매수가": 130000, "수량": 50},
    ],
    "dolbanji_tickers": [
        # 돌반지 패턴 체크 종목
        # "005930", "000660",
    ],
    "monthly_ticker"  : None,       # 월봉 분석 종목코드 (예: "005930")
    "screening_count" : 50,         # 스크리닝 종목 수
    "send_alert"      : True,
}


# ════════════════════════════════════════════════════════════════════
#  유틸 함수
# ════════════════════════════════════════════════════════════════════

def is_trading_day(dt: date = None) -> bool:
    """오늘이 거래일(평일 + 공휴일 제외)인지 확인"""
    if dt is None:
        dt = date.today()
    # 주말
    if SCHEDULE_CONFIG["SKIP_WEEKEND"] and dt.weekday() >= 5:
        return False
    # 공휴일
    if SCHEDULE_CONFIG["SKIP_HOLIDAY"]:
        if dt.strftime("%Y-%m-%d") in KR_HOLIDAYS:
            return False
    return True

def is_month_end(dt: date = None) -> bool:
    """오늘이 해당 월의 마지막 거래일인지 확인"""
    if dt is None:
        dt = date.today()
    from datetime import timedelta
    next_day = dt + timedelta(days=1)
    # 다음날부터 거래일이 아닌 날을 건너뛰어 첫 거래일을 찾음
    check = next_day
    for _ in range(5):
        if is_trading_day(check):
            # 다음 거래일이 다른 달이면 오늘이 월말 마지막 거래일
            return check.month != dt.month
        check += timedelta(days=1)
    return False

def get_output_filename() -> str:
    """날짜 포함 출력 파일명 생성"""
    today = datetime.now().strftime("%Y%m%d")
    return f"월봉전략_{today}.xlsx"

def load_run_history() -> dict:
    hist_file = BASE_DIR / "run_history.json"
    try:
        with open(hist_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_run_history(history: dict):
    hist_file = BASE_DIR / "run_history.json"
    with open(hist_file, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def already_ran_today() -> bool:
    """오늘 이미 정상 실행되었는지 확인"""
    history = load_run_history()
    today = date.today().strftime("%Y-%m-%d")
    return history.get("last_success") == today


# ════════════════════════════════════════════════════════════════════
#  핵심 실행 함수
# ════════════════════════════════════════════════════════════════════

def run_analysis(force: bool = False, is_month_end_run: bool = False):
    """
    분석 실행 메인 함수
    force=True  → 거래일/중복 체크 건너뜀
    """
    now = datetime.now()
    today = now.date()

    log.info("=" * 55)
    log.info(f"  📈 월봉 매매 전략 자동 분석 시작")
    log.info(f"  날짜: {now.strftime('%Y-%m-%d %H:%M:%S')}")
    log.info(f"  월말 실행: {'✅' if is_month_end_run else '❌'}")
    log.info("=" * 55)

    # ── 거래일 체크 ─────────────────────────────────────────────────
    if not force:
        if not is_trading_day(today):
            log.info("  ⏭️  비거래일(주말/공휴일) → 건너뜀")
            return False
        if already_ran_today():
            log.info("  ⏭️  오늘 이미 실행 완료 → 건너뜀")
            return False

    # ── 메인 모듈 import ────────────────────────────────────────────
    try:
        import importlib
        mod = importlib.import_module("월봉종가매매전략_자동화_v2")
        importlib.reload(mod)   # 파일 수정 시 반영
    except ImportError:
        log.error("  ❌ 월봉종가매매전략_자동화_v2.py 파일을 찾을 수 없습니다!")
        log.error(f"     파일 위치: {BASE_DIR}")
        return False

    # ── 파라미터 조합 ────────────────────────────────────────────────
    params = dict(RUN_CONFIG)
    params["output"] = get_output_filename()

    # 월말 실행이면 스크리닝 범위 넓히기
    if is_month_end_run:
        params["screening_count"] = max(params.get("screening_count", 50), 100)
        log.info("  🗓️  월말 특별 실행: 스크리닝 100종목으로 확장")

    # ── 재시도 로직 ──────────────────────────────────────────────────
    last_err = None
    for attempt in range(1, SCHEDULE_CONFIG["RETRY_COUNT"] + 1):
        try:
            log.info(f"  🔄 실행 시도 {attempt}/{SCHEDULE_CONFIG['RETRY_COUNT']}")
            out_path = mod.main(**params)
            log.info(f"  ✅ 성공!  저장: {out_path}")

            # 성공 기록
            history = load_run_history()
            history["last_success"]    = today.strftime("%Y-%m-%d")
            history["last_run_time"]   = now.strftime("%Y-%m-%d %H:%M:%S")
            history["last_output"]     = str(out_path)
            history["total_runs"]      = history.get("total_runs", 0) + 1
            history["consecutive_ok"]  = history.get("consecutive_ok", 0) + 1
            history["consecutive_fail"]= 0
            save_run_history(history)
            return True

        except Exception as e:
            last_err = e
            log.warning(f"  ⚠️  시도 {attempt} 실패: {e}")
            if attempt < SCHEDULE_CONFIG["RETRY_COUNT"]:
                log.info(f"  ⏳ {SCHEDULE_CONFIG['RETRY_DELAY_SEC']}초 후 재시도...")
                time.sleep(SCHEDULE_CONFIG["RETRY_DELAY_SEC"])

    # 모든 재시도 실패
    log.error(f"  ❌ 모든 재시도 실패: {last_err}")
    history = load_run_history()
    history["last_fail_time"]    = now.strftime("%Y-%m-%d %H:%M:%S")
    history["last_error"]        = str(last_err)
    history["consecutive_ok"]    = 0
    history["consecutive_fail"]  = history.get("consecutive_fail", 0) + 1
    save_run_history(history)
    return False


def run_daily_job():
    """매일 정해진 시각에 실행되는 작업"""
    today = date.today()
    if is_month_end(today):
        log.info("  🗓️  [월말 감지] 월봉 종가 확정 후 특별 분석 실행")
        run_analysis(is_month_end_run=True)
    else:
        run_analysis()


def heartbeat():
    """주기적 헬스체크 로그"""
    history = load_run_history()
    last = history.get("last_success", "없음")
    runs = history.get("total_runs", 0)
    log.info(f"  💓 스케줄러 실행 중  |  마지막 성공: {last}  |  총 실행: {runs}회")


def send_test_alert():
    """알림 발송 테스트"""
    try:
        import importlib
        mod = importlib.import_module("월봉종가매매전략_자동화_v2")
        alert = mod.AlertManager()
        alert.add_signal("BUY",  "005930", "삼성전자",
                         price=55000, ma=54000, disparity=1.85, vol_ratio=420.0)
        alert.add_signal("SELL", "000660", "SK하이닉스",
                         price=124000, ma=131000)
        alert.add_signal("DOLBANJI", "035420", "NAVER", price=180000)
        alert.add_signal("PORT_SELL", "005935", "삼성전자우",
                         price=48000, ma=52000, pnl_pct=-7.7)

        # 쿨다운 무시하고 강제 발송
        for s in alert.pending:
            s["key"] = s["key"] + "_TEST"  # 테스트용 키

        log.info(f"\n  📣 테스트 알림 발송 (신호 {len(alert.pending)}건)")
        alert.flush()
    except Exception as e:
        log.error(f"  ❌ 테스트 실패: {e}")


# ════════════════════════════════════════════════════════════════════
#  스케줄러 메인 루프
# ════════════════════════════════════════════════════════════════════

def start_scheduler():
    daily_time = SCHEDULE_CONFIG["DAILY_TIME"]
    hb_min     = SCHEDULE_CONFIG["HEARTBEAT_MIN"]

    log.info("=" * 55)
    log.info("  🕐 스케줄러 시작")
    log.info(f"  매일 실행 시각: {daily_time}")
    log.info(f"  주말 건너뜀: {SCHEDULE_CONFIG['SKIP_WEEKEND']}")
    log.info(f"  공휴일 건너뜀: {SCHEDULE_CONFIG['SKIP_HOLIDAY']}")
    log.info(f"  다음 실행 예정: {date.today()} {daily_time} (거래일인 경우)")
    log.info("  종료: Ctrl+C")
    log.info("=" * 55)

    # 스케줄 등록
    schedule.every().day.at(daily_time).do(run_daily_job)
    schedule.every(hb_min).minutes.do(heartbeat)

    # 시작 시 즉시 헬스체크
    heartbeat()

    try:
        while True:
            schedule.run_pending()
            time.sleep(30)   # 30초마다 스케줄 체크
    except KeyboardInterrupt:
        log.info("\n  🛑 스케줄러 종료 (Ctrl+C)")


# ════════════════════════════════════════════════════════════════════
#  CLI 진입점
# ════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="월봉 매매 전략 자동 스케줄러")
    parser.add_argument("--now",   action="store_true", help="즉시 1회 실행")
    parser.add_argument("--test",  action="store_true", help="알림 테스트 발송")
    parser.add_argument("--force", action="store_true", help="거래일 체크 무시하고 강제 실행")
    parser.add_argument("--status",action="store_true", help="최근 실행 이력 출력")
    args = parser.parse_args()

    if args.status:
        h = load_run_history()
        print("\n📊 실행 이력")
        print(f"  마지막 성공: {h.get('last_success','없음')}")
        print(f"  마지막 실행: {h.get('last_run_time','없음')}")
        print(f"  총 실행 횟수: {h.get('total_runs',0)}회")
        print(f"  연속 성공:   {h.get('consecutive_ok',0)}회")
        print(f"  연속 실패:   {h.get('consecutive_fail',0)}회")
        if h.get('last_error'):
            print(f"  마지막 오류: {h['last_error']}")
    elif args.test:
        send_test_alert()
    elif args.now or args.force:
        run_analysis(force=True)
    else:
        start_scheduler()
