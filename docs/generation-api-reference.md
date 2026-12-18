# 生图 / 生视频 API 接入参考（Agnes + 星辰 TeleAI）

> 本文档整理自本项目实际调用代码与官方文档（2026-12 核对），用于在新项目中复用接入方式。
> - Agnes 官方文档：https://www.agnes-ai.cn/zh-Hans/docs
> - 星辰 TeleAI 官方文档：https://www.teleai.com.cn/doc/Im4Zp3LRtbMvyY8RiuUY/dRRAI3tnr4szrwlEF3bn（图片）
> - 星辰 TeleAI 回告/查询文档：https://www.teleai.com.cn/doc/P228HLAPPUqAsxDu3qAj/1doREe7cQMNS1dtwBWFP（图片）、https://www.teleai.com.cn/doc/MMokfh3RhAd7mmZv0KZH/uVdl3xtwTOaEOCAGEgoA（图片回查）

## 0. 总览

| 能力 | 模型 | 厂商 | 调用模式 | 时长/尺寸 | 免费情况 |
|---|---|---|---|---|---|
| 生图 | Agnes Image 2.5 Flash | Agnes | **同步**，一次调用直接返回图 | size 档位 1K~4K + ratio | 免费 |
| 生图 | Xing-Image2.0 | 星辰 TeleAI | **异步**（拉模式回查） | 7 种固定比例，batch 1~4 | 免费额度（本项目计量 1000 张） |
| 生视频 | Agnes Video 2.5 Flash | Agnes | **异步**（提交→轮询） | 720P，4~12 秒 | 限时免费 ¥0/秒 |
| 生视频 | Xing-Video2.0 | 星辰 TeleAI | **异步**（提交→轮询） | 720P/480P，5~15 秒 | 免费额度（本项目计量 1200 秒） |

密钥（各自独立控制台申请）：
- Agnes：`AGNES_API_KEY`，base `https://api.agnes-ai.cn`
- 星辰：`TELEAI_API_KEY` + `TELEAI_APP_ID`（公网调用必须带 `X-APP-ID` 头），base `https://api-maas.teleai.com.cn`

---

## 1. Agnes Image 2.5 Flash（同步生图）

**接口**：`POST {base}/v1/images/generations`，`Authorization: Bearer <key>`，返回 JSON 直接带图。

**请求参数**：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| model | string | 是 | `agnes-image-2.5-flash`（2.1 Flash 同接口，仅能力弱于 2.5） |
| prompt | string | 是 | 文本描述 |
| size | string | 建议 | 分辨率档位 `1K`/`2K`/`3K`/`4K`（≈1024/2048/3072/4096）或显式 `1024x1024` 形式 |
| ratio | string | 否 | 宽高比：`1:1` `3:4` `4:3` `16:9` `9:16` `2:3` `3:2` `21:9`，与档位配合决定实际尺寸 |
| extra_body.image | string[] | 否 | **参考图**（图生图/多图合成）：图片 URL 或 `data:image/...;base64,xxx` 数组 |
| return_base64 | bool | 否 | true 时返回 b64_json，false 返回 URL |
| extra_body.response_format | string | - | 固定传 `url`（本项目用法） |

**请求示例**：
```json
{
  "model": "agnes-image-2.5-flash",
  "prompt": "一只橘猫趴在窗台上晒太阳，午后阳光",
  "size": "1K",
  "ratio": "1:1",
  "extra_body": {
    "response_format": "url",
    "image": ["https://example.com/ref.png", "data:image/png;base64,iVBOR..."]
  },
  "return_base64": false
}
```

**响应**：`{"data":[{"url":"https://...","b64_json":""}]}`，取 `data[0].url`（或 b64）。一次调用 1 张图。

**注意**：
- 同步接口，前端直接展示，无进度；耗时通常十几秒~几十秒。
- 参考图是 `extra_body.image` 顶层字段，不是 `image_urls`。
- `agnes-image-2.0` 已无渠道（503），别用。

---

## 2. Xing-Image2.0（星辰异步生图，拉模式回查）

**两步：提交 → 轮询回查**。公网调用必须带 `X-APP-ID` 头。

### 2.1 提交

`POST https://api-maas.teleai.com.cn/aipaas/mllm/v1/aiGeneratedImage/multimodal`
头：`Authorization: Bearer <key>`、`X-APP-ID: <app_id>`、`Content-Type: application/json`

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| seq_id | string | 是 | 请求唯一序列号，**每次必须不同**（1~256 字符），回查时作 requestId |
| task_id | int | 是 | 固定 `10001` |
| prompt | string | 是 | 文本描述 |
| batch_size | int | 否 | 生成数量 1~4，默认 1 |
| resolution_ratio | int[] | 否 | 比例，默认 `[1,1]`；可选 `[9,16]` `[16,9]` `[4,3]` `[3,4]` `[2,3]` `[3,2]` |
| add_logo | bool | 否 | 是否加显式「AI生成」标识，默认不加 |
| return_mode | int | 否 | **固定传 `1`（拉模式）**；传 0 则回调推结果（需要公网 callback_url） |
| callback_url | string | 条件 | return_mode=0 时必传；拉模式不用 |
| extra_message | array | 否 | `[{"key":"quality","value":"highres"},{"key":"task","value":"t2i"}]` |

extra_message 取值：
- quality：`highres`（最清晰慢）/ `midres`（最快）/ `lowres`（最慢不推荐）/ `normal`（默认）
- task：`t2i`（默认，生成图）/ `s2v`（数字人首图）

**请求示例**：
```json
{
  "seq_id": "a1b2c3d4e5f6",
  "task_id": 10001,
  "prompt": "一只橘猫趴在窗台上晒太阳",
  "batch_size": 1,
  "resolution_ratio": [1, 1],
  "return_mode": 1,
  "add_logo": false,
  "extra_message": [
    {"key": "quality", "value": "normal"},
    {"key": "task", "value": "t2i"}
  ]
}
```

**提交成功响应**：`{"code":"10000","message":"ok","flag":1,"seq_id":"...","task_id":10001,"send_pts_ms":...}`（无 data，结果在回查里）

### 2.2 回查

`GET https://api-maas.teleai.com.cn/aipaas/lm/v1/asyncResult/query?requestId={seq_id}`
头同提交（`Authorization` + `X-APP-ID`）。

| 返回 | 含义 | 处理 |
|---|---|---|
| `{"code":"990003","message":"任务处理中"}` | 中间态，**非错误** | 3 秒后继续轮询 |
| `code=10000, flag=1, data.status=2` | 成功 | 取 `data.task_result.out_image[0]` |
| `data.status=3` 或 flag=0 | 失败 | `data.message` 是原因 |

成功取值（注意：**是签名资源路径，不含域名**）：
```json
"out_image": ["xinghe-model/aipaas/algo_temp/xxx_0_output.jpg?X-Amz-Algorithm=...&X-Amz-Signature=..."]
```
完整 URL = `https://api-maas.teleai.com.cn/aipaas-file/lm/` + 路径（签名参数原样保留，勿改动）。链接临时有效（签名过期），及时下载转存。

错误码速查：`992008` 结果未生成/已过期；`990003 其他文案`=回查库无记录（核对 requestId）；`10903` 入参校验失败看 msg；`10401` 任务繁忙稍后重试；HTTP 400 InvalidParameter 参数错误；401 ApiKey 认证失败。

**轮询建议**：间隔 3 秒，总超时 120~180 秒（实测普通图约 2~3 分钟）；`seq_id` 与 requestId 同值，两者任一可用定位任务。

---

## 3. Agnes Video 2.5 Flash（异步生视频）

### 3.1 创建任务

`POST {base}/v1/videos`，`Authorization: Bearer <key>`

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| model | string | 是 | `agnes-video-2.5-flash`（限时免费；`agnes-video-2.5` 付费，**别直调，会扣费**） |
| prompt | string | 是 | 视频描述（≤5000 字符中文截断） |
| mode | string | 是 | `text`（纯文本）/ `keyframe`（首尾帧）/ `reference`（参考素材） |
| size | string | - | 固定 `720P` |
| seconds | string | 建议 | 4~12，默认 5 |
| aspect_ratio | string | 建议 | `16:9` `9:16` `1:1` `4:3` `3:4` `21:9` |
| seed | int | 否 | 随机种子，-1 或 [0, 2147483647] |
| first_frame / last_frame | string | 条件 | keyframe 模式：首帧/尾帧图片 URL，至少一个 |
| images / audios | string[] | 条件 | reference 模式：参考图 ≤5、参考音频 ≤3，每行一个 URL |

**请求示例**：
```json
{
  "model": "agnes-video-2.5-flash",
  "prompt": "跑车在盘山公路疾驰，航拍跟随",
  "mode": "text",
  "size": "720P",
  "seconds": "5",
  "aspect_ratio": "16:9"
}
```

**响应**：`{"video_id": "...", ...}`（取 `video_id`，兼容 `id`/`task_id` 字段名）。状态为 `queued`。

### 3.2 轮询状态

`GET {base}/agnesapi?video_id={video_id}&model_name=agnes-video-2.5-flash`

| 字段 | 说明 |
|---|---|
| status | `queued` / `in_progress` / `completed` / `failed` |
| progress | **真实百分比**（0~100 连续变化） |
| url | completed 时为成片 URL（**视频结果直接给完整 URL**，无需拼前缀） |
| error | failed 时的原因 |

**轮询建议**：间隔 3~10 秒退避；单次查询超时 15 秒左右快速失败（避免连接池耗尽）；上游高峰期会返回队列满错误，需重试（实测要点几次才排队成功）。总耗时：5 秒视频约 1~2 分钟，12 秒视频可达 3~5 分钟。

---

## 4. Xing-Video2.0（星辰异步生视频）

### 4.1 创建任务

`POST https://api-maas.teleai.com.cn/v1/services/aigc/video-generation/video-synthesis`
头：`Authorization: Bearer <key>`、`X-APP-ID: <app_id>`、`Content-Type: application/json`

**注意**：接口要求的 model 是版本号 **`Xing-Video2.1`**（产品名 Xing-Video2.0，同一算法）。

| 参数 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| model | 顶层 | string | 是 | 固定 `Xing-Video2.1` |
| input.prompt | input | string | 是 | 视频描述（≤5000 非中文字符 / 2500 中文字符，超出自动截断） |
| input.media | input | array | 否 | `[{"type":"first_frame","url":"..."},{"type":"last_frame","url":"..."}]`，首帧/尾帧各最多 1 张；不传即文生视频 |
| parameters.resolution | parameters | string | 否 | `720P`（默认）/ `480P` |
| parameters.duration | parameters | float | 否 | **5.0~15.0**，默认 5 |
| parameters.ratio | parameters | string | 否 | `16:9` `4:3` `1:1` `3:4` `9:16` `21:9`，**仅文生视频生效**（有图输入时按输入自适应） |
| parameters.seed | parameters | int | 否 | -1 或 [0, 2147483647] |
| parameters.prompt_extend | parameters | bool | 否 | 是否用大模型改写提示词，默认 true（对短 prompt 效果提升明显，但更耗时） |
| parameters.watermark | parameters | bool | 否 | 显式「AI生成」角标，默认 false（隐式水印始终内嵌，不可关） |
| parameters.audio | parameters | bool | 否 | 是否含音频，默认 true（合规要求：默认生成有声视频，可关成无声） |

**请求示例（文生）**：
```json
{
  "model": "Xing-Video2.1",
  "input": {"prompt": "跑车在盘山公路疾驰，航拍跟随，云海在侧"},
  "parameters": {
    "resolution": "720P",
    "ratio": "16:9",
    "duration": 15.0,
    "seed": 100,
    "prompt_extend": true,
    "watermark": false,
    "audio": true
  }
}
```

**首尾帧示例**：`input` 里加 `"media": [{"type":"first_frame","url":"https://.../a.png"},{"type":"last_frame","url":"https://.../b.png"}]`（ratio 此时不生效）。

**提交成功响应**：`{"output":{"task_id":"...","task_status":"PENDING"},"request_id":"..."}`

### 4.2 轮询状态

`GET https://api-maas.teleai.com.cn/v1/tasks/{task_id}`（头同提交）

| output.task_status | 含义 | 取值 |
|---|---|---|
| PENDING | 排队 | 继续轮询 |
| RUNNING | 处理中 | **无真实进度**（本项目按 50% 展示） |
| SUCCEEDED | 成功 | `output.video_url`（签名路径，**不含域名**）+ `usage`（`output_video_duration`、`fps`、`output_width/height`） |
| FAILED | 失败 | `output.message` 错误原因 |

成片完整 URL = `https://api-maas.teleai.com.cn/aipaas-file/lm/` + `output.video_url`（签名参数原样保留），临时签名，及时下载。

错误速查：429 `请求数太多,请稍后再试`（code 10011001，限流/队列满，重试）；401 `ApiKey认证失败`（10010021）；403 该 appid 未开通算法（10011013）；10401 排队满；HTTP 200 + code 10903 入参校验失败看 message。

**轮询建议**：间隔 3 秒退避到 10 秒；15 秒视频实测约 2 分钟，720P 注意 `duration` 是浮点（5.0~15.0）。

---

## 5. 通用工程要点

1. **密钥与头**：两家都 Bearer Key；星辰另需 `X-APP-ID`，缺了回查/创建会 401/403。密钥放环境变量，勿入库。
2. **轮询统一框架**：创建成功拿到 task/video_id → 间隔 3 秒起步、退避到 10 秒 → 状态到终态（completed/failed）停 → 单次 HTTP 超时 15 秒快速失败、连续 3 次失败停止并允许手动重查。
3. **结果 URL 是临时的**：Agnes 图床与星辰签名链接都会过期，**生成完成必须尽快下载转存**（本项目用后端代理 `/api/download` 下载转存，前端直接存盘）。下载时按文件头补扩展名（图床常返回 `application/octet-stream`，别依赖 content-type）。
4. **异步任务先落库再创建**：先记 pending、创建成功再更新，避免半途失败无痕迹；失败记录定期清理（本项目历史只留 30 天）。
5. **队列满是常态**：两家高峰期都会拒绝（429/10401/视频队列满），必须带重试；重试会留下多条失败记录，配合「清除失败」功能使用。
6. **免费模型白名单**：只允许调用免费模型（`agnes-image-2.5-flash`、`agnes-video-2.5-flash`、`xing-image-2.0`、`xing-video-2.0`），付费模型（`agnes-video-2.5` 等）必须在服务端拦截，前端 disabled 挡不住直调 API。

---

## 6. 45 秒 / 1 分钟完整短视频拼接专题

**单段上限**：Agnes Video 2.5 Flash 最长 12 秒、Xing-Video2.0 最长 15 秒 → 45 秒需 4~5 段、1 分钟需 5~7 段。

### 6.1 推荐打法

1. **分镜脚本先行**：把 45/60 秒按镜头切段（每段 5~12 秒），逐段写 prompt；全片统一 aspect_ratio（16:9）与分辨率（720P），避免拼接后变形。
2. **首尾帧链式连贯**：第 N 段用 `keyframe` 模式，`last_frame` 传第 N+1 段的 `first_frame`——同一张图同时作为上一段收尾、下一段开场，画面衔接最顺。实现要点：上一段成片下载后，用浏览器 canvas（或 ffmpeg）**截取最后一帧**存成 PNG，作为下一段 first_frame。Xing 的 keyframe 就是「首帧/尾帧严格作首/尾帧」，Agnes 的 keyframe 模式同理。
3. **文生链（省事但连贯弱）**：不传图，靠统一 prompt 风格词（如「电影感、暖色调、同一场景」）+ 相同 seed 系列维持观感；连贯性明显弱于首尾帧链。
4. **Xing 的约束**：有图输入时 ratio 不生效（自动适配），链式绑定脚本时别指望 ratio 控画幅——画幅一致性靠首尾帧图本身对齐。
5. **音频与字幕**：Agnes reference 模式的 audios 是「参考素材输入」（引导风格），不是开/关音频；Xing 用 `parameters.audio` 控制成片是否出声。拼接场景建议各段统一音频策略（如全部关声音、剪辑里配统一 BGM，或全部保留原声但段间做淡入淡出），否则段间声音跳变明显。
6. **prompt_extend**：Xing 默认 true会把 prompt 改写得更丰富，短镜头脚本建议关掉或对齐各段改写风格，避免段间画风漂移。
7. **拼接**：ffmpeg 简单 concat（各段同分辨率/帧率可直接 `-f concat`）；如首尾帧已对齐，少量补帧即可。**铁律：拼接前统一所有段的分辨率、帧率、像素格式**。

### 6.2 编排示例（45 秒、16:9、5 段、每段 9 秒）

```
段1 文生（Xing, 9s）  → 成片下载 → 取末帧 img1_last.png
段2 keyframe(first_frame=img1_last.png, 9s) → 取末帧 img2_last.png
段3 keyframe(first_frame=img2_last.png, 9s) → ...
段4、段5 同理
ffmpeg concat: seg1.mp4 + seg2.mp4 + ... → final_45s.mp4
```

每段独立提交、独立轮询（都 submitted 后并行轮询省时间）；失败段重试不影响其他段。
