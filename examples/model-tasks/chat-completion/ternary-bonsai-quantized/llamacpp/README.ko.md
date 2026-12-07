# Ternary Bonsai 2로 Chat Completion 실행 (llama.cpp, GGUF)

이 예제는 Prism ML의 ternary 양자화 chat 모델 **Ternary Bonsai 2 9B**를 model-compose의 내장 `llamacpp` 드라이버로 llama.cpp를 통해 로컬에서 실행합니다.

## 개요

1. **llama.cpp 백엔드**: HuggingFace에서 GGUF 포맷 양자화 체크포인트를 직접 로드합니다.
2. **Ternary 양자화**: Ternary Bonsai 2는 ternary {-1, 0, +1} 가중치로 학습되어 극한의 압축이 가능합니다.
3. **OpenAI 호환 Chat 형식**: system/user 메시지 역할을 지원합니다.
4. **외부 API 불필요**: 완전 오프라인 chat 추론.

## 중요: 공식 지원은 Q2_0만

`prism-ml/Ternary-Bonsai-2-9B-gguf` 레포에는 여러 양자화 변형이 공개되어 있습니다:

- **`Q2_0`** — 표준 2-bit GGUF 양자화. **기본 `llama-cpp-python`이 로드할 수 있는 유일한 양자화**이며, 이 예제도 이 파일을 사용합니다.
- **`PQ2_0` / `PTQ1_0`** — Prism ML의 독자적 ternary 패킹 양자화. Prism의 커스텀 커널 fork가 필요하며 메인라인 `llama-cpp-python` 패키지로는 로드되지 않습니다.

더 작은 `PQ2_0`이나 `PTQ1_0` 파일이 필요하다면 Prism fork에서 llama.cpp를 빌드하고 대응되는 `llama-cpp-python`을 설치해야 하며, 이 경로는 본 예제 범위를 벗어납니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- `llama-cpp-python` 설치 (아래 참고).
- `prism-ml/Ternary-Bonsai-2-9B-gguf`에 대한 HuggingFace 액세스.

### llama-cpp-python 설치

```bash
# CPU 전용
pip install llama-cpp-python

# macOS Metal (Apple Silicon)
CMAKE_ARGS="-DLLAMA_METAL=on" pip install llama-cpp-python

# CUDA (NVIDIA GPU)
CMAKE_ARGS="-DLLAMA_CUDA=on" pip install llama-cpp-python
```

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/ternary-bonsai-quantized/llamacpp
   ```

2. 드라이버가 첫 실행 시 HuggingFace에서 `ternary-bonsai-2-9b-Q2_0.gguf`를 다운로드합니다. 레포가 인증을 요구하면 `HF_TOKEN`을 설정하세요.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "Explain what ternary quantization means."
       }
     }'
   ```

   **웹 UI 사용:** http://localhost:8081 을 열고 프롬프트 입력 후 "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain what ternary quantization means."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (llama.cpp)

- **계열**: Prism ML Ternary Bonsai 2 — ternary 학습 chat 모델 라인의 2세대.
- **레포**: `prism-ml/Ternary-Bonsai-2-9B-gguf`.
- **사용 파일**: `ternary-bonsai-2-9b-Q2_0.gguf` (표준 GGUF, 기본 llama.cpp 호환).
- **대략적 파라미터**: 전체 약 9B.
- **VRAM / RAM**: Q2_0 파일은 디스크상 약 2-3GB로 작고, CPU 추론 시 약 4GB RAM, Metal/CUDA 오프로드를 쓰는 소형 GPU에서 동작합니다.
- **라이선스**: Prism ML 오픈 라이선스 (모델 카드 참고).
- **주요 특징**: Ternary {-1, 0, +1} 가중치 학습으로 공격적인 양자화에도 품질 저하가 적고, 커스텀 PQ2_0 / PTQ1_0 양자화(Prism fork 필요)로 용량을 더 줄일 수 있습니다.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `system_prompt` | text | 아니오 | 어시스턴트의 행동을 지정하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답할 user 턴 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트 응답 전체 |

## 문제 해결

- **로드 시 `unknown model architecture` / 조용한 크래시**: `PQ2_0` 또는 `PTQ1_0` 파일을 선택했을 가능성이 큽니다. `Q2_0` 변형으로 돌아가거나 Prism의 커스텀 llama.cpp fork를 설치하세요.
- **모델 다운로드 시 401 / 액세스 거부**: `HF_TOKEN`을 설정하세요.
- **응답 품질 저하**: Ternary 양자화는 정확도와 용량을 맞바꿉니다. 품질이 낮아 보이면 다른 레포의 더 높은 비트 양자화를 사용하세요.
- **추론이 느림**: `n_gpu_layers: -1`로 GPU 오프로드를 켜세요.
