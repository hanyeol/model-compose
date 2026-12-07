# 이미지+텍스트-투-텍스트 예제 (Idefics3)

이 예제는 HuggingFace의 Idefics3-8B-Llama3를 비전-언어 어시스턴트로 실행합니다. model-compose의 내장 image-text-to-text 태스크로 노출됩니다. Idefics3는 SigLIP 비전 인코더 + Llama-3 8B 백본 구조이며, 멀티 이미지 인터리브 대화를 네이티브 지원합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 20GB 이상의 VRAM을 가진 GPU 권장 (float16, 가중치 ~16GB + 활성값)
- 최초 모델 다운로드(~16GB)를 위한 인터넷 연결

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
     -F "input[prompt]=What is the subject doing, and what mood does the image convey?"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 및 `prompt` 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [HuggingFaceM4/Idefics3-8B-Llama3](https://huggingface.co/HuggingFaceM4/Idefics3-8B-Llama3)
- **아키텍처**: `idefics3` (SigLIP 비전 인코더 + Perceiver resampler + Llama-3 8B 챗 백본, ~8B 파라미터)
- **기능**: 인터리브 멀티 이미지 챗, Visual QA, OCR, 차트/문서 이해, 장면 설명
- **라이선스**: Apache-2.0 (백본에는 Meta Llama 3 Community License 추가 적용. 모델 카드 확인)

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (이 예제는 호출당 단일 이미지) |
| `prompt` | text | 예 | 이미지에 대한 지시 또는 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | Idefics3 응답 |

## 팁

- **강점**: Idefics3는 문서 이해, 차트 리딩, 그리고 여러 이미지와 그 사이의 텍스트가 섞여 있는 인터리브 추론에서 특히 강합니다.
- **멀티 이미지 입력**: image-text-to-text 스키마는 프롬프트당 이미지 리스트를 지원합니다. 비교형 질의에는 액션에 `image: [...]`를 전달하도록 확장하세요.
- **백본 대안**: `HuggingFaceM4/Idefics2-8b`는 Mistral-7B 백본으로 더 가벼우며 Llama-3 라이선스가 부담되거나 VRAM 절약이 필요할 때 적합합니다.
- **결정적 답변**: 기본값 `do_sample: false`로 재현 가능한 출력을 얻습니다. 다양성이 필요하면 `true`와 temperature를 함께 설정하세요.

## 문제 해결

- **첫 요청이 느림**: 최초 가중치 다운로드(~16GB)와 로드에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: HuggingFace 드라이버의 양자화 설정으로 4-bit 로드하거나, `HuggingFaceM4/Idefics2-8b` 같은 더 작은 모델로 교체하세요.
- **다국어 출력이 깨짐**: Idefics3는 영어에 가장 강력합니다. CJK가 많다면 Qwen2.5-VL이나 InternVL을 사용하세요.
