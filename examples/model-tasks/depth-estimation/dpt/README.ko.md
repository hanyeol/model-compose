# 깊이 추정 예제 (DPT-Large)

이 예제는 Intel의 DPT-Large(Dense Prediction Transformer)를 사용해 입력 이미지로부터 단안 깊이 맵을 생성합니다. model-compose의 내장 depth-estimation 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- DPT-Large 실행에 충분한 자원 (권장: 8GB 이상 RAM, GPU 선호)
- 최초 모델 다운로드(~1.4GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/your/input-image.jpg" \
     -o depth.png
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 입력 이미지 업로드
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/input-image.jpg"}'
   ```

## 컴포넌트 설명

- **모델**: [Intel/dpt-large](https://huggingface.co/Intel/dpt-large)
- **아키텍처**: `dpt` (Dense Prediction Transformer, ViT-Large 백본 + DPT 헤드, ~343M 파라미터)
- **접근 방식**: MIX-6(140만 장)으로 학습된 트랜스포머 기반 단안 깊이 추정
- **출력**: 단일 채널 상대 깊이 맵. 기본은 가까운 픽셀이 밝음
- **라이선스**: Apache-2.0

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 RGB 이미지 (JPEG, PNG 등) |

### 출력

그레이스케일 깊이 맵 이미지입니다. "먼 픽셀이 밝음" 규약을 사용하는 ControlNet depth 모델에 전달하려면 컴포넌트 액션에 `invert: true`를 설정해 극성을 반전시키세요.

## 팁

- **ControlNet depth**: 기본 출력(가까울수록 밝음)은 대부분의 Stable Diffusion ControlNet depth 모델에 `invert: false`로 매칭됩니다. 반대 규약을 쓰는 모델에만 플래그를 반전하세요.
- **더 작은 변형**: VRAM이 부족하면 `Intel/dpt-hybrid-midas` (하이브리드 DPT 백본)를 사용하세요.
- **최신 대안**: 더 선명한 경계와 강한 제로샷 일반화를 원한다면 자매 디렉터리의 Depth Anything V2 예제를 고려하세요.
- **해상도**: DPT-Large는 내부적으로 입력을 384x384로 리사이즈합니다. 아주 큰 이미지를 넣어도 품질 이득 없이 대역폭만 낭비됩니다.

## 문제 해결

- **평평하거나 흐릿한 깊이**: 입력이 자연스러운 RGB 사진인지 확인하세요. DPT는 순수 라인아트나 극단적인 양식화 이미지에 약합니다.
- **첫 요청이 느림**: 최초 가중치 다운로드(~1.4GB)와 로드에 1분 정도 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: 하이브리드 변형(`Intel/dpt-hybrid-midas`)으로 교체하거나 GPU 선택을 제거해 CPU에서 실행하세요.
