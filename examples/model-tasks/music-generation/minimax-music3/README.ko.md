# 음악 생성 (MiniMax-Music3) 모델 태스크 예제

이 예제는 model-compose의 내장 모델 태스크 기능을 통해 MiniMax-Music3를 로컬에서 실행하며 음악을 생성하는 방법을 보여줍니다. MiniMax-Music3는 구조화된 텍스트 프롬프트(장르, BPM, 키, 분위기, 보컬, 편곡)와 선택적으로 섹션 태그가 포함된 가사를 입력받아 최대 300초 길이의 보컬 트랙을 생성합니다.

## 개요

이 예제는 MiniMax-Music3 컴포넌트에 대해 하나의 `generate` 워크플로를 제공합니다. 가사는 선택 사항이며, 보컬이 포함된 노래를 원할 때 제공하고, 프롬프트만으로 연주곡을 만들려면 비워 두면 됩니다.

## 사전 준비

### 필수 요구사항

- model-compose가 설치되어 있고 PATH에서 사용 가능해야 함
- CUDA를 지원하는 NVIDIA GPU
  - GPU 완전 상주: 약 40 GB VRAM
  - `cpu_offload: model` 사용 시: 약 22 GB VRAM (Hugging Face 자동 오프로드)
  - `cpu_offload: sequential` 사용 시: 약 8 GB VRAM (언어 모델 그룹 오프로드, 가장 느림)
- Python 3.12 환경 (의존성은 최초 실행 시 자동 설치)
- 모델 가중치용 디스크 공간 약 25 GB (최초 실행 시 Hugging Face에서 다운로드)

### 환경 설정

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/music-generation/minimax-music3
   ```

2. 별도의 환경 설정은 필요하지 않습니다 — 모델과 의존성은 자동으로 관리됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **"generate" 워크플로 실행 (기본값):**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "prompt": "Genre: dream pop. BPM: 92. Key: A minor. Mood: wistful, nocturnal. Vocals: female lead, airy. Arrangement: shimmering synth pads, reverb-drenched guitar, soft drum machine.",
         "lyrics": "[verse]\nMidnight neon on the glass\n[chorus]\nHold me til the moment pass",
         "duration": 60
       }
     }'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 구조화된 프롬프트와 (선택) 가사를 입력한 뒤 "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"prompt": "Genre: dream pop. BPM: 92. Key: A minor. ...", "lyrics": "[verse]\n..."}'
   ```

## 컴포넌트 상세

### MiniMax-Music3 음악 생성 컴포넌트
- **타입**: `music-generation` 태스크를 사용하는 모델 컴포넌트
- **드라이버 / 패밀리**: `custom` / `minimax-music3`
- **모델**: `MiniMaxAI/MiniMax-Music3`
- **파이프라인**: diffusers `MiniMaxMusic3ModularPipeline`
- **디바이스**: `cuda`
- **출력 형식**: WAV 오디오
- **동시 실행 수**: 1 (한 번에 한 개의 요청만 처리)

### 모델 정보: MiniMax-Music3
- **개발사**: MiniMax AI (라이선스는 Hugging Face 모델 카드를 확인하세요 — 일반적으로 연구/비상업 용도이며, 프로덕션 사용 전 반드시 확인 필요)
- **유형**: 언어 모델 조건부 분기를 갖는 확산 기반 텍스트-투-뮤직 모델
- **최대 길이**: 300초
- **프롬프트 형식**: 자유 텍스트이지만 Genre, BPM, Key, Mood, Vocals, Arrangement 항목을 나열한 구조화 포맷을 강하게 선호
- **가사 태그**: `[verse]`, `[chorus]`, `[bridge]` 태그로 보컬 라인을 구분; 연주곡은 가사를 생략

## 워크플로 상세

### "Generate" 워크플로 (기본)

**설명**: 구조화된 프롬프트와 선택적 가사로부터 곡을 생성합니다.

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `prompt` | text | 예 | - | 장르, BPM, 키, 분위기, 보컬, 편곡을 포함한 구조화 설명 |
| `lyrics` | text | 아니오 | - | `[verse]`, `[chorus]`, `[bridge]` 섹션 태그를 포함한 가사; 연주곡은 생략 |
| `duration` | number | 아니오 | `60.0` | 목표 곡 길이(초), 최대 `300.0` |
| `seed` | integer | 아니오 | `42` | 재현성을 위한 랜덤 시드 |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| - | audio | 생성된 곡 (WAV) |

## 시스템 요구사항

### 최소 요구사항
- **GPU**: CUDA 지원 NVIDIA GPU; `cpu_offload: model`은 24 GB VRAM, `cpu_offload: sequential`은 8 GB VRAM
- **RAM**: 32 GB 권장 (sequential 오프로드 사용 시 더 여유 있는 것이 좋음)
- **디스크 공간**: 모델 가중치용 25 GB 이상
- **인터넷**: 최초 Hugging Face 다운로드 시에만 필요

### 성능 참고사항
- 최초 실행 시 Hugging Face에서 모델 가중치 다운로드 (~25 GB)
- Sequential 오프로드는 VRAM을 위해 속도를 희생 — 8 GB 카드에서 60초 클립 생성에 수 분 소요
- VRAM 고갈 방지를 위해 컴포넌트당 단일 동시 요청 유지

## 커스터마이징

### VRAM 사용량 감소
```yaml
component:
  cpu_offload: model        # ~22 GB, HF 자동 오프로드
  # cpu_offload: sequential # ~8 GB, 언어 모델 그룹 오프로드
```

### 더 긴 트랙
```yaml
component:
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics as text}
    params:
      duration: 180   # 최대 300초
```

## 문제 해결

- **CUDA 메모리 부족**: 먼저 `cpu_offload: model`을 활성화하고, 그래도 OOM이 발생하면 `cpu_offload: sequential`로 전환하세요. `duration`도 낮춰 보세요 — 300초 클립은 60초보다 훨씬 큰 활성화 텐서를 유지합니다.
- **보컬이 무시되거나 뭉개짐**: 각 가사 섹션이 별도 줄의 태그(`[verse]`, `[chorus]`, `[bridge]`)로 시작하는지 확인하세요. 태그 없는 텍스트는 무시되거나 이전 섹션에 섞여 들어가는 경우가 많습니다.
- **프롬프트가 거의 반영되지 않음**: 구조화된 포맷(`Genre: ... BPM: ... Key: ...`)을 지키세요. 해당 키 없이 작성한 자유 설명은 모델을 훨씬 약하게 유도합니다.

## 관련 예제

- **[yue2](../yue2/)**: YuE2를 활용한 로컬 노래 생성 (심볼릭 스코어 + 음향 합성)
- **[music-source-separation](../../music-source-separation/)**: 혼합 녹음을 스템으로 분리
- **[music-transcription](../../music-transcription/)**: 녹음을 악보로 전사
