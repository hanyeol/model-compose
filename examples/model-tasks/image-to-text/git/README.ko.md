# 이미지 캡셔닝 예제 (GIT)

이 예제는 Microsoft의 GIT(Generative Image-to-text Transformer)를 사용해 이미지를 캡셔닝합니다. model-compose의 내장 image-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- GIT-base 실행에 충분한 자원 (권장: 4GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~700MB)를 위한 인터넷 연결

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

- **모델**: [microsoft/git-base-coco](https://huggingface.co/microsoft/git-base-coco)
- **아키텍처**: `git` (Generative Image-to-text Transformer, CLIP 계열 이미지 인코더 + GPT 계열 텍스트 디코더)
- **파라미터**: ~170M
- **파인튜닝**: MS COCO 캡션
- **라이선스**: MIT

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (JPEG, PNG 등) |
| `prompt` | text | 아니오 | 선택적 짧은 프롬프트. 질문을 주면 간단한 VQA도 가능 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | GIT가 생성한 캡션 또는 짧은 답변 |

## 팁

- **캡션 스타일**: COCO로 학습되어 짧고 설명적인 캡션(`"a dog running on a beach"`)을 생성합니다. 긴 서술이나 양식화된 설명이 필요하다면 BLIP-2나 멀티모달 챗 모델을 사용하세요.
- **더 큰 변형**: `microsoft/git-base-coco`를 `microsoft/git-large-coco`(~700M)로 교체하거나, 표지판/스크린샷처럼 텍스트가 많은 이미지에는 `microsoft/git-large-textcaps`를 사용하세요.
- **VQA 모드**: `"what color is the car"`처럼 짧은 `prompt`를 전달하세요. GIT는 VQAv2 파인튜닝(`microsoft/git-base-vqav2`)도 제공됩니다.
- **해상도**: GIT는 고정 CLIP 계열 입력(224x224)을 사용하므로 매우 세밀한 장면은 일부 정보가 소실될 수 있습니다.

## 문제 해결

- **지나치게 일반적인 캡션**: `git-large-coco` 체크포인트를 사용하거나 프롬프트로 생성 방향을 지정하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~700MB)와 로드에 일반 하드웨어 기준 1분 이내. 이후 실행은 캐시를 재사용합니다.
- **텍스트가 많은 이미지에서 노이즈가 심함**: 이미지 내 텍스트 읽기에 튜닝된 `microsoft/git-large-textcaps`를 사용하세요.
