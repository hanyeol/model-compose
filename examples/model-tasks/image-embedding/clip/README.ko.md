# 이미지 임베딩 예제 (CLIP ViT-B/32)

이 예제는 OpenAI의 CLIP ViT-B/32를 사용해 로컬에서 이미지 임베딩을 생성합니다. CLIP의 이미지 임베딩은 CLIP의 텍스트 임베딩과 동일한 잠재 공간을 공유하므로 이미지-텍스트 검색, 제로샷 분류, 멀티모달 인덱싱에 그대로 활용할 수 있습니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- CLIP ViT-B/32 실행에 충분한 자원 (권장: 4GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~600MB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg"}'
   ```

## 컴포넌트 설명

- **모델**: [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- **아키텍처**: `clip` (ViT-B/32 이미지 타워 + 텍스트 타워, 공유 512-d 잠재 공간)
- **출력 차원**: 512
- **입력 해상도**: 224x224 (자동 리사이즈)
- **라이선스**: MIT

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 기본적으로 L2 정규화된 512차원 부동소수점 배열 |

## 팁

- **이미지-텍스트 매칭**: 동일한 `openai/clip-vit-base-patch32` 체크포인트로 생성한 텍스트 임베딩과 짝지어 코사인 유사도를 계산하면 제로샷 정합 점수가 됩니다.
- **더 큰 변형**: 더 높은 재현율이 필요하면 `openai/clip-vit-large-patch14` (768차원) 또는 `laion/CLIP-ViT-H-14-laion2B-s32B-b79K` (1024차원)을 사용하세요.
- **정규화**: 코사인 유사도 기반 검색에는 `normalize: true`를 유지하고, 원시 projection 활성화 값이 필요할 때만 `false`로 설정하세요.

## 문제 해결

- **메모리 부족**: CLIP B/32는 매우 작습니다. OOM이 발생한다면 동일 compose 파일에 함께 상주하는 다른 컴포넌트가 있는지 확인하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~600MB)와 로드에 1분 정도 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **동일 도메인 쌍의 유사도가 낮음**: CLIP 이미지 임베딩을 반드시 같은 체크포인트의 CLIP *텍스트* 임베딩과 비교하는지 확인하세요. 모델 간 임베딩은 호환되지 않습니다.
