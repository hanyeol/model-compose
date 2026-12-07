# SigLIP 텍스트 임베딩 예제

이 예제는 구글의 SigLIP(Sigmoid Loss for Language-Image Pre-training) 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. SigLIP은 CLIP의 소프트맥스 대조 손실을 시그모이드 손실로 대체하여 동일 규모에서 더 나은 제로샷 및 검색 성능을 보이는 경우가 많습니다. CLIP처럼 텍스트 인코더와 이미지 인코더가 동일한 임베딩 공간을 공유하므로 크로스모달 검색에 활용할 수 있습니다.

## 사전 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 임베딩 모델 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- 최초 모델 다운로드를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로우 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "a photo of a cat"}}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "a photo of a cat"}'
   ```

## 컴포넌트 세부사항

- **계열**: SigLIP (Google)
- **저장소**: [google/siglip-base-patch16-256](https://huggingface.co/google/siglip-base-patch16-256)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 64 토큰
- **언어**: 영어 (주로)
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

SigLIP은 64 토큰이라는, CLIP(77)보다도 더 엄격한 텍스트 길이 제한을 가집니다. SigLIP 이미지 임베딩과 함께 사용할 때는 `a photo of ...`, `a diagram of ...` 같이 간결하고 사실적인 캡션을 사용하세요. 다국어가 필요하면 Hub의 SigLIP 2 또는 mSigLIP 체크포인트를 고려하세요.

## 문제 해결

- **입력이 예상과 다르게 잘림**: 입력은 64 토큰으로 제한되므로 임베딩 전에 긴 텍스트를 줄이세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~600MB) 및 로딩에 1분 정도 걸릴 수 있습니다.
- **긴 문서에서 검색 품질이 낮음**: SigLIP은 캡션 형식 텍스트용으로 설계되었습니다. 장문 검색에는 텍스트 전용 임베딩 모델을 사용하세요.
