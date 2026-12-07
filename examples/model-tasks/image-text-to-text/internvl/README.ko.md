# 이미지+텍스트-투-텍스트 예제 (InternVL)

이 예제는 OpenGVLab의 InternVL2-2B를 컴팩트한 중-영 이중어 비전-언어 어시스턴트로 실행합니다. model-compose의 내장 image-text-to-text 태스크로 노출됩니다. InternVL은 중영 혼용 입력, OCR, 차트 이해에 특히 강합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- InternVL2-2B 실행에 충분한 자원 (권장: 8GB 이상 RAM, GPU 선호)
- 최초 모델 다운로드(~4.5GB)를 위한 인터넷 연결

### Trust Remote Code

InternVL2 리포지토리는 비전-텍스트 퓨전, chunked attention 등 커스텀 모델링 코드를 포함하며, 파이프라인 구성에 이 코드 실행이 필요합니다. compose 파일의 `model` 블록에서 `trust_remote_code: true`를 활성화합니다. 신뢰할 수 있는 리포지토리에만 사용하세요.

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
     -F "input[prompt]=请描述这张图片并指出其中的文字内容。"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 및 `prompt` 입력 (영어/중국어/혼용 모두 가능)
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [OpenGVLab/InternVL2-2B](https://huggingface.co/OpenGVLab/InternVL2-2B)
- **아키텍처**: `internvl` (InternViT-300M-448px 비전 인코더 + MLP 프로젝터 + InternLM2-chat-1.8B 백본, ~2B 파라미터)
- **기능**: 이중어(중-영) 비주얼 챗, 문서 이해, 차트 리딩, OCR
- **라이선스**: 모델 가중치 MIT. 백본 특화 조건은 모델 카드 확인

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 |
| `prompt` | text | 예 | 지시 또는 질문 (영/중/혼용 모두 가능) |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | InternVL 응답 |

## 팁

- **확장**: 동일 패밀리의 더 큰 체크포인트 — `OpenGVLab/InternVL2-8B`, `OpenGVLab/InternVL2-26B`, `OpenGVLab/InternVL2-Llama3-76B` — 는 VRAM을 더 쓰는 대신 추론 성능이 강해집니다.
- **고해상도 이미지**: InternVL2는 동적 타일링(기본 최대 12 타일)을 사용해 세밀한 문서/인포그래픽에서 LLaVA-1.5보다 더 많은 디테일을 유지합니다.
- **결정적 답변**: `do_sample: false`는 답변을 안정적으로 유지합니다. 다양성이 필요하면 샘플링과 temperature를 활성화하세요.
- **Qwen2.5-VL로 바꿀 시점**: 둘 다 중국어를 잘 다루지만, Qwen2.5-VL은 `trust_remote_code` 없이 동작하고 비디오도 지원합니다.

## 문제 해결

- **`trust_remote_code` 프롬프트/오류**: compose 파일의 `model` 블록에 `trust_remote_code: true`가 설정되어 있는지 확인하세요 (이 예제는 이미 설정됨).
- **첫 요청이 느림**: 최초 가중치 다운로드(~4.5GB)와 커스텀 코드 로드 경로에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: HuggingFace 드라이버의 양자화 설정으로 4-bit 로드하거나 2B 체크포인트를 유지하세요.
