# Image-Text-to-Text 예제 (Reka Edge)

이 예제는 엣지/모바일 배포를 위해 설계된 Reka AI의 비전-언어 모델 `RekaAI/reka-edge-2603`을 model-compose의 내장 image-text-to-text 태스크로 실행합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 최신 소비자용 GPU (일반적으로 6-12GB VRAM이면 충분); Apple Silicon에서도 동작하며 CPU에서는 처리량이 낮음
- 최초 모델 다운로드를 위한 인터넷 연결

### Trust Remote Code

Reka의 edge VLM은 비전 인코더, 프로젝터, 언어 모델 클래스가 올바르게 구성되도록 `auto_map` 아래에 커스텀 모델링 코드를 포함합니다. compose 파일의 `model` 블록에서 `trust_remote_code: true`를 활성화합니다. 신뢰할 수 있는 리포지토리에만 사용하세요.

### 아키텍처 설정

model-compose의 HuggingFace 아키텍처 enum에는 Reka edge VLM 전용 항목이 없어 `architecture: auto`를 사용합니다. 드라이버는 리포지토리를 `AutoModelForImageTextToText`로 라우팅하여 리포지토리 config에 선언된 커스텀 클래스를 사용합니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=Describe what you see and read any visible text."
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 후 `prompt` 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is in this picture?"}'
   ```

## 컴포넌트 설명

- **모델**: [RekaAI/reka-edge-2603](https://huggingface.co/RekaAI/reka-edge-2603)
- **개발사**: Reka AI
- **타깃 배포**: 엣지 및 모바일 기기 — 제한된 하드웨어에서 저지연 추론을 위해 튜닝
- **아키텍처**: `auto` (`AutoModelForImageTextToText`로 라우팅, 커스텀 클래스는 `auto_map`으로 선언)
- **기능**: 시각 질의응답, 이미지 캡셔닝, 온디바이스용 경량 멀티모달 챗
- **라이선스**: HuggingFace 모델 카드를 참조

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (PNG, JPEG 등) |
| `prompt` | text | 예 | 이미지에 대한 지시 또는 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 이미지에 기반한 모델 응답 |

## 팁

- **엣지 배포**: Reka edge VLM은 모디스트한 메모리·지연 예산에서 동작하도록 튜닝되어 있어, 데이터센터 가속기 대신 노트북, 키오스크, 모바일 백엔드에서 멀티모달 추론이 필요할 때 적합합니다.
- **양자화 친화적**: 모델 자체가 이미 작기 때문에 8-bit 양자화로도 품질 손실이 크지 않아, VRAM 예산을 더 줄이고 싶을 때 유용합니다.
- **프롬프트 스타일**: `"List the objects on the table."`처럼 짧고 명시적인 프롬프트가 길게 열린 에세이보다 성능이 좋은 경향이 있습니다.
- **스케일업**: 엣지 체크포인트가 유스케이스에 부족하다면 형제 예제의 Qwen2.5-VL-3B 또는 LlaVA-Next-Mistral-7B 같은 중형 VLM을 고려하세요.

## 문제 해결

- **`trust_remote_code` 프롬프트/오류**: compose 파일의 `model` 블록에 `trust_remote_code: true`가 설정되어 있는지 확인하세요 (이 예제는 이미 설정됨).
- **메모리 부족**: 업로드 전에 이미지 해상도를 낮추거나 8-bit 양자화를 활성화하거나 CPU로 전환하세요.
- **첫 요청이 느림**: 초기 가중치 다운로드와 커스텀 코드 로드에 잠시 시간이 걸리며, 이후 실행은 캐시를 재사용합니다.
- **출력 잘림**: `max_output_length`를 늘리세요 (여기 기본값은 512).
