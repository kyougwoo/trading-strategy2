# 📈 월봉 종가 매매 전략 자동화 시스템

> **코스피200 · 코스닥150 종목을 201일 이동평균선 기준으로 자동 스크리닝하고,  
> 카카오톡 · 이메일로 매매 신호를 알림 발송하는 풀스택 투자 자동화 도구**

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-red?logo=streamlit)](https://streamlit.io)
[![pykrx](https://img.shields.io/badge/pykrx-KRX%20공식-green)](https://github.com/sharebook-kr/pykrx)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📱 라이브 데모

> Streamlit Cloud에 배포 후 아래 URL로 접속 가능  
> `https://your-app-name.streamlit.app`

---

## ✨ 주요 기능

| 기능 | 설명 |
|------|------|
| 📋 **종목 스크리닝** | 코스피200 + 코스닥150 최대 100종목 실시간 분석 |
| 📊 **월봉 분석** | 12개월 이동평균선 기준 매매 신호 탐지 |
| 🔎 **돌반지 패턴** | 돌파 → 지지 → 반등 3단계 자동 감지 |
| 💼 **포트폴리오** | 보유 종목 실시간 손익 · 201일선 매도 판단 |
| 📱 **카카오톡 알림** | 매매 신호 발생 시 카카오톡 자동 발송 |
| 📧 **이메일 알림** | Gmail SMTP 연동 자동 이메일 발송 |
| 🕐 **자동 스케줄러** | 매일 16:05 장 마감 후 자동 분석 실행 |
| 📲 **모바일 최적화** | 스마트폰 홈화면 앱처럼 사용 가능 |

---

## 📐 매매 전략 원칙

```
🟢 매수 조건 (3가지 모두 충족)
   ① 종가 ≥ 201일 이동평균선
   ② 이격도 ≤ 10%  (과열 방지)
   ③ 당일 거래량 ≥ 30일 평균 거래량의 300%

🔴 매도 조건
   ① 월봉 종가가 201일선 하향 이탈 → 즉시 전량 매도

📅 매매 시점
   매월 말일 종가 확인 후 다음 달 첫 거래일 시가 매수/매도
```

---

## 🗂️ 파일 구조

```
trading-strategy/
│
├── 📱 app_mobile.py              ← 모바일 최적화 웹앱 (메인 추천)
├── 🖥️  app.py                    ← 기본 웹앱
├── 🤖 월봉종가매매전략_자동화_v2.py  ← 분석 엔진 + 알림 기능
├── 🤖 월봉종가매매전략_자동화.py     ← 분석 엔진 (기본)
├── 🕐 스케줄러.py                 ← 자동 실행 스케줄러
├── 🪟 스케줄러_실행.bat            ← Windows 실행 스크립트
├── 🐧 스케줄러_실행.sh             ← macOS/Linux 실행 스크립트
├── 📦 requirements.txt           ← 패키지 목록
├── 📊 월봉전략_v2_샘플결과.xlsx    ← 분석 결과 샘플
└── 📖 README.md                  ← 이 파일
```

---

## 🚀 빠른 시작

### 1️⃣ 저장소 복제

```bash
git clone https://github.com/YOUR_USERNAME/trading-strategy.git
cd trading-strategy
```

### 2️⃣ 패키지 설치

```bash
pip install -r requirements.txt
```

### 3️⃣ 웹앱 실행

```bash
# 모바일 최적화 버전 (권장)
streamlit run app_mobile.py

# 기본 버전
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 접속  
스마트폰에서는 같은 WiFi 연결 후 `http://PC_IP:8501` 접속

### 4️⃣ 자동 스케줄러 실행

```bash
# Python 직접 실행
python 스케줄러.py

# 즉시 테스트 실행
python 스케줄러.py --now

# 알림 테스트
python 스케줄러.py --test

# 실행 기록 확인
python 스케줄러.py --status
```

---

## ⚙️ 설정 방법

### 📱 카카오톡 알림 설정

1. [Kakao Developers](https://developers.kakao.com) 접속 → 로그인
2. **내 애플리케이션 → 앱 만들기** (앱 이름: 예) 매매알림)
3. **카카오 로그인 활성화** → Redirect URI: `https://example.com/callback`
4. **도구 → REST API 테스터** → 카카오 로그인으로 토큰 발급
5. 발급된 **Access Token**을 `app_mobile.py` 상단에 입력:

```python
KAKAO_TOKEN = "여기에_액세스_토큰_입력"
```

### 📧 Gmail 알림 설정

1. Gmail → **계정 → 보안 → 2단계 인증** 활성화
2. **앱 비밀번호** 생성 (16자리) → 메일/Windows 선택
3. `app_mobile.py` 상단에 입력:

```python
EMAIL_SENDER = "your@gmail.com"      # 보내는 Gmail
EMAIL_PW     = "xxxx xxxx xxxx xxxx" # 16자리 앱 비밀번호
EMAIL_TO     = "receive@email.com"   # 받는 이메일
```

### 💼 보유 종목 포트폴리오 설정

```python
DEFAULT_PORTFOLIO = [
    {"종목코드": "005930", "매수가": 70000,  "수량": 100},  # 삼성전자
    {"종목코드": "000660", "매수가": 130000, "수량": 50},   # SK하이닉스
]
```

---

## 🌐 Streamlit Cloud 무료 배포

### 1단계 — GitHub 저장소 준비

필수 파일이 저장소에 있어야 합니다:
- `app_mobile.py` (또는 `app.py`)
- `requirements.txt`

### 2단계 — Streamlit Cloud 접속

1. [share.streamlit.io](https://share.streamlit.io) → **GitHub로 로그인**
2. **New app** 클릭

### 3단계 — 배포 설정

```
Repository  : YOUR_USERNAME/trading-strategy
Branch      : main
Main file   : app_mobile.py
App URL     : your-app-name  (원하는 이름)
```

4. **Deploy!** 클릭 → 1~3분 후 자동 배포 완료

### 접속 URL

```
https://your-app-name.streamlit.app
```

---

## 🗓️ 자동 실행 스케줄러

### Windows 작업 스케줄러

1. **작업 스케줄러** 실행 (`Win+R` → `taskschd.msc`)
2. **기본 작업 만들기** 클릭
3. 설정:
   - 이름: `월봉 매매 전략`
   - 트리거: **매일** 오후 4시 5분
   - 작업: 프로그램 시작 → `python.exe`
   - 인수: `C:\trading\스케줄러.py --now`

또는 `스케줄러_실행.bat` 파일을 더블클릭하면 바로 실행됩니다.

### macOS / Linux (cron)

```bash
# crontab 편집
crontab -e

# 매일 오후 4시 5분 자동 실행 (월~금)
5 16 * * 1-5 cd ~/trading && python3 스케줄러.py --now >> logs/cron.log 2>&1
```

### 스케줄러 스마트 기능

- ✅ 주말(토·일) 자동 건너뜀
- ✅ 한국 공휴일(2025~2026) 자동 건너뜀
- ✅ 월말에는 종목 수 자동 확장 (30 → 100)
- ✅ 오류 발생 시 최대 3회 자동 재시도
- ✅ 실행 결과 `run_history.json`에 기록

---

## 📊 분석 결과 예시

### 스크리닝 결과

| 종목코드 | 종목명 | 현재가 | 201일선 | 이격도 | 거래량비율 | 판정 |
|--------|------|------|--------|------|---------|-----|
| 035420 | NAVER | 254,500 | 239,506 | 6.3% | 289% | 🔶 거래량부족 |
| 005930 | 삼성전자 | 216,500 | 94,711 | 128.6% | 167% | 🔷 이격과다 |

### 돌반지 패턴

```
종목명      1단계(돌파)  2단계(지지)  3단계(반등)  종합
─────────────────────────────────────────────────────
NAVER         ✅           ✅           ❌        🔶 반등대기
삼성전자       ✅           ✅           ✅        🏆 완성
```

---

## 🔔 알림 메시지 예시

### 카카오톡

```
📈 월봉 매매 전략 알림
02/28 16:05
────────────────────
🟢 매수후보
NAVER (035420)
현재가 254,500원 · 이격도 6.3%

🏆 돌반지 완성
삼성전자 (005930)
3단계 패턴 완성 → 매수 진입 검토
```

---

## 🛠️ 기술 스택

| 구분 | 기술 |
|------|------|
| **데이터** | pykrx (KRX 한국거래소 공식) |
| **분석** | pandas, numpy |
| **웹앱** | Streamlit |
| **차트** | Plotly |
| **알림** | Kakao API, Gmail SMTP |
| **스케줄러** | schedule, Python |
| **배포** | Streamlit Community Cloud |

---

## ❓ 자주 묻는 질문

**Q. 스크리닝 실행이 오래 걸려요**  
A. 종목 수가 많을수록 시간이 걸립니다. 슬라이더를 10~30종목으로 줄여서 테스트해 보세요.

**Q. pykrx 데이터가 늦게 업데이트 돼요**  
A. KRX 데이터는 당일 장 마감(15:30) 후 약 30분 뒤에 업데이트됩니다. 16:05 이후에 실행을 권장합니다.

**Q. Streamlit Cloud에서 앱이 잠들어요**  
A. 무료 플랜은 7일 미접속 시 절전 모드로 전환됩니다. 접속하면 약 30초 후 다시 깨어납니다.

**Q. 카카오 알림이 안 와요**  
A. 토큰 만료(30일) 여부를 확인하세요. Kakao Developers에서 토큰을 갱신해 주세요.

---

## ⚠️ 투자 유의사항

> 이 프로그램은 **투자 참고 자료**로만 활용하세요.  
> 모든 투자 결정과 손익에 대한 책임은 본인에게 있습니다.  
> 과거 데이터 기반의 전략은 미래 수익을 보장하지 않습니다.

---

## 📜 라이선스

MIT License — 자유롭게 사용, 수정, 배포 가능합니다.

---

## 🙏 사용 라이브러리

- [pykrx](https://github.com/sharebook-kr/pykrx) — 한국 주식 데이터
- [Streamlit](https://streamlit.io) — 웹앱 프레임워크
- [Plotly](https://plotly.com) — 인터랙티브 차트
- [pandas](https://pandas.pydata.org) — 데이터 처리
