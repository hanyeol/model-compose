# 스크린샷-투-텍스트 예제 (Pix2Struct)

이 예제는 Google의 Pix2Struct를 사용해 스크린샷, 차트, UI를 구조화된 텍스트로 변환합니다. model-compose의 내장 image-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- Pix2Struct base 실행에 충분한 자원 (권장: 6GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~1.1GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/screenshot.png"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 스크린샷, 차트, UI 이미지 업로드
   - 필요하면 짧은 `prompt` 입력 (Pix2Struct는 이를 이미지 상단 헤더로 렌더링)
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/screenshot.png"}'
   ```

## 컴포넌트 설명

- **모델**: [google/pix2struct-base](https://huggingface.co/google/pix2struct-base)
- **아키텍처**: `pix2struct` (ViT 인코더 + T5 계열 디코더, screenshot-to-HTML로 사전학습)
- **파라미터**: ~282M
- **접근 방식**: OCR 없이 이미지를 직접 읽고 구조화 텍스트를 생성. 프롬프트는 이미지 헤더로 렌더링되어 모델이 "읽는" 형태로 동작
- **라이선스**: Apache-2.0

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 스크린샷, 차트, UI 이미지 |
| `prompt` | text | 아니오 | 선택 사항. `"Answer the following question: ..."`처럼 작성하면 이미지 헤더로 렌더링됨 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | Pix2Struct가 생성한 구조화 텍스트 |

## 팁

- **태스크 특화 체크포인트**: base 체크포인트는 일반 사전학습입니다. 실무에서는 파인튜닝된 체크포인트를 선택하세요:
  - `google/pix2struct-chartqa-base` — 차트 질의응답
  - `google/pix2struct-docvqa-base` — 문서 VQA
  - `google/pix2struct-infographics-vqa-base` — 인포그래픽 VQA
  - `google/pix2struct-screen2words-base` — 스크린샷 요약
- **헤더 프롬프트**: 다른 VLM과 달리 Pix2Struct는 프롬프트를 이미지 상단에 그려 넣어 소비합니다. 프롬프트는 짧고 태스크 형태로 작성하세요.
- **이미지 종횡비**: 웹페이지/채팅 로그처럼 긴 세로 스크린샷을 그대로 처리합니다. 타일링할 필요 없습니다.

## 문제 해결

- **실사 태스크에서 빈 출력 / HTML 스타일 출력**: `pix2struct-base` 상태일 가능성이 큽니다. 태스크 특화 파인튜닝으로 교체하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~1.1GB)와 로드에 약 1분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **자연 사진에서 글자가 뒤섞임**: Pix2Struct는 렌더링된 페이지로 사전학습되어 자연 사진에는 약합니다. 장면 캡션에는 BLIP-2 또는 GIT를 사용하세요.
