import React, { useState } from 'react';
import { Form, Input, Select, Button, Card, message, Spin, Tooltip } from 'antd';
import { InfoCircleOutlined } from '@ant-design/icons';
import { imageAPI } from '../services/api';

const { TextArea } = Input;
const { Option } = Select;

const ImageGenerator = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [selectedModel, setSelectedModel] = useState('agnes-image-2.0-flash');

  const onFinish = async (values) => {
    setLoading(true);
    try {
      let size = values.size;
      // Image 2.1 Flash 使用 size + ratio 格式
      if (values.model === 'agnes-image-2.1-flash' && values.ratio) {
        size = values.size; // 1K, 2K, 3K, 4K
      }

      const response = await imageAPI.generate({
        prompt: values.prompt,
        size: size,
        model: values.model,
        ratio: values.model === 'agnes-image-2.1-flash' ? values.ratio : undefined,
      });
      
      setResult(response);
      message.success('图片生成成功！');
    } catch (error) {
      message.error(error.response?.data?.detail || '图片生成失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="image-generator-container">
      <Card title="图片生成" style={{ marginBottom: 24 }}>
        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            model: 'agnes-image-2.0-flash',
            size: '1024x1024',
          }}
        >
          <Form.Item
            name="prompt"
            label="图片描述"
            rules={[{ required: true, message: '请输入图片描述' }]}
          >
            <TextArea
              rows={4}
              placeholder="描述你想要生成的图片内容，例如：一只可爱的猫咪在阳光下玩耍，高清摄影风格"
            />
          </Form.Item>

          <Form.Item
            name="model"
            label="选择模型"
            rules={[{ required: true, message: '请选择模型' }]}
          >
            <Select 
              placeholder="选择图片生成模型"
              onChange={(value) => {
                setSelectedModel(value);
                // 切换模型时重置尺寸值
                if (value === 'agnes-image-2.1-flash') {
                  form.setFieldsValue({ size: '1K', ratio: '1:1' });
                } else {
                  form.setFieldsValue({ size: '1024x1024' });
                }
              }}
            >
              <Option value="agnes-image-2.0-flash">Agnes Image 2.0 Flash - 免费</Option>
              <Option value="agnes-image-2.1-flash">Agnes Image 2.1 Flash - 免费</Option>
            </Select>
          </Form.Item>

          {/* Image 2.0 Flash: 使用精确像素尺寸 */}
          {selectedModel === 'agnes-image-2.0-flash' && (
            <Form.Item
              name="size"
              label="图片尺寸"
              rules={[{ required: true, message: '请选择图片尺寸' }]}
            >
              <Select placeholder="选择图片尺寸">
                <Option value="1024x1024">1024x1024 (正方形)</Option>
                <Option value="1024x768">1024x768 (横版)</Option>
                <Option value="768x1024">768x1024 (竖版)</Option>
              </Select>
            </Form.Item>
          )}

          {/* Image 2.1 Flash: 使用 size + ratio 组合 */}
          {selectedModel === 'agnes-image-2.1-flash' && (
            <>
              <Form.Item
                name="size"
                label={
                  <span>
                    分辨率档位
                    <Tooltip title="1K 约 1024px，2K 约 2048px，3K 约 3072px，4K 约 4096px。档位越高图片越清晰，但生成时间可能更长。">
                      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                    </Tooltip>
                  </span>
                }
                rules={[{ required: true, message: '请选择分辨率档位' }]}
              >
                <Select placeholder="选择分辨率档位">
                  <Option value="1K">1K - 标清</Option>
                  <Option value="2K">2K - 高清</Option>
                  <Option value="3K">3K - 超清</Option>
                  <Option value="4K">4K - 极清</Option>
                </Select>
              </Form.Item>

              <Form.Item
                name="ratio"
                label={
                  <span>
                    宽高比
                    <Tooltip title="控制图片的宽度与高度比例。例如 16:9 适合横版壁纸，9:16 适合手机竖屏，1:1 适合头像。">
                      <InfoCircleOutlined style={{ marginLeft: 4, color: '#999' }} />
                    </Tooltip>
                  </span>
                }
                initialValue="1:1"
              >
                <Select placeholder="选择宽高比">
                  <Option value="1:1">1:1 - 正方形</Option>
                  <Option value="3:4">3:4 - 竖版</Option>
                  <Option value="4:3">4:3 - 横版</Option>
                  <Option value="16:9">16:9 - 宽屏</Option>
                  <Option value="9:16">9:16 - 手机竖屏</Option>
                  <Option value="2:3">2:3 - 竖版</Option>
                  <Option value="3:2">3:2 - 横版</Option>
                  <Option value="21:9">21:9 - 超宽银幕</Option>
                </Select>
              </Form.Item>
            </>
          )}

          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              生成图片
            </Button>
          </Form.Item>
        </Form>
      </Card>

      {loading && (
        <Card>
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <Spin size="large" />
            <p style={{ marginTop: 16 }}>正在生成图片，请稍候...</p>
          </div>
        </Card>
      )}

      {result && !loading && (
        <Card title="生成结果">
          <div className="result-container">
            {result.result_url && (
              <div style={{ textAlign: 'center', marginBottom: 16 }}>
                <img
                  src={result.result_url}
                  alt={result.task_id}
                  className="result-image"
                  style={{ maxWidth: '100%', borderRadius: 8 }}
                />
              </div>
            )}
            <p><strong>任务ID:</strong> {result.task_id}</p>
            <p><strong>状态:</strong> {result.status}</p>
            <p><strong>消息:</strong> {result.message}</p>
          </div>
        </Card>
      )}
    </div>
  );
};

export default ImageGenerator;
