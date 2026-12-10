---
name: gpt-image
description: 사용자가 "그림은 GPT로"라고 하거나 GPT·Codex로 그림/이미지를 그려달라고 할 때 사용. ChatGPT 계정으로 로그인한 Codex CLI로 그림 한 장을 만들어 현재 폴더의 images 폴더에 세로·가로·정사각 비율로 저장한다.
---

# 그림은 GPT로 (Codex 그림 그리기)

## 순서

1. **준비 확인** (처음 한 번)
   - `codex --version` 이 안 되면: `npm i -g @openai/codex`
   - `codex login status` 가 로그인 안 됨이면: 사용자에게 아래처럼 쉬운 말로 안내한다.
     - 자기 컴퓨터(Codex 앱 설치된 곳)라면 대개 이미 로그인돼 있음.
     - 아니면 `codex login --device-auth` 를 실행해 나온 주소와 코드를 사용자에게 보여주고, 브라우저에서 ChatGPT 계정으로 승인해 달라고 한다.

2. **비율 고르기**: 사용자 말에서 `세로` / `가로` / `정사각` 을 찾는다. 없으면 한 번 물어보고, 답이 없으면 정사각.

3. **그리기** (현재 폴더에서 실행 → `./images/` 에 저장, 폴더 없으면 자동 생성)
   ```bash
   python3 .claude/skills/gpt-image/draw.py "그림 설명" --ratio 세로 --name 짧은-영문-이름
   ```
   - 스크립트가 알아서 하는 것:
     - `codex exec ... < /dev/null` 과 같은 방식으로 실행(멈춤 방지)
     - ChatGPT 계정에서 모델 에러가 나면 다른 모델로 바꿔 재시도, 된 모델은 `.working-model` 에 기억
     - 세로·가로 비율을 그림 설명 문장 안에 넣음
     - 결과 비율이 다르면 **늘리지 않고 가운데를 잘라서** 맞춤 (세로 2:3, 가로 3:2, 정사각 1:1)
   - 시간이 몇 분 걸릴 수 있으니 timeout 은 넉넉히(10분 이상).

4. **보여주기**: 저장된 파일을 Read 도구로 열어 확인하고, 사용자에게 파일 경로와 함께 보여준다.

## 막혔을 때

- `auth.openai.com` / `chatgpt.com` 접속이 막힘(403) → 클라우드 세션이면 네트워크 허용이 필요. 사용자에게 "OpenAI 주소를 열어주는 승인"이 필요하다고 쉬운 말로 알린다.
- "그림 파일을 찾지 못했어요" → Codex 출력에 그림 기능 관련 에러가 있는지 보고, `codex features list | grep image_generation` 이 true 인지 확인.
- 모델 목록(`FALLBACK_MODELS`)의 이름은 Codex 버전마다 다를 수 있음 → 에러 메시지에 나온 지원 모델 이름으로 고친다.
