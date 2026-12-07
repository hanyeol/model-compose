# GUI Agent 예제 (UI-TARS 1.5 7B)

이 예제는 GUI 자동화 및 에이전트 기반 컴퓨터 조작 태스크를 위해 설계된 ByteDance의 비전-언어 모델 `ByteDance-Seed/UI-TARS-1.5-7B`을 실행합니다. 스크린샷과 자연어 지시를 받아 에이전트가 제안하는 다음 액션을 반환하며, model-compose의 내장 image-text-to-text 태스크로 로컬에서 실행됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 7B VLM에는 16GB 이상 VRAM GPU 권장 (양자화를 켜면 더 작은 카드도 가능)
- 최초 모델 다운로드를 위한 인터넷 연결

### 아키텍처 설정

model-compose의 HuggingFace 아키텍처 enum에는 UI-TARS 전용 항목이 없어 `architecture: auto`를 사용합니다. 드라이버는 리포지토리를 `AutoModelForImageTextToText`로 라우팅하여 리포지토리 config에 선언된 processor/model 클래스를 선택합니다.

### 유스케이스: GUI 자동화

UI-TARS는 데스크톱, 모바일, 웹의 GUI 스크린샷을 해석하고 그라운드된 액션(클릭, 타이핑, 스크롤, 드래그, 상위 레벨 내비게이션)을 출력하도록 학습되었습니다. 실제 애플리케이션을 구동하는 에이전트 루프의 구성 요소입니다:

1. 대상 환경에서 스크린샷을 캡처
2. 스크린샷과 사용자 목표를 프롬프트로 전송
3. 모델의 액션 제안을 파싱하여 환경에서 실행
4. 다음 스크린샷을 캡처하고 반복

이 예제는 2단계 — 1회성 추론에 초점을 둡니다. 이를 외부 제어 루프(자동화 도구, RPA 프레임워크, 브라우저 드라이버)로 감싸는 것은 통합자의 몫입니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/screenshot.png" \
     -F "input[prompt]=The user wants to compose a new email. What is the next action?"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - GUI 스크린샷 업로드 후 목표 지향형 `prompt` 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/screenshot.png", "prompt": "Click the Send button."}'
   ```

## 컴포넌트 설명

- **모델**: [ByteDance-Seed/UI-TARS-1.5-7B](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B)
- **개발사**: ByteDance Seed
- **대략적인 파라미터 수**: 약 80억 (7B 클래스)
- **아키텍처**: `auto` (`AutoModelForImageTextToText`로 라우팅)
- **특화 분야**: 데스크톱·웹·모바일 UI에 걸친 GUI 이해 및 액션 생성
- **라이선스**: HuggingFace 모델 카드를 참조

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | GUI 스크린샷 (PNG 권장, JPEG도 가능) |
| `prompt` | text | 예 | 에이전트 지시, 사용자 목표 또는 화면에 대한 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 모델이 제안한 액션, 그라운드된 응답 또는 화면 설명 |

## 팁

- **스크린샷 품질**: 네이티브 해상도 캡처를 사용하세요. 고DPI 화면을 과도하게 축소하면 작은 UI 타겟이 가려질 수 있습니다.
- **액션 스키마**: UI-TARS는 액션을 텍스트로 출력합니다. 하위 코드에서 좌표나 액션명을 정규식으로 파싱할 수 있습니다. 엄격한 포맷이 필요하다면 프롬프트에 기대 포맷을 명시하세요.
- **결정론적 응답**: 에이전트 루프에서는 `do_sample: false`를 강력히 권장합니다. 에이전트는 재현 가능한 결정이 필요합니다.
- **루프 통합**: 이 컴포넌트를 스크린샷 캡처 잡과 액션 실행 잡 (예: `pyautogui`, Playwright, Android MCP 서버)과 짝지어 루프를 완성하세요.

## 문제 해결

- **메모리 부족**: 컴포넌트에 4-bit 또는 8-bit 양자화를 활성화하거나, 더 작은 형제 체크포인트가 있다면 그쪽으로 전환하세요.
- **첫 요청이 느림**: 7B 가중치는 초기 다운로드와 로드에 시간이 걸리며, 이후 실행은 캐시를 재사용합니다.
- **애매하거나 틀린 액션**: 프롬프트를 더 구체적으로 작성하세요 — 사용자 목표와 현재 화면의 맥락을 명시적으로 기술하세요.
- **출력 잘림**: `max_output_length`를 늘리세요 (여기 기본값은 512).
