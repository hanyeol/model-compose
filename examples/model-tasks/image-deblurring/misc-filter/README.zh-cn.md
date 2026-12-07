# MISCFilter 图像去模糊模型 Task 示例

本示例展示如何使用 MISCFilter 去模糊网络通过 model-compose 内置的 `image-deblurring` task,在 NVIDIA GPU 上对手抖与运动模糊照片进行快速单次复原。

## 概述

1. **单次前向传播**: MISCFilter 无扩散采样循环,在许多场景下以相近画质比 HI-Diff 快得多
2. **仅 CUDA 的 deformable 内核**: vendor 的 CUDA C kernel 通过 CuPy RawKernel 启动 — 没有 CPU/MPS 回退
3. **原分辨率分块处理**: 大图被切成重叠分块并在 CPU 融合
4. **可选 augmented inference**(即 TTA):8 向 D4 增强求平均,约 8 倍耗时

## 准备工作

- 已安装 model-compose 且在 PATH 中可用
- **带 CUDA 12 驱动的 NVIDIA GPU** — 不支持 CPU、Apple Silicon、AMD GPU
- CUDA 12 版 CuPy (驱动首次运行时自动安装)
- 首次运行需联网(一个归档打包三个 variant,约 180 MB)

### Variant

| Variant | 训练数据 | 推荐场景 |
| --- | --- | --- |
| `RealBlur_J` | JPEG 真实照片 | 日常手持拍摄 — 安全的默认值 |
| `RealBlur_R` | RAW 检查点 variant | `RealBlur_J` 丢失细节时尝试 |
| `GoPro` | GoPro 合成运动模糊 | 运动/体育/快速主体 |

一个归档包含三个 variant 的 `.pth`,用 `variant:` 字段选择。

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```
2. 调用工作流:
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/blurry-photo.jpg"
   ```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `image` | image | — | 输入图像 |
| `tile_size` | int | `768` | 分块大小；`0` 表示整图一次推理 |
| `tile_overlap` | int | `96` | 相邻分块重叠(必须小于 `tile_size`) |
| `blend` | enum | `linear` | 分块融合窗口 |
| `augmented_inference` | bool | `false` | 8 向增强平均(即 TTA, 约 8 倍耗时) |

## 故障排查

- **CuPy ImportError**: 确认 `cupy-cuda12x` 已正确安装；驱动首次运行时会自动安装。
- **CUDA / NVRTC 错误**: 确认 CUDA Toolkit 为 12.x,Windows 下 `CUDA_PATH` 指向安装路径。
- **权重缺失**: 驱动期望 `path` 目录下存在 `<variant>.pth`。删除该目录并重新运行即可。
- **显存不足**: 将 `tile_size` 降至 `512`、`tile_overlap` 降至 `64`。

## 致谢

- [MISCFilter](https://github.com/ChengxuLiu/MISCFilter) — Chengxu Liu et al., CVPR 2024 (MIT).
- 基于 ComfyUI-PhotoDeblur 端口的仅推理 vendor fork.
