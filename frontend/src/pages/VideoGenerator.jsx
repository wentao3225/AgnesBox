import React, { useState, useEffect } from 'react';
import { Form, Input, Select, InputNumber, Button, Card, message, Spin, Progress, Tooltip, Row, Col, Empty, Alert, Switch } from 'antd';
import { InfoCircleOutlined, DownloadOutlined } from '@ant-design/icons';
import { videoAPI } from '../services/api';
import { downloadFile } from '../services/download';
import SuggestionPanel from '../components/SuggestionPanel';

const { TextArea } = Input;
const { Option, OptGroup } = Select;

const TELEAI_VIDEO_MODEL = 'xing-video-2.0';
const AGNES_SECONDS = [4, 5, 6, 7, 8, 9, 10, 11, 12];
const TELEAI_SECONDS = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15];

const POLL_BASE_INTERVAL = 3000;
const POLL_MAX_INTERVAL = 10000;
const POLL_STEP = 1000;

const STATUS_LABEL = {
  pending: '等待中',
  queued: '排队中',
  in_progress: '生成中',
  processing: '生成中',
  completed: '已完成',
  failed: '失败',
};

const LabelWithTip = ({ text, tip }) => (
  <span>
    {text}
    <Tooltip title={tip}>
      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
    </Tooltip>
  </span>
);

const splitLines = (text) =>
  (text || '')
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean);

const VideoGenerator = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [taskId, setTaskId] = useState(null);
  const [status, setStatus] = useState(null);
  const [progress, setProgress] = useState(0);
  const [resultUrl, setResultUrl] = useState(null);
  const [mode, setMode] = useState('text');
  const [selectedModel, setSelectedModel] = useState('agnes-video-2.5-flash');
  const [pollFailed, setPollFailed] = useState(false);
  const [pollToken, setPollToken] = useState(0);

  useEffect(() => {
    if (!taskId || status === 'completed' || status === 'failed' || pollFailed) {
      return undefined;
    }

    // 退避轮询：从 3s 逐次 +1s，封顶 10s，减少对外部 API 的透传查询
    let cancelled = false;
    let timer = null;
    let delay = POLL_BASE_INTERVAL;
    let failCount = 0;

    const poll = async () => {
      if (cancelled) return;
      try {
        const result = await videoAPI.getStatus(taskId);
        if (cancelled) return;
        failCount = 0;

        setStatus(result.status);
        setProgress(result.progress || 0);
        if (result.result_url) {
          setResultUrl(result.result_url);
        }

        if (result.status === 'completed') {
          message.success('视频生成完成！');
          return;
        }
        if (result.status === 'failed') {
          message.error('视频生成失败');
          return;
        }
      } catch (error) {
        failCount += 1;
        console.error('获取状态失败:', error);
        // 连续失败（如断网）则停止轮询，避免无限重试，由用户手动重试
        if (failCount >= 3) {
          setPollFailed(true);
          return;
        }
      }
      if (cancelled) return;
      delay = Math.min(delay + POLL_STEP, POLL_MAX_INTERVAL);
      timer = setTimeout(poll, delay);
    };

    timer = setTimeout(poll, delay);

    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [taskId, status, pollToken, pollFailed]);

  const onFinish = async (values) => {
    setLoading(true);
    setStatus(null);
    setTaskId(null);
    setProgress(0);
    setResultUrl(null);
    setPollFailed(false);

    try {
      const isTeleai = values.model === TELEAI_VIDEO_MODEL;
      const params = {
        prompt: values.prompt,
        model: values.model,
        mode,
        seconds: values.seconds,
        aspect_ratio: values.aspect_ratio,
      };
      if (isTeleai) {
        params.resolution = values.resolution || '720P';
        params.audio = values.audio !== false;
        params.watermark = !!values.watermark;
      }
      if (values.seed) {
        params.seed = values.seed;
      }
      if (mode === 'keyframe') {
        if (values.first_frame) params.first_frame = values.first_frame.trim();
        if (values.last_frame) params.last_frame = values.last_frame.trim();
      } else if (mode === 'reference' && !isTeleai) {
        const images = splitLines(values.images_text);
        const audios = splitLines(values.audios_text);
        if (images.length) params.images = images;
        if (audios.length) params.audios = audios;
      }

      const response = await videoAPI.generate(params);

      setTaskId(response.task_id);
      setStatus(response.status);
      setResultUrl(null);
      message.success('视频生成任务已创建！');
    } catch (error) {
      message.error(error.response?.data?.detail || '视频生成失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  const isProcessing = ['pending', 'queued', 'in_progress', 'processing'].includes(status);

  return (
    <div className="video-generator-container">
      <Row gutter={16} align="top" style={{ height: '100%' }}>
        <Col xs={24} lg={9} style={{ height: '100%', overflowY: 'auto' }}>
          <Card title="视频生成" styles={{ body: { padding: 16 } }}>
            <Form
              form={form}
              layout="vertical"
              onFinish={onFinish}
              initialValues={{
                model: 'agnes-video-2.5-flash',
                seconds: '5',
                aspect_ratio: '16:9',
                resolution: '720P',
                audio: true,
                watermark: false,
              }}
            >
              <Form.Item
                name="prompt"
                label={
                  <LabelWithTip
                    text="视频描述"
                    tip="描述视频内容。参考素材模式可用 <Picture N>、<Audio N> 指代素材。"
                  />
                }
                rules={[{ required: true, message: '请输入视频描述' }]}
                extra={<SuggestionPanel type="video" onPick={(t) => form.setFieldsValue({ prompt: t })} />}
              >
                <TextArea rows={3} placeholder="例如：一只小猫在沙滩上行走，日落时分，柔和海浪，温暖金色光线" />
              </Form.Item>

              <Row gutter={12}>
                <Col xs={24} sm={12}>
                  <Form.Item
                    name="model"
                    label={<LabelWithTip text="模型" tip="当前仅 Agnes Video 2.5 Flash 免费。" />}
                    rules={[{ required: true, message: '请选择模型' }]}
                  >
                    <Select
                      placeholder="选择模型"
                      onChange={(value) => {
                        setSelectedModel(value);
                        if (value === TELEAI_VIDEO_MODEL) {
                          form.setFieldsValue({ seconds: '5', resolution: '720P', audio: true, watermark: false });
                        }
                      }}
                    >
                      <OptGroup label="Agnes">
                        <Option value="agnes-video-2.5-flash">Video 2.5 Flash（免费）</Option>
                        <Option value="agnes-video-2.5" disabled>Video 2.5（付费）</Option>
                      </OptGroup>
                      <OptGroup label="星辰 TeleAI">
                        <Option value={TELEAI_VIDEO_MODEL}>Xing-Video2.0（免费）</Option>
                      </OptGroup>
                    </Select>
                  </Form.Item>
                </Col>
                <Col xs={24} sm={12}>
                  <Form.Item
                    label={<LabelWithTip text="模式" tip="text 纯文本；keyframe 首尾帧；reference 参考素材。" />}
                  >
                    <Select value={mode} onChange={setMode}>
                      <Option value="text">文生视频</Option>
                      <Option value="keyframe">首尾帧</Option>
                      {selectedModel !== TELEAI_VIDEO_MODEL && (
                        <Option value="reference">参考素材</Option>
                      )}
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              {mode === 'keyframe' && (
                <Row gutter={12}>
                  <Col xs={24} sm={12}>
                    <Form.Item
                      name="first_frame"
                      label={<LabelWithTip text="首帧图 URL" tip="与尾帧至少填一个。" />}
                    >
                      <Input placeholder="https://..." />
                    </Form.Item>
                  </Col>
                  <Col xs={24} sm={12}>
                    <Form.Item
                      name="last_frame"
                      label={<LabelWithTip text="尾帧图 URL" tip="与首帧至少填一个。" />}
                    >
                      <Input placeholder="https://..." />
                    </Form.Item>
                  </Col>
                </Row>
              )}

              {mode === 'reference' && (
                <>
                  <Form.Item
                    name="images_text"
                    label={<LabelWithTip text="参考图 URL" tip="每行一个，最多 5 张。" />}
                  >
                    <TextArea rows={2} placeholder={'https://example.com/1.png'} />
                  </Form.Item>
                  <Form.Item
                    name="audios_text"
                    label={<LabelWithTip text="参考音频 URL" tip="每行一个，最多 3 段。" />}
                  >
                    <TextArea rows={1} placeholder={'https://example.com/a.mp3'} />
                  </Form.Item>
                </>
              )}

              <Row gutter={12}>
                <Col xs={24} sm={12}>
                  <Form.Item
                    name="seconds"
                    label={(
                      <LabelWithTip
                        text="时长"
                        tip={selectedModel === TELEAI_VIDEO_MODEL ? '5-15 秒，默认 5 秒。' : '4-12 秒，默认 5 秒。'}
                      />
                    )}
                    rules={[{ required: true, message: '请选择时长' }]}
                  >
                    <Select placeholder="选择时长">
                      {(selectedModel === TELEAI_VIDEO_MODEL ? TELEAI_SECONDS : AGNES_SECONDS).map((s) => (
                        <Option key={s} value={String(s)}>{s} 秒</Option>
                      ))}
                    </Select>
                  </Form.Item>
                </Col>
                <Col xs={24} sm={12}>
                  <Form.Item
                    name="aspect_ratio"
                    label={<LabelWithTip text="画幅" tip="16:9 横屏，9:16 竖屏，1:1 方形。" />}
                    rules={[{ required: true, message: '请选择画幅' }]}
                  >
                    <Select placeholder="选择画幅">
                      <Option value="16:9">16:9</Option>
                      <Option value="9:16">9:16</Option>
                      <Option value="1:1">1:1</Option>
                      <Option value="4:3">4:3</Option>
                      <Option value="3:4">3:4</Option>
                      <Option value="21:9">21:9</Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              {selectedModel === TELEAI_VIDEO_MODEL && (
                <>
                  <Form.Item
                    name="resolution"
                    label={<LabelWithTip text="分辨率" tip="720P 或 480P，默认 720P。" />}
                  >
                    <Select placeholder="选择分辨率">
                      <Option value="720P">720P</Option>
                      <Option value="480P">480P</Option>
                    </Select>
                  </Form.Item>
                  <Form.Item
                    name="audio"
                    label={<LabelWithTip text="音频" tip="是否输出带声音的视频，默认开启。" />}
                    valuePropName="checked"
                  >
                    <Switch />
                  </Form.Item>
                  <Form.Item
                    name="watermark"
                    label={<LabelWithTip text="AI 标识" tip="是否在画面右下角添加显式「AI生成」角标，默认关闭。" />}
                    valuePropName="checked"
                  >
                    <Switch />
                  </Form.Item>
                </>
              )}

              <Form.Item
                name="seed"
                label={<LabelWithTip text="随机种子（可选）" tip="同值可复现相似结果，留空随机。" />}
              >
                <InputNumber min={0} max={999999} placeholder="留空为随机" style={{ width: '100%' }} />
              </Form.Item>

              <Form.Item style={{ marginBottom: 0 }}>
                <Button type="primary" htmlType="submit" loading={loading} disabled={isProcessing} block>
                  {isProcessing ? '生成中...' : '生成视频'}
                </Button>
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col xs={24} lg={15} style={{ height: '100%', overflowY: 'auto' }}>
          {loading ? (
            <Card styles={{ body: { padding: 16 } }}>
              <div style={{ textAlign: 'center', padding: '60px 0' }}>
                <Spin size="large" />
                <p style={{ marginTop: 16 }}>正在创建视频任务...</p>
              </div>
            </Card>
          ) : taskId ? (
            <Card
              title="生成进度"
              styles={{ body: { padding: 16 } }}
              extra={
                status === 'completed' && resultUrl ? (
                  <Button
                    size="small"
                    icon={<DownloadOutlined />}
                    onClick={() => downloadFile(resultUrl, taskId)}
                  >
                    下载
                  </Button>
                ) : undefined
              }
            >
              <div className="result-container">
                {status === 'completed' && (
                  <Alert
                    type="warning"
                    showIcon
                    style={{ marginBottom: 12 }}
                    message="视频已生成：云端链接可能过期，建议点「下载」保存到本地。"
                  />
                )}
                <p><strong>任务ID:</strong> {taskId}</p>
                <p><strong>状态:</strong> {STATUS_LABEL[status] || status}</p>
                {isProcessing && (
                  status === 'in_progress' || status === 'processing' ? (
                    <Progress percent={progress || 0} status="active" />
                  ) : (
                    <span style={{ color: '#888' }}>排队等待中，尚未开始生成...</span>
                  )
                )}
                {status === 'completed' && resultUrl && (
                  <div style={{ marginTop: 16 }}>
                    <video controls autoPlay className="result-video">
                      <source src={resultUrl} type="video/mp4" />
                      您的浏览器不支持视频播放
                    </video>
                  </div>
                )}
                {status === 'completed' && !resultUrl && (
                  <p style={{ color: '#52c41a' }}>视频生成完成！</p>
                )}
                {status === 'failed' && (
                  <p style={{ color: '#ff4d4f' }}>视频生成失败</p>
                )}
                {pollFailed && (
                  <div style={{ marginTop: 12, color: '#d46b08' }}>
                    网络连接失败，已停止查询。
                    <Button
                      size="small"
                      style={{ marginLeft: 8 }}
                      onClick={() => {
                        setPollFailed(false);
                        setPollToken((t) => t + 1);
                      }}
                    >
                      重新查询
                    </Button>
                  </div>
                )}
              </div>
            </Card>
          ) : (
            <Card styles={{ body: { padding: 16 } }}>
              <Empty description="配置左侧参数后，点击「生成视频」" style={{ padding: '80px 0' }} />
            </Card>
          )}
        </Col>
      </Row>
    </div>
  );
};

export default VideoGenerator;
