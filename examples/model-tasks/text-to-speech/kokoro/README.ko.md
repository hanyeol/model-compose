# 텍스트-음성 변환 예제 (Kokoro 82M)

이 예제는 hexgrad의 Kokoro 82M으로 로컬에서 음성을 합성합니다. CPU에서 실시간에 가까운 속도로 동작하는 오픈 가중치 TTS 모델이며, 표현 범위보다 자연스러운 운율에 초점을 둡니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- Kokoro 82M 실행에 충분한 자원 (권장: 4GB 이상 RAM)
- 최초 모델 다운로드(~330MB, 보이스 팩 추가)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 기본 미국 영어 여성 음성
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Hello from Kokoro, a compact on-device voice."}}' \
     -o output.wav

   # 다른 음성과 속도 지정
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "This line is read a bit faster, by a British male voice.", "voice": "bm_george", "speed": 1.15}}' \
     -o output.wav
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 합성할 `text` 입력
   - 필요 시 `voice` (예: `af_heart`, `am_michael`, `bf_emma`, `bm_george`) 또는 `speed` 변경
   - "Run Workflow" 클릭하면 `.wav` 파일을 받습니다

## 컴포넌트 설명

- **모델**: [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)
- **패밀리**: `kokoro` (custom 드라이버)
- **파라미터**: 8,200만 개 — CPU에서 실시간 실행 가능
- **샘플링 레이트**: 24 kHz
- **언어**: 영어 (미국 + 영국). 커뮤니티 보이스 팩으로 추가 언어 지원
- **라이선스**: Apache-2.0

### 입력 파라미터

| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `text` | text | — | 합성할 텍스트 |
| `voice` | text | `af_heart` | Kokoro 음성 ID (예: `af_bella`, `am_michael`, `bf_isabella`, `bm_george`) |
| `speed` | number | 1.0 | 발화 속도 배율. 1.0이 자연스러우며 높이면 더 빨리 낭독 |

### 음성 ID 명명 규칙

음성 ID는 `<억양><성별>_<이름>` 패턴을 따릅니다:

- 억양: `a` (미국 영어), `b` (영국 영어)
- 성별: `f` (여성), `m` (남성)
- 이름: 짧은 핸들 (예: `heart`, `bella`, `michael`, `george`)

비영어 음성을 포함한 전체 카탈로그는 Kokoro 모델 카드를 참조하세요.

## 팁

- **짧은 문장에 최적**: Kokoro는 대화 길이의 세그먼트에 강합니다. 문단 단위라면 문장 경계로 분할해 호출하고 결과를 이어 붙이세요.
- **발음 힌트**: 쉼표/마침표 등 문장부호를 자연스럽게 반영합니다. 명시적 IPA는 지원하지 않습니다.
- **GPU는 선택**: 배치 요청에서 지연을 줄이려면 `device: cuda`로 전환하세요. 단일 발화는 CPU에서도 실시간입니다.

## 문제 해결

- **음성 ID가 없음**: 알 수 없는 `voice`를 지정하면 드라이버가 사용 가능한 목록을 알려줍니다. 사용 중인 Kokoro 버전에 해당 음성이 포함되어 있는지 확인하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~330MB)와 보이스 팩 로드에 1분 정도 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **긴 입력에서 운율이 어색함**: 텍스트를 문장 단위 청크로 나눠 청크마다 워크플로를 호출하세요.
