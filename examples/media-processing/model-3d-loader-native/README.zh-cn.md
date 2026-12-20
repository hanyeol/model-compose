# Model 3D Loader (Native) 示例

此示例将 3D 模型文件以 `Model3DStreamResource` 的形式加载到管道中，保留源格式不变。

## 概述

`model-3d-loader` 是 3D 资产的管道入口 —— 与 PDF 的 `document-loader`、字幕的 `subtitle-loader`、MIDI/MusicXML 的 `music-score-loader` 属于同一类组件。加载器将源（路径、URL、上传流或原始字节）解析为带有源格式标签的 `Model3DStreamResource`。**它不会重新编码。** 需要变更格式时，请在加载器后链接 `model-3d-converter`。

此组件可用于：

1. **向 AI 管道供给资产**：无需中间有损转换即可将 3D 资产传递到下游。
2. **接受多种来源**：将本地路径、远程 URL、multipart 上传、原始字节载荷统一解析为同一资源形态。
3. **与数据集组合**：将 `source` 指向资产路径列表，即可批量获得资源列表。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用。
- 无需第三方库 —— 加载器不解析或重新编码资产。
- 不需要 GPU。

### 驱动

Native 驱动仅将源解析为 `Model3DStreamResource`，格式标签来自源的扩展名。传入的文件按字节原样传递；能够读取哪些格式由下游组件决定。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   # 加载用户上传的文件 —— 输出保留源格式
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "file=@/path/to/model.obj" \
     -F 'input={"file": "@file"}' \
     -o output.obj

   # 对于无扩展名的流 —— 提供 `format` 作为输入提示
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "file=@/path/to/model.bin" \
     -F 'input={"file": "@file", "format": "glb"}' \
     -o output.glb
   ```

   **使用 Web UI：**
   - 打开 http://localhost:8081
   - 上传 3D 模型文件
   - 点击 "Run Workflow"

## 配置参考

### 组件字段

| 字段     | 描述                                                                 | 默认值   |
|----------|----------------------------------------------------------------------|----------|
| `type`   | 必须是 `model-3d-loader`。                                           | —        |
| `driver` | 必须是 `native`（或省略 —— `native` 是默认驱动）。                   | `native` |

### Action 字段

| 字段         | 描述                                                                                             | 默认值 |
|--------------|--------------------------------------------------------------------------------------------------|--------|
| `source`     | 3D 模型源（路径、URL、上传流或原始字节）。列表会被批处理。                                       | —      |
| `format`     | 当源流没有可用扩展名时使用的可选输入格式提示。加载器不会进行转换。                               | —      |
| `batch_size` | 当输入为列表时每批处理的源数量。                                                                 | `1`    |

## 注意事项

- **不重新编码**：加载器不会变换资产字节。返回资源的 `format` 标签是检测到的源扩展名；仅当扩展名不可用时才使用 `format` 提示。
- **格式变更**：通过在加载器后链接 `model-3d-converter` 来转换格式（`glb` ↔ `obj`、STEP → mesh、LAS ↔ E57 等）。
- **链式示例**：`model-3d-loader` → `model-3d-converter`（格式转换）→ `model-3d-renderer`（图像预览）是预览用户上传 3D 资产的常见管道。
