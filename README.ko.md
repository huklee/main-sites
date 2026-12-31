<div align="center">
  <h1>main-sites</h1>
  <p><strong>내 localhost에도 홈 화면이 필요해요.</strong><br>돌리는 서비스는 전부 한 번에 열고, 죽은 서비스는 빨간 점으로 알아채요.</p>
  <p>
    <img src="https://img.shields.io/badge/platform-macOS-lightgrey?style=flat" alt="플랫폼: macOS">
    <img src="https://img.shields.io/badge/Python-3.9-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.9">
    <img src="https://img.shields.io/badge/license-MIT-blue?style=flat" alt="라이선스: MIT">
    <img src="https://img.shields.io/badge/dependencies-none-lightgrey?style=flat" alt="파이썬 의존성 없음">
  </p>
  <p><a href="README.md">English</a> · <b>한국어</b></p>
  <p>
    <a href="#기능">기능</a> ·
    <a href="#스크린샷">스크린샷</a> ·
    <a href="#시작하기">시작하기</a> ·
    <a href="#사용법">사용법</a> ·
    <a href="#작동-방식">작동 방식</a> ·
    <a href="docs/reference.md">참고 문서 (영어)</a>
  </p>
</div>

위키가 8453번이었나, 8454번이었나? 아니, 켜져 있기는 한가?

main-sites는 Mac에 쌓인 웹 서비스를 폰 홈 화면 같은 한 페이지로 바꿔줘요. 1분마다 모든 서비스의 문을 두드려 보니까, 서버가 꺼진 걸 누르기 전에 알 수 있어요. 아이콘을 고를 필요도 없어요. 각 서비스의 최근 화면이 그대로 아이콘이 되거든요.

<p align="center">
  <img src="docs/screenshots/main.webp" width="100%" alt="서비스 아이콘 9개와 즐겨찾기가 있는 홈 화면. 하나는 꺼짐으로 표시됨">
</p>

> [!NOTE]
> Mac 한 대에서 쓰려고 만든 개인 프로젝트예요. 화면은 한국어이고 로그인 기능이 없어요.

## 기능

- **포트 번호는 잊으세요**: 모든 서비스가 한 페이지의 아이콘이 돼요. 데스크톱에서도, 폰에서도요.
- **죽은 서비스가 바로 보여요**: 60초마다 각 주소에 실제로 접속하고 인증서까지 확인해요. 답이 없으면 빨간 점.
- **아이콘이 알아서 그려져요**: 켜져 있는 서비스의 화면을 30분마다 새로 찍어요.
- **자세한 건 궁금할 때만**: 설명, 응답 시간, 오류는 접힌 목록에서 기다려요.
- **한 번 저장하면 어디서나**: 즐겨찾는 웹 페이지와 파일 경로가 모든 기기에 보여요.
- **`pip install` 할 게 없어요**: 파이썬 파일 하나와 표준 라이브러리면 끝이에요.

## 스크린샷

**주머니 속 홈 서버: 아이콘을 누르거나, 목록을 펼쳐 다들 잘 있는지 확인해요**

<img src="docs/screenshots/phones.webp" width="100%" alt="폰 너비 화면 두 개: 아이콘과 즐겨찾기, 설명과 응답 시간을 펼친 목록">

## 시작하기

### 필요한 것

- macOS (캡처한 화면의 크기를 줄일 때 `sips`를 써요)
- Python 3. Apple 명령어 도구에 들어 있는 3.9.6으로 테스트했어요
- 아이콘용 [Google Chrome](https://www.google.com/chrome/). 없으면 이름의 첫 글자가 보여요

### 설치

```bash
git clone https://github.com/huklee/main-sites.git
cd main-sites

# 내 서비스 목록 (Git이 무시해요)
cp services.example.json services.json
```

그다음 `services.json`의 항목을 본인 서비스로 바꾸세요.

### 실행

```bash
/usr/bin/python3 server.py   # http://127.0.0.1:58400/ 을 여세요
```

이 주소는 이 Mac에서만 열려요. 다른 기기에서도 보려면 앞에 리버스 프록시를 두세요. 로그인이 없으니 사설 네트워크 안에서만 쓰세요.

## 사용법

1. **서비스 추가.** `services.json`에 항목을 추가하세요. 목록은 재시작 없이 바뀌고, 상태는 1분 안에, 아이콘은 다음 캡처 때 나와요.

   ```json
   {
     "id": "notes",
     "name": "Notes",
     "category": "Documents",
     "description": "Quick notes and lists",
     "url": "http://127.0.0.1:3000/"
   }
   ```

2. **바로 확인.** **다시 확인**을 누르면 상태와 아이콘을 새로 고쳐요.
3. **자세히 보기.** **서비스 설명과 상태**를 펼치세요.
4. **즐겨찾기 저장.** **+ 추가**를 눌러 주소를 입력하거나, **📋 클립보드**로 복사해 둔 주소를 넣으세요. 저장한 파일 경로를 누르면 경로가 복사돼요.

페이지 맨 위 이름은 `services.json`의 `title`이에요.

## 작동 방식

| 단계 | 하는 일 | 위치 |
|---|---|---|
| 목록 | 요청이 올 때마다 서비스 목록을 읽어요 | `services.json` |
| 확인 | 각 주소에 접속해요. 500 미만 응답은 정상으로 봐요 | `server.py`의 `check()` |
| 아이콘 | 화면 없는 Chrome으로 찍고 크기를 줄여요 | `server.py`의 `screenshot()` |
| 페이지 | 아이콘, 상태, 즐겨찾기를 그려요 | `static/index.html` |

### 내 데이터

서비스 목록은 `services.json`에, 즐겨찾기와 캡처한 화면과 로그는 `data/`에 있고, 둘 다 Git이 무시해요. `services.json`과 `data/favorites.json`을 백업하세요. 나머지는 다시 만들어져요. 서버는 목록에 적거나 저장한 주소에만 접속해요. 저장한 페이지의 미리보기 이미지는 브라우저가 그 사이트에서 직접 불러와요.

## 문서

- [참고 문서](docs/reference.md) (영어): 서비스 항목, 설정, 확인 방식, 저장 파일, HTTP 주소

## 개발

### 폴더 구조

```
bin/      로그를 data/에 남기는 실행 스크립트
docs/     참고 문서와 스크린샷
static/   페이지
tests/    작은 로컬 서버를 띄우는 테스트
```

### 테스트

```bash
/usr/bin/python3 -m unittest tests/test_server.py
```

## 크레딧

- 스크린샷의 서비스, 이름, 파일은 지어낸 거예요. Python 로고는 [Python Software Foundation](https://www.python.org/psf/trademarks/)의 상표이고, 저장한 페이지의 미리보기로 나와요.

## 라이선스

[MIT](LICENSE)
