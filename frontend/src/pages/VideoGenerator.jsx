import React, { useState, useEffect } from 'react';
import { Form, Input, Select, InputNumber, Button, Card, message, Spin, Progress, Tooltip } from 'antd';
import { InfoCircleOutlined } from '@ant-design/icons';
import { videoAPI } from '../services/api';

const { TextArea } = Input;
const { Option } = Select;

const VideoGenerator = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [taskId, setTaskId] = useState(null);
  const [videoId, setVideoId] = useState(null);
  const [status, setStatus] = useState(null);
  const [progress, setProgress] = useState(0);
  const [resultUrl, setResultUrl] = useState(null);
  const [selectedModel, setSelectedModel] = useState('agnes-video-v2.0');

  useEffect(() => {
    let interval;
    if (taskId && status !== 'completed' && status !== 'failed') {
      interval = setInterval(async () => {
        try {
          const result = await videoAPI.getStatus(taskId);
          setStatus(result.status);
          setProgress(result.progress || 0);
          
          if (result.result_url) {
            setResultUrl(result.result_url);
          }
          
          if (result.status === 'completed') {
            message.success('视频生成完成！');
            clearInterval(interval);
          } else if (result.status === 'failed') {
            message.error('视频生成失败');
            clearInterval(interval);
          }
        } catch (error) {
          console.error('获取状态失败:', error);
        }
      }, 3000); // 每3秒查询一次
    }
    
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [taskId, status]);

  const onFinish = async (values) => {
    setLoading(true);
    setStatus(null);
    setTaskId(null);
    setProgress(0);
    setResultUrl(null);
    try {
      const params = {
        prompt: values.prompt,
        model: values.model,
      };

      if (values.model === 'agnes-video-v2.0') {
        // V2.0 使用 width/height/num_frames/frame_rate
        params.width = values.width;
        params.height = values.height;
        params.num_frames = values.num_frames;
        params.frame_rate = values.frame_rate;
        if (values.negative_prompt) {
          params.negative_prompt = values.negative_prompt;
        }
      } else if (values.model === 'agnes-video-2.5-flash') {
        // 2.5 Flash 使用 seconds/aspect_ratio/seed
        params.seconds = values.seconds;
        params.aspect_ratio = values.aspect_ratio;
        if (values.seed) {
          params.seed = values.seed;
        }
      }

      const response = await videoAPI.generate(params);
      
      setTaskId(response.task_id);
      setVideoId(response.video_id);
      setStatus(response.status);
      setResultUrl(null);
      message.success('视频生成任务已创建！');
    } catch (error) {
      message.error(error.response?.data?.detail || '视频生成失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="video-generator-container">
      <Card title="视频生成" style={{ marginBottom: 24 }}>
        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            model: 'agnes-video-v2.0',
            width: 1152,
            height: 768,
            num_frames: 121,
            frame_rate: 24,
            seconds: '5',
            aspect_ratio: '16:9',
          }}
        >
          <Form.Item
            name="prompt"
            label="视频描述"
            rules={[{ required: true, message: '请输入视频描述' }]}
          >
            <TextArea
              rows={4}
              placeholder="描述你想要生成的视频内容，例如：一只小猫在沙滩上行走，日落时分，柔和的海浪，温暖的金色光线"
            />
          </Form.Item>

          <Form.Item
            name="model"
            label="选择模型"
            rules={[{ required: true, message: '请选择模型' }]}
          >
            <Select 
              placeholder="选择视频生成模型"
              onChange={(value) => setSelectedModel(value)}
            >
              <Option value="agnes-video-v2.0">Agnes Video V2.0 - 免费</Option>
              <Option value="agnes-video-2.5" disabled>Agnes Video 2.5 - $0.025/秒起</Option>
              <Option value="agnes-video-2.5-flash">Agnes Video 2.5 Flash - 免费</Option>
            </Select>
          </Form.Item>

          {/* V2.0 参数 */}
          {selectedModel === 'agnes-video-v2.0' && (
            <>
              <Form.Item label={
                <span>
                  视频尺寸
                  <Tooltip title="直接指定视频的宽度和高度像素值。不支持的尺寸会自动映射到最接近的标准档位（480p/720p/1080p）。">
                    <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                  </Tooltip>
                </span>
              }>
                <div style={{ display: 'flex', gap: 16 }}>
                  <Form.Item name="width" style={{ marginBottom: 0 }}>
                    <InputNumber min={320} max={1920} placeholder="宽度" style={{ width: 120 }} />
                  </Form.Item>
                  <span style={{ lineHeight: '32px' }}>x</span>
                  <Form.Item name="height" style={{ marginBottom: 0 }}>
                    <InputNumber min={320} max={1080} placeholder="高度" style={{ width: 120 }} />
                  </Form.Item>
                </div>
              </Form.Item>

              <Form.Item label={
                <span>
                  帧数与帧率
                  <Tooltip title={
                    <div>
                      <p><strong>帧数</strong>：视频总帧数，必须 ≤ 441 且遵循 8n+1 规则（如 81/121/241/441）</p>
                      <p><strong>帧率</strong>：每秒播放的帧数，24-30 较流畅</p>
                      <p><strong>时长</strong> = 帧数 ÷ 帧率（如 121÷24≈5秒）</p>
                    </div>
                  }>
                    <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                  </Tooltip>
                </span>
              }>
                <div style={{ display: 'flex', gap: 16 }}>
                  <Form.Item name="num_frames" style={{ marginBottom: 0 }}>
                    <InputNumber min={9} max={441} placeholder="帧数" style={{ width: 120 }} />
                  </Form.Item>
                  <Form.Item name="frame_rate" style={{ marginBottom: 0 }}>
                    <InputNumber min={1} max={60} placeholder="帧率" style={{ width: 120 }} />
                  </Form.Item>
                </div>
              </Form.Item>

              <Form.Item name="negative_prompt" label="负面提示词（可选）">
                <TextArea
                  rows={2}
                  placeholder="描述你不想在视频中出现的内容，例如：模糊、低质量、变形"
                />
              </Form.Item>
            </>
          )}

          {/* 2.5 Flash 参数 */}
          {selectedModel === 'agnes-video-2.5-flash' && (
            <>
              <Form.Item
                name="seconds"
                label={
                  <span>
                    视频时长
                    <Tooltip title="视频时长，单位为秒。支持 4-12 秒，建议 5 秒左右。时长越长生成时间越久。">
                      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                    </Tooltip>
                  </span>
                }
                rules={[{ required: true, message: '请选择视频时长' }]}
              >
                <Select placeholder="选择视频时长">
                  <Option value="4">4 秒</Option>
                  <Option value="5">5 秒</Option>
                  <Option value="6">6 秒</Option>
                  <Option value="7">7 秒</Option>
                  <Option value="8">8 秒</Option>
                  <Option value="9">9 秒</Option>
                  <Option value="10">10 秒</Option>
                  <Option value="11">11 秒</Option>
                  <Option value="12">12 秒</Option>
                </Select>
              </Form.Item>

              <Form.Item
                name="aspect_ratio"
                label={
                  <span>
                    画幅比例
                    <Tooltip title="控制视频画面的宽高比。16:9 适合横屏播放，9:16 适合手机竖屏短视频，1:1 适合社交媒体。">
                      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                    </Tooltip>
                  </span>
                }
                rules={[{ required: true, message: '请选择画幅比例' }]}
              >
                <Select placeholder="选择画幅比例">
                  <Option value="16:9">16:9 - 横屏（默认）</Option>
                  <Option value="9:16">9:16 - 手机竖屏</Option>
                  <Option value="1:1">1:1 - 正方形</Option>
                  <Option value="4:3">4:3 - 传统横版</Option>
                  <Option value="3:4">3:4 - 竖版</Option>
                  <Option value="21:9">21:9 - 超宽银幕</Option>
                </Select>
              </Form.Item>

              <Form.Item
                name="seed"
                label={
                  <span>
                    随机种子（可选）
                    <Tooltip title="填入相同数字可生成相似结果，方便调试提示词。留空则每次随机生成不同效果。">
                      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                    </Tooltip>
                  </span>
                }
              >
                <InputNumber min={0} max={999999} placeholder="留空为随机" style={{ width: '100%' }} />
              </Form.Item>
            </>
          )}

          <Form.Item>
            <Button 
              type="primary" 
              htmlType="submit" 
              loading={loading} 
              disabled={status === 'queued' || status === 'in_progress' || status === 'pending'}
              block
            >
              {status === 'queued' || status === 'in_progress' || status === 'pending' ? '生成中...' : '生成视频'}
            </Button>
          </Form.Item>
        </Form>
      </Card>

      {taskId && (
        <Card title="生成进度">
          <div className="result-container">
            <p><strong>任务ID:</strong> {taskId}</p>
            <p><strong>状态:</strong> {status}</p>
            {(status === 'in_progress' || status === 'queued') && (
              <Progress percent={progress || 0} status="active" />
            )}
            {status === 'completed' && resultUrl && (
              <div style={{ marginTop: 16 }}>
                <video
                  controls
                  autoPlay
                  style={{ width: '100%', borderRadius: 8 }}
                >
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
          </div>
        </Card>
      )}
    </div>
  );
};

export default VideoGenerator;
