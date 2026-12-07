# VideoMAE 嵌入示例

本示例使用 `MCG-NJU/videomae-base` 为上传的视频生成单一视频级嵌入，通过 model-compose 内置的 `video-embedding` 任务运行。VideoMAE 是在 Kinetics 上训练的自监督 masked autoencoder，其编码器以 token 级稠密表示捕捉视觉动作，随后对 token 维度做平均池化得到一个 768 维向量。

## 概述

- **架构**: `videomae` (基于 tube masking 预训练的 Vision Transformer)
- **模型**: [`MCG-NJU/videomae-base`](https://huggingface.co/MCG-NJU/videomae-base) (约 8700 万参数)
- **输入帧数**: 16 帧，224x224 (模型默认)
- **输出向量**: 768 维；设置 `normalize: true` 时为 L2 归一化
- **许可证**: CC-BY-NC-4.0（非商用）
- **适用场景**: 视频-视频相似度检索、动作聚类、为下游分类器提供特征

> 与姐妹示例 X-CLIP 不同，VideoMAE **并未与文本编码器对齐**。该嵌入无法用于"按文本描述检索视频"的零样本检索，这种用途请使用 `xclip` 示例。

## 准备

- 已安装 model-compose 并加入 PATH
- 已安装 ffmpeg 并加入 PATH
- 约 400 MB 磁盘用于检查点，4 GB 以上内存；GPU 可选
- 首次运行会从 HuggingFace Hub 下载模型

## 运行方式

启动控制器：

```bash
model-compose up
```

通过 HTTP 对视频做嵌入：

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "clip=@/path/to/video.mp4" \
  -F 'input={"video": "@clip"}'
```

或打开 http://localhost:8081 的 Gradio 界面上传视频。

## 工作流

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `video` | video (文件) | 是 | - | 输入视频 |
| `frame_interval` | number | 否 | 8 | 提取时每 N 帧取一帧 |
| `max_frame_count` | number | 否 | 32 | 提取阶段的最大帧数，随后由嵌入器重采样至 16 帧 |

输出：

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | number[] | 768 维向量（`normalize: true` 时为 L2 归一化） |

## 提示

- VideoMAE-base 需要每个片段 16 帧；嵌入器会将 ffmpeg 产出的帧均匀重采样。若提取不足 16 帧也能运行，但不足部分会由复制补齐。
- 如需更高质量特征，可将 `model:` 换成 `MCG-NJU/videomae-large`（约 3.05 亿参数）或 `MCG-NJU/videomae-base-finetuned-kinetics` 等 Kinetics-400 微调变体——微调后的嵌入更偏向类别可分性而非重建。
- 默认检查点仅做了预训练（无分类头），适合自行训练下游头或进行纯相似度检索。
- VideoMAE 采用**非商业**许可证，商用前请核对模型卡片。
