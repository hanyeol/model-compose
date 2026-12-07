# Runtime 示例

每个示例演示 model-compose 支持的不同 `runtime.type`。
runtime 决定组件的 worker 实际*在哪里*以及*如何*执行：

| Runtime           | 隔离                        | 适用场景                                                                 |
|-------------------|-----------------------------|--------------------------------------------------------------------------|
| `embedded`        | 无（同一进程）              | 最快路径；组件直接在控制器进程中运行。                                      |
| `process`         | 独立操作系统进程            | 把重模型 / 易崩溃的原生库与控制器隔离。                                     |
| `virtualenv`      | 专用 Python venv            | 为各组件固定互相冲突的依赖版本。                                             |
| `docker`          | 容器                        | 自带镜像，或在锁定的 runtime + 系统依赖下运行。                             |
| `apple-container` | 容器（macOS 原生）          | 与 Docker 相同，但通过 macOS 上 Apple 的 `container` CLI 启动。             |
| `runpod`          | 远程 GPU pod                | 为无法容纳于本地机器的模型爆发式使用 RunPod GPU。                           |

## 示例

- [`embedded/`](./embedded) — 极简进程内 shell 组件（基线）。
- [`process/`](./process) — 子进程（multiprocessing）中的本地模型。
- [`virtualenv-python/`](./virtualenv-python) — 使用系统 Python 的 venv 隔离 worker。
- [`virtualenv-pyenv/`](./virtualenv-pyenv) — 在 pyenv 安装的 Python 版本上的 venv 隔离 worker。
- [`docker-shell/`](./docker-shell) — 运行在标准 Docker runtime 镜像中的 shell 组件。
- [`docker-model/`](./docker-model) — 标准 Docker runtime 镜像中的本地模型。
- [`docker-custom-image/`](./docker-custom-image) — 自带 Docker 镜像（例如 `nginx:alpine`）作为 HTTP-server 组件。
- [`apple-container/`](./apple-container) — 与 `docker-shell/` 相同，但通过 macOS 上 Apple 的 `container` CLI 启动。
- [`runpod-whisper/`](./runpod-whisper) — 带惰性启动 / 空闲停止的远程 RunPod GPU pod 上的 Whisper 语音转文本。
- [`remote-process/`](./remote-process) — 在可通过 SSH 访问的主机上的 worker 进程中运行的 shell 组件。
- [`remote-virtualenv/`](./remote-virtualenv) — 在可通过 SSH 访问的主机上的 venv 隔离 worker 中运行的 shell 组件。

## 运行

在任意示例目录下：

```bash
model-compose up          # 启动控制器（前台）
# 在另一个 shell 中：
model-compose run --input '{"...": "..."}'
model-compose down        # 拆除
```

基于容器的示例在首次 `up` 时构建/拉取镜像。除非 `requirements.txt` 或 `runtime.image` 发生变化，后续运行会复用缓存镜像。
