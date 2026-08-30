# TODO

## 图片生成 - 图生图/多图合成

支持用户上传参考图片，实现图生图和多图合成功能。

### 功能说明

- **图生图**：上传一张参考图片，结合提示词进行编辑、变换或风格迁移
- **多图合成**：上传多张参考图片，组合生成新图像

### 涉及改动

**前端**
- ImageGenerator.jsx：添加图片上传组件（Upload.Dragger）
- 支持拖拽或点击上传图片
- 上传后将图片转为 Base64 或获取 URL 传给后端
- 图生图时提示用户输入编辑指令（而非图片描述）

**后端**
- image.py：接收 `image_urls` 参数（已有，需验证）
- agnes_api.py：将图片 URL 放入 `extra_body.image` 数组（已有）

### API 参数

```json
{
  "model": "agnes-image-2.1-flash",
  "prompt": "将背景改为赛博朋克风格，保留人物不变",
  "size": "2K",
  "ratio": "16:9",
  "extra_body": {
    "image": ["https://example.com/input.png"],
    "response_format": "url"
  }
}
```

### 限制

- 前 3 张输入图片免费，第 4 张起按 $0.003/张 计费（当前全部免费）
- 图片 URL 需公网可访问，或使用 Data URI Base64
