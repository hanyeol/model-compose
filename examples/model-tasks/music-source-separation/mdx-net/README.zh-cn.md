# MDX-Net 音源分离示例

此示例演示使用 MDX-Net family 进行人声/伴奏分离 — 来自 Ultimate Vocal Remover（UVR）项目的轻量级 ONNX 人声分离模型。

## 概述

MDX-Net 通过 ONNX Runtime 而非 PyTorch 运行，是 model-compose 的 music-source-separation family 中最轻量的成员：

1. **ONNX Runtime 推理** — 运行时无需 PyTorch；dtype 已烘焙进 ONNX 图
2. **CPU 友好** — 小型检查点（~60 MB），无笨重的 transformer 堆栈
3. **两个 stem** — `vocals` 和 `instrumental`；instrumental 通过 `mix - vocals` 推导
4. **44.1 kHz 立体声** — 由 UVR 训练配方固定

与本目录中的兄弟示例对比：

- `demucs` / `mdx23c` — 更重的 PyTorch 模型；产生更多 stem（vocals/drums/bass/other），对全频段音乐一般更干净
- `mdx-net`（本示例）— 最快、最小、以人声为中心

如需四 stem 分离或更高保真度，请与 `demucs` 链接。鼓 stem 的分件分离请参见 `mdx23c-drumsep`。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 `onnxruntime`、`numpy`、`soxr` 的 Python 环境（声明为组件 setup requirements，首次运行时自动安装）
- 检查点约 60 MB，首次使用时通过 HuggingFace Hub 下载

### 检查点

YAML 指向 Politrees UVR_resources 镜像上的常用人声分离模型：

- `UVR-MDX-NET-Inst_HQ_3.onnx` — 伴奏训练的 MDX-Net HQ 版本 3（通用人声去除效果不错）

遵循 UVR 标准形状（3072 个频率 bin、256 个 time frame、44.1 kHz 的 STFT 输入）的任何 MDX-Net ONNX 都可用 — 更换 `filename` 即可切换检查点。热门备选包括 `UVR_MDXNET_Main.onnx`、`UVR-MDX-NET-Inst_Main.onnx` 和 `UVR_MDXNET_KARA_2.onnx`。

## 如何运行

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/song.mp3" \
     -F "input={\"audio\": \"@audio\"}" \
     -o separated.json
   ```

   **使用 Web UI：**打开 http://localhost:8081，上传音频文件，点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{"audio": "/path/to/your/song.mp3"}'
   ```

## 组件详情

- **驱动**：`custom`，family `mdx-net`
- **后端**：ONNX Runtime（通过组件的 `device:` 字段自动选择 CUDAExecutionProvider / CPUExecutionProvider）
- **处理**：50% 重叠的分块 STFT，Hann 窗口 overlap-add
- **输出**：44.1 kHz 立体声、16 位 PCM 的 WAV 流

## 自定义

### 选择单个 Stem

仅请求人声以避免返回推导的 instrumental：

```yaml
action:
  audio: ${input.audio as audio}
  params:
    stems: [ vocals ]
```

### CPU vs GPU

由于后端是 ONNX Runtime，组件的 `device:` 字段映射到 ONNX execution provider：

```yaml
component:
  device: cuda   # 或：cpu、mps（Apple Silicon 上的 CoreML provider）
```

## 与全混分离器链接

MDX-Net 只认得人声与伴奏。四 stem 输出（vocals / drums / bass / other）请用 Demucs — 或先链接 MDX-Net 得到干净的人声，再对 instrumental 运行 Demucs 获得其余 stem。

## 故障排除

1. **首次运行慢**：检查点首次使用时从 HuggingFace Hub 下载；后续运行从缓存加载
2. **人声串入伴奏**：尝试其他 MDX-Net 检查点 — `UVR-MDX-NET-Voc_FT.onnx` 针对更干净的人声提取调优，而 `UVR-MDX-NET-Inst_*` 针对更干净的伴奏调优
3. **分块边界出现咔哒声**：默认 50% 重叠下很少见；若出现请试其他检查点
4. **未使用 CUDA provider**：安装 `onnxruntime-gpu` 而非 `onnxruntime`；setup requirements 会根据检测到的硬件自动选择正确的分发
