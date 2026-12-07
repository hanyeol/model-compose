# 이미지 임베딩 예제 (SigLIP base)

이 예제는 Google의 SigLIP(Sigmoid Loss for Language-Image Pre-training) base 모델(patch16, 해상도 256)을 사용해 로컬에서 이미지 임베딩을 생성합니다. SigLIP은 sigmoid 쌍별 손실과 학습 시의 더 큰 유효 배치 크기 덕분에 동일 크기의 CLIP보다 제로샷 분류 및 검색 벤치마크에서 꾸준히 더 우수한 성능을 보입니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- SigLIP base 실행에 충분한 자원 (권장: 4GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~800MB)를 위한 인터넷 연결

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

- **모델**: [google/siglip-base-patch16-256](https://huggingface.co/google/siglip-base-patch16-256)
- **아키텍처**: `siglip` (ViT-B/16 이미지 타워 + 텍스트 타워, 공유 768차원 잠재 공간)
- **출력 차원**: 768
- **입력 해상도**: 256x256 (자동 리사이즈)
- **라이선스**: Apache-2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 기본적으로 L2 정규화된 768차원 부동소수점 배열 |

## 팁

- **이미지-텍스트 매칭**: 반드시 **동일한** `google/siglip-base-patch16-256` 체크포인트의 텍스트 임베딩과 짝지어 코사인 유사도를 계산하면 제로샷 정합 점수가 됩니다.
- **SigLIP vs CLIP**: SigLIP의 sigmoid 손실은 배치와 쌍 점수를 분리하므로 고정된 temperature 스케일링이 모델에 내장되어 있습니다. 배치 단위 softmax 없이 원시 코사인 유사도를 그대로 해석할 수 있습니다.
- **더 큰 변형**: 더 높은 재현율이 필요하면 `google/siglip-large-patch16-384` (1024차원, 384x384) 또는 `google/siglip2-base-patch16-224` (SigLIP 2 라인)를 사용하세요.

## 문제 해결

- **메모리 부족**: SigLIP base는 작은 모델입니다. 그래도 OOM이 발생하면 동일 compose 파일에 함께 상주하는 다른 컴포넌트가 있는지 확인하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~800MB)와 로드에 1분 정도 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **동일 도메인 쌍의 유사도가 낮음**: SigLIP 이미지 임베딩을 반드시 같은 체크포인트의 SigLIP *텍스트* 임베딩과 비교하는지 확인하세요. 모델 간 임베딩은 호환되지 않습니다.
