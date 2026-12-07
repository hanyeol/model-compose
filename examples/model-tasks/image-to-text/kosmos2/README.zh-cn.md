# 定位式图像描述示例 (Kosmos-2)

本示例使用 Microsoft 的 Kosmos-2 生成能够引用图像特定区域的定位 (grounded) 描述,由 model-compose 内置的 image-to-text 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 Kosmos-2 的足够资源 (建议 8GB 以上 RAM,推荐 GPU)
- 首次下载模型 (~6GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   # 带内联 bounding box 标签的定位描述
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=<grounding>An image of"

   # 普通描述
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像
   - 可选填入 Kosmos-2 提示,例如 `<grounding>An image of`
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [microsoft/kosmos-2-patch14-224](https://huggingface.co/microsoft/kosmos-2-patch14-224)
- **架构**: `kosmos2` (支持区域定位的多模态 LLM;CLIP 风格 ViT-L/14 编码器 + 语言解码器)
- **参数量**: 约 1.6B
- **能力**: 定位式描述、短语定位、指称表达生成、视觉问答
- **许可证**: MIT

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (JPEG、PNG 等) |
| `prompt` | text | 否 | Kosmos-2 提示 (如 `<grounding>An image of`);普通描述可留空 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | Kosmos-2 输出,可能包含带归一化 bounding box 的 `<phrase>` / `<object>` 标签 |

## 提示

- **定位输出语法**: 加上 `<grounding>` 前缀后,Kosmos-2 会输出类似 `<phrase>a dog</phrase><object>...</object>` 的标签,其中 `<object>` 编码区域 id。需要 box 时请在下游解析它们。
- **描述指定区域**: 使用 `<grounding><phrase>the dog</phrase>` 模板可让模型围绕该短语进行描述或回答。
- **分辨率**: 该检查点使用 patch14、224x224 分辨率,极小物体可能被漏掉。
- **对比**: 相比 BLIP-2 或 GIT,Kosmos-2 会给出显式的空间引用,非常适合作为下游检测/UI 自动化流水线的前端。

## 故障排查

- **没有出现 `<object>` 标签**: 很可能漏掉了 `<grounding>` 前缀。请把它加到提示中以启用区域输出。
- **首次请求较慢**: 首次下载权重 (~6GB) 并加载需几分钟,之后的请求会复用缓存。
- **内存不足**: 建议 GPU + float16 推理;若不需要区域定位,可回退到 BLIP-2 等更轻量的模型。
