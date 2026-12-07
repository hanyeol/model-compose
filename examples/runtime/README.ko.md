# Runtime 예제

각 예제는 model-compose가 지원하는 서로 다른 `runtime.type`을 보여줍니다.
runtime은 컴포넌트의 워커가 실제로 *어디서* 그리고 *어떻게* 실행되는지를 결정합니다:

| Runtime           | 격리                       | 사용 시점                                                                  |
|-------------------|----------------------------|----------------------------------------------------------------------------|
| `embedded`        | 없음 (동일 프로세스)        | 가장 빠른 경로. 컴포넌트가 컨트롤러 프로세스 내에서 실행됨.                   |
| `process`         | 별도 OS 프로세스            | 무거운 모델이나 크래시 가능성이 있는 네이티브 라이브러리를 컨트롤러와 분리.   |
| `virtualenv`      | 전용 Python venv            | 컴포넌트별로 충돌하는 의존성 버전 고정.                                      |
| `docker`          | 컨테이너                    | 자체 이미지 사용, 또는 고정된 runtime + 시스템 의존성 아래에서 실행.         |
| `apple-container` | 컨테이너 (macOS 네이티브)   | Docker와 동일하지만 macOS의 Apple `container` CLI 경유.                     |
| `runpod`          | 원격 GPU pod                | 로컬 머신에 맞지 않는 모델을 위해 RunPod GPU로 버스트.                       |

## 예제

- [`embedded/`](./embedded) — in-process shell 컴포넌트 최소 예시 (기준선).
- [`process/`](./process) — subprocess(멀티프로세싱)에서 로컬 모델 실행.
- [`virtualenv-python/`](./virtualenv-python) — 시스템 Python을 사용한 venv 격리 워커.
- [`virtualenv-pyenv/`](./virtualenv-pyenv) — pyenv로 설치한 Python 버전의 venv 격리 워커.
- [`docker-shell/`](./docker-shell) — 표준 Docker runtime 이미지 내부에서 실행되는 shell 컴포넌트.
- [`docker-model/`](./docker-model) — 표준 Docker runtime 이미지 내부의 로컬 모델.
- [`docker-custom-image/`](./docker-custom-image) — 사용자 지정 Docker 이미지(예: `nginx:alpine`)를 HTTP-server 컴포넌트로.
- [`apple-container/`](./apple-container) — `docker-shell/`과 동일하지만 macOS의 Apple `container` CLI로 기동.
- [`runpod-whisper/`](./runpod-whisper) — 지연 시작 / 유휴 정지 기능이 있는 원격 RunPod GPU pod 위의 Whisper speech-to-text.
- [`remote-process/`](./remote-process) — SSH로 접근 가능한 호스트의 워커 프로세스에서 실행되는 shell 컴포넌트.
- [`remote-virtualenv/`](./remote-virtualenv) — SSH로 접근 가능한 호스트의 venv 격리 워커에서 실행되는 shell 컴포넌트.

## 실행

어느 예제 디렉토리에서든:

```bash
model-compose up          # 컨트롤러 시작 (foreground)
# 다른 셸에서:
model-compose run --input '{"...": "..."}'
model-compose down        # 종료
```

컨테이너 기반 예제는 첫 `up`에서 이미지를 빌드/pull 합니다. 이후 실행은 `requirements.txt`나 `runtime.image`가 변경되지 않는 한 캐시된 이미지를 재사용합니다.
