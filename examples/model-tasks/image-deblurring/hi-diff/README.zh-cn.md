# HI-Diff 图像去模糊模型 Task 示例

本示例展示如何使用 HI-Diff 扩散复原模型通过 model-compose 内置的 `image-deblurring` task 对手抖与运动模糊照片进行离线修复。

## 概述

1. **潜在扩散复原**：小型 Restormer 主干在短 DDPM 采样(RealBlur 16 步、GoPro 8 步)生成的先验上进行条件推理
2. **完全离线**：首次运行时自动从作者 Google Drive 下载权重
3. **原分辨率分块处理**：大图被切成重叠分块并在 CPU 融合，避免 VRAM 压力
4. **可选 augmented inference**(即 TTA):8 向 D4 增强求平均,约 8 倍耗时

## 准备工作

- 已安装 model-compose 且在 PATH 中可用
- 至少 8 GB 内存(推荐 GPU；CPU 可用但慢)
- 首次运行需联网(每个 variant 约 90-105 MB)

### Variant

| Variant | 训练数据 | 推荐场景 |
| --- | --- | --- |
| `RealBlur_J` | JPEG 真实照片 | 日常手持拍摄 — 安全的默认值 |
| `RealBlur_R` | RAW 检查点 variant | `RealBlur_J` 丢失细节时尝试 |
| `GoPro` | GoPro 合成运动模糊 | 运动/体育/快速主体 |

修改 `variant:` 并替换对应归档 URL:

- `RealBlur_J`: `https://drive.usercontent.google.com/download?id=1zdAOurzjAONRmLuPmSi0nppyqT2ORIRg&export=download&confirm=t`
- `RealBlur_R`: `https://drive.usercontent.google.com/download?id=1inQwZ6SJIHYyZoQo702Mv4upjvgg3kFA&export=download&confirm=t`
- `GoPro`: `https://drive.usercontent.google.com/download?id=1cx0vCV5Z5fklnbqonZQad37vt4armEbT&export=download&confirm=t`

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
| `seed` | int | `100` | 扩散先验的随机种子 |

## 故障排查

- **权重缺失**：驱动期望 `path` 目录下存在 `net_g.pth`、`net_le_dm.pth`、`net_d.pth`。删除该目录并重新运行即可重新下载。
- **显存不足**：将 `tile_size` 降至 `512`、`tile_overlap` 降至 `64`。
- **非正常输出(NaN)**：使用更小的分块。模型在 fp16 下不稳定,驱动已强制 fp32。

## 致谢

- [HI-Diff](https://github.com/zhengchen1999/HI-Diff) — Zheng Chen et al., NeurIPS 2023 (Apache-2.0).
- 基于 ComfyUI-PhotoDeblur 端口的仅推理 vendor fork.
