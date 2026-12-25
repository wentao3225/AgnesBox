import React, { useState, useCallback, useEffect } from 'react';
import { Form, Input, Select, Button, Card, Image, message, Spin, Progress, Tooltip, Upload, Row, Col, Empty, Alert, Switch, Typography } from 'antd';
import { InfoCircleOutlined, UploadOutlined, DeleteOutlined, DownloadOutlined, EyeOutlined } from '@ant-design/icons';
import { imageAPI } from '../services/api';
import { downloadFile } from '../services/download';
import SuggestionPanel from '../components/SuggestionPanel';

const { TextArea } = Input;
const { Option, OptGroup } = Select;

// 2.1/2.5 Flash 共用档位式 size + ratio 交互
const TIERED_MODELS = ['agnes-image-2.1-flash', 'agnes-image-2.5-flash'];
const isTieredModel = (model) => TIERED_MODELS.includes(model);

const TELEAI_IMAGE_MODEL = 'xing-image-2.0';
// 星兴用固定比例数组，值为 "宽,高" 字符串，提交时转数组
const TELEAI_RATIOS = [
  { label: '1:1', value: '1,1' },
  { label: '16:9', value: '16,9' },
  { label: '9:16', value: '9,16' },
  { label: '4:3', value: '4,3' },
  { label: '3:4', value: '3,4' },
  { label: '3:2', value: '3,2' },
  { label: '2:3', value: '2,3' },
];
const TELEAI_QUALITIES = ['highres', 'midres', 'normal', 'lowres'];

const LabelWithTip = ({ text, tip }) => (
  <span>
    {text}
    <Tooltip title={tip}>
      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
    </Tooltip>
  </span>
);

const readFileAsDataUrl = (file) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });

const ImageGenerator = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [selectedModel, setSelectedModel] = useState('agnes-image-2.5-flash');
  const [uploadedImages, setUploadedImages] = useState([]);
  const [imageUrlText, setImageUrlText] = useState('');
  const [progress, setProgress] = useState(0);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [imgSize, setImgSize] = useState(null);

  // 读取结果图真实像素尺寸（用于提示「原始分辨率」）。用 window.Image 显式加载，
  // 不依赖 antd Image 的 onLoad（其事件未必透传到 img）。
  useEffect(() => {
    const url = result?.result_url;
    if (!url) {
      setImgSize(null);
      return undefined;
    }
    let cancelled = false;
    const img = new window.Image();
    img.onload = () => {
      if (!cancelled) setImgSize({ w: img.naturalWidth, h: img.naturalHeight });
    };
    img.src = url;
    return () => {
      cancelled = true;
    };
  }, [result?.result_url]);

  // 图片是同步接口，上游无进度可报，这里用估算进度（先快后慢，封顶 90%）给出过程反馈
  useEffect(() => {
    if (!loading) {
      setProgress(0);
      return undefined;
    }
    const timer = setInterval(() => {
      setProgress((p) => {
        if (p >= 90) return p;
        const step = p < 50 ? 10 : p < 75 ? 5 : 2;
        return Math.min(p + step, 90);
      });
    }, 400);
    return () => clearInterval(timer);
  }, [loading]);

  const onFinish = useCallback(async (values) => {
    setLoading(true);
    setResult(null);
    try {
      const pastedUrls = imageUrlText
        .split('\n')
        .map((s) => s.trim())
        .filter(Boolean);
      const imageUrls = [...uploadedImages.map((img) => img.dataUrl), ...pastedUrls];

      const isTeleai = values.model === TELEAI_IMAGE_MODEL;
      const response = await imageAPI.generate({
        prompt: values.prompt,
        model: values.model,
        ...(isTeleai
          ? {
              resolution_ratio: String(values.resolution_ratio || '1,1')
                .split(',')
                .map(Number),
              quality: values.quality || 'normal',
              add_logo: !!values.add_logo,
            }
          : {
              size: values.size,
              ratio: isTieredModel(values.model) ? values.ratio : undefined,
              image_urls: imageUrls.length ? imageUrls : undefined,
            }),
      });
      setResult(response);
      message.success('图片生成成功！');
    } catch (error) {
      message.error(error.response?.data?.detail || '图片生成失败，请重试');
    } finally {
      setLoading(false);
    }
  }, [uploadedImages, imageUrlText]);

  const handleUpload = async (file) => {
    try {
      const dataUrl = await readFileAsDataUrl(file);
      setUploadedImages((prev) => [
        ...prev,
        { uid: `${file.uid}-${Date.now()}`, name: file.name, dataUrl },
      ]);
    } catch {
      message.error('图片读取失败');
    }
    return false; // 阻止 antd 自动上传，只用前端转出的 data URI
  };

  const removeUploaded = (uid) => {
    setUploadedImages((prev) => prev.filter((img) => img.uid !== uid));
  };

  return (
    <div className="image-generator-container">
      <Row gutter={16} align="top" style={{ height: '100%' }}>
        <Col xs={24} lg={9} style={{ height: '100%', overflowY: 'auto' }}>
          <Card title="图片生成" styles={{ body: { padding: 16 } }}>
            <Form
              form={form}
              layout="vertical"
              onFinish={onFinish}
              initialValues={{
                model: 'agnes-image-2.5-flash',
                size: '1K',
                ratio: '1:1',
                resolution_ratio: '1,1',
                quality: 'normal',
                add_logo: false,
              }}
            >
              <Form.Item
                name="prompt"
                label={
                  <LabelWithTip
                    text="图片描述"
                    tip="描述想要生成的画面内容；若上传了参考图，则填写对参考图的编辑/变换指令。"
                  />
                }
                rules={[{ required: true, message: '请输入图片描述' }]}
                extra={<SuggestionPanel type="image" onPick={(t) => form.setFieldsValue({ prompt: t })} />}
              >
                <TextArea rows={3} placeholder="描述你想要生成的图片内容，例如：一只可爱的猫咪在阳光下玩耍，高清摄影风格" />
              </Form.Item>

              <Row gutter={12}>
                <Col xs={24} sm={12}>
                  <Form.Item
                    name="model"
                    label={<LabelWithTip text="模型" tip="使用的图像模型。2.5 Flash 能力超过 2.1，接口一致。" />}
                    rules={[{ required: true, message: '请选择模型' }]}
                  >
                    <Select
                      placeholder="选择模型"
                      onChange={(value) => {
                        setSelectedModel(value);
                        if (value === TELEAI_IMAGE_MODEL) {
                          form.setFieldsValue({ resolution_ratio: '1,1', quality: 'normal', add_logo: false });
                        } else if (isTieredModel(value)) {
                          form.setFieldsValue({ size: '1K', ratio: '1:1' });
                        } else {
                          form.setFieldsValue({ size: '1024x1024' });
                        }
                      }}
                    >
                      <OptGroup label="Agnes">
                        <Option value="agnes-image-2.1-flash">Image 2.1 Flash</Option>
                        <Option value="agnes-image-2.5-flash">Image 2.5 Flash（推荐）</Option>
                      </OptGroup>
                      <OptGroup label="星辰 TeleAI">
                        <Option value={TELEAI_IMAGE_MODEL}>Xing-Image2.0（免费）</Option>
                      </OptGroup>
                    </Select>
                  </Form.Item>
                </Col>
                {isTieredModel(selectedModel) && (
                  <Col xs={24} sm={12}>
                    <Form.Item
                      name="size"
                      label={<LabelWithTip text="分辨率档位" tip="1K≈1024、2K≈2048、3K≈3072、4K≈4096，越高越清晰。" />}
                      rules={[{ required: true, message: '请选择档位' }]}
                    >
                      <Select placeholder="选择档位">
                        <Option value="1K">1K</Option>
                        <Option value="2K">2K</Option>
                        <Option value="3K">3K</Option>
                        <Option value="4K">4K</Option>
                      </Select>
                    </Form.Item>
                  </Col>
                )}
                {selectedModel === TELEAI_IMAGE_MODEL && (
                  <Col xs={24} sm={12}>
                    <Form.Item
                      name="resolution_ratio"
                      label={<LabelWithTip text="宽高比" tip="星兴支持 7 种固定比例，无档位尺寸。" />}
                      rules={[{ required: true, message: '请选择宽高比' }]}
                    >
                      <Select placeholder="选择宽高比">
                        {TELEAI_RATIOS.map((r) => (
                          <Option key={r.value} value={r.value}>{r.label}</Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>
                )}
              </Row>

              {isTieredModel(selectedModel) && (
                <Form.Item
                  name="ratio"
                  label={<LabelWithTip text="宽高比" tip="16:9 横版壁纸，9:16 手机竖屏，1:1 头像。" />}
                  initialValue="1:1"
                >
                  <Select placeholder="选择宽高比">
                    <Option value="1:1">1:1</Option>
                    <Option value="3:4">3:4</Option>
                    <Option value="4:3">4:3</Option>
                    <Option value="16:9">16:9</Option>
                    <Option value="9:16">9:16</Option>
                    <Option value="2:3">2:3</Option>
                    <Option value="3:2">3:2</Option>
                    <Option value="21:9">21:9</Option>
                  </Select>
                </Form.Item>
              )}

              {selectedModel === TELEAI_IMAGE_MODEL && (
                <>
                  <Form.Item
                    name="quality"
                    label={<LabelWithTip text="生成质量" tip="highres 最清晰但较慢，midres 最快，normal 均衡。" />}
                  >
                    <Select placeholder="选择质量">
                      {TELEAI_QUALITIES.map((q) => (
                        <Option key={q} value={q}>{q}</Option>
                      ))}
                    </Select>
                  </Form.Item>
                  <Form.Item
                    name="add_logo"
                    label={<LabelWithTip text="AI 标识" tip="是否在图片上添加显式「AI生成」标识。" />}
                    valuePropName="checked"
                  >
                    <Switch />
                  </Form.Item>
                </>
              )}

              {selectedModel !== TELEAI_IMAGE_MODEL && (
              <Form.Item
                label={
                  <LabelWithTip
                    text="参考图（可选）"
                    tip="图生图 / 多图合成。可上传本地图片或粘贴公开链接，前 3 张免费。"
                  />
                }
              >
                <Upload multiple accept="image/*" showUploadList={false} beforeUpload={handleUpload}>
                  <Button icon={<UploadOutlined />}>上传本地图片</Button>
                </Upload>
                {uploadedImages.length > 0 && (
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
                    {uploadedImages.map((img) => (
                      <div key={img.uid} style={{ position: 'relative' }}>
                        <img
                          src={img.dataUrl}
                          alt={img.name}
                          style={{ width: 56, height: 56, objectFit: 'cover', borderRadius: 4, border: '1px solid #d9d9d9' }}
                        />
                        <Button
                          size="small"
                          danger
                          icon={<DeleteOutlined />}
                          onClick={() => removeUploaded(img.uid)}
                          style={{ position: 'absolute', top: 0, right: 0, padding: 0, width: 18, height: 18 }}
                        />
                      </div>
                    ))}
                  </div>
                )}
                <TextArea
                  rows={1}
                  value={imageUrlText}
                  onChange={(e) => setImageUrlText(e.target.value)}
                  placeholder="或粘贴图片链接，每行一个"
                  style={{ marginTop: 8 }}
                />
              </Form.Item>
              )}

              <Form.Item style={{ marginBottom: 0 }}>
                <Button type="primary" htmlType="submit" loading={loading} block>
                  生成图片
                </Button>
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col xs={24} lg={15} style={{ height: '100%', overflowY: 'auto' }}>
          {loading ? (
            <Card styles={{ body: { padding: 16 } }}>
              <div style={{ textAlign: 'center', padding: '48px 0' }}>
                <Spin size="large" />
                <p style={{ marginTop: 16 }}>正在生成图片，请稍候...</p>
                <Progress percent={progress} status="active" style={{ maxWidth: 420, margin: '16px auto 0' }} />
                <p style={{ color: '#999', fontSize: 12, marginTop: 8 }}>同步生成，进度为估算</p>
              </div>
            </Card>
          ) : result ? (
            <Card
              title="生成结果"
              styles={{ body: { padding: 16 } }}
              extra={
                result.result_url ? (
                  <span style={{ display: 'inline-flex', gap: 8 }}>
                    <Button
                      size="small"
                      icon={<EyeOutlined />}
                      onClick={() => setPreviewOpen(true)}
                    >
                      预览
                    </Button>
                    <Button
                      size="small"
                      icon={<DownloadOutlined />}
                      onClick={() => downloadFile(result.result_url, result.task_id)}
                    >
                      下载
                    </Button>
                  </span>
                ) : undefined
              }
            >
              <Alert
                type="warning"
                showIcon
                style={{ marginBottom: 12 }}
                message="图片已生成：云端链接可能过期，建议点「下载」保存到本地。"
              />
              <div className="result-container">
                {result.result_url && (
                  <div style={{ textAlign: 'center', marginBottom: 12 }}>
                    <Image
                      src={result.result_url}
                      alt={result.task_id}
                      style={{
                        maxWidth: '100%',
                        maxHeight: 'calc(100vh - 320px)',
                        objectFit: 'contain',
                        borderRadius: 10,
                      }}
                      preview={{
                        visible: previewOpen,
                        onVisibleChange: (v) => setPreviewOpen(v),
                      }}
                    />
                  </div>
                )}
                {imgSize && (
                  <p style={{ color: '#999', fontSize: 12, textAlign: 'center', marginBottom: 12 }}>
                    原始分辨率 {imgSize.w}×{imgSize.h} · 页面为缩放预览，下载可查看原图
                  </p>
                )}
                <p><strong>任务ID:</strong> {result.task_id}</p>
                <p><strong>状态:</strong> {result.status}</p>
                <p><strong>消息:</strong> {result.message}</p>
                {result.result_url && (
                  <div style={{ marginTop: 8 }}>
                    <strong>图片链接:</strong>
                    <Typography.Text
                      copyable={{ text: result.result_url }}
                      style={{ display: 'block', marginTop: 4, fontFamily: 'var(--font-mono)', fontSize: 12, wordBreak: 'break-all', color: 'var(--ink)' }}
                    >
                      {result.result_url}
                    </Typography.Text>
                  </div>
                )}
              </div>
            </Card>
          ) : (
            <Card styles={{ body: { padding: 16 } }}>
              <Empty description="配置左侧参数后，点击「生成图片」" style={{ padding: '80px 0' }} />
            </Card>
          )}
        </Col>
      </Row>
    </div>
  );
};

export default ImageGenerator;
