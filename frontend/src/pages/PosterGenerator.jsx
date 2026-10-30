import React, { useState, useEffect, useCallback } from 'react';
import { Card, Input, Select, Button, Steps, Spin, message, Collapse, Row, Col, Empty, Tag, Alert } from 'antd';
import { DownloadOutlined, ReloadOutlined, RocketOutlined } from '@ant-design/icons';
import { posterAPI } from '../services/api';

const { TextArea } = Input;

const LLM_PROVIDER_KEY = 'poster_llm_provider';
const IMAGE_PROVIDER_KEY = 'poster_image_provider';

const LLM_OPTIONS = [
  { value: 'agnes', label: 'Agnes 2.5 Flash（免费）' },
  { value: 'xiaomi', label: '小米 MiMo' },
];

const IMAGE_OPTIONS = [
  { value: 'bailian', label: '百炼（推荐：中文文字渲染准）' },
  { value: 'agnes', label: 'Agnes Image 2.5（风格强，中文长文本易错字）' },
];

const PosterGenerator = () => {
  const [step, setStep] = useState(0);
  const [content, setContent] = useState('');
  const [llmProvider, setLlmProvider] = useState('agnes');
  const [imageProvider, setImageProvider] = useState('bailian');

  const [stylesLoading, setStylesLoading] = useState(false);
  const [styles, setStyles] = useState([]);
  const [selectedStyle, setSelectedStyle] = useState(null);

  const [generating, setGenerating] = useState(false);
  const [cards, setCards] = useState([]);

  useEffect(() => {
    const savedLlm = localStorage.getItem(LLM_PROVIDER_KEY);
    const savedImage = localStorage.getItem(IMAGE_PROVIDER_KEY);
    if (savedLlm) setLlmProvider(savedLlm);
    if (savedImage) setImageProvider(savedImage);
  }, []);

  const handleLlmChange = (value) => {
    setLlmProvider(value);
    localStorage.setItem(LLM_PROVIDER_KEY, value);
  };

  const handleImageChange = (value) => {
    setImageProvider(value);
    localStorage.setItem(IMAGE_PROVIDER_KEY, value);
  };

  const handleGetStyles = useCallback(async () => {
    if (!content.trim()) {
      message.warning('请先把帖子内容粘贴进来');
      return;
    }
    setStylesLoading(true);
    setStyles([]);
    setSelectedStyle(null);
    try {
      const res = await posterAPI.getStyles({ content, llm_provider: llmProvider });
      setStyles(res.styles);
      setStep(1);
    } catch (error) {
      message.error(error.response?.data?.detail || '生成风格方案失败，请重试');
    } finally {
      setStylesLoading(false);
    }
  }, [content, llmProvider]);

  const handleGenerate = useCallback(async () => {
    if (!selectedStyle) {
      message.warning('请先选择一个风格方案');
      return;
    }
    setGenerating(true);
    setCards([]);
    setStep(2);
    try {
      const res = await posterAPI.generate({
        content,
        style: selectedStyle,
        llm_provider: llmProvider,
        image_provider: imageProvider,
      });
      setCards(res.cards);
    } catch (error) {
      message.error(error.response?.data?.detail || '生成失败，请重试');
      setStep(1);
    } finally {
      setGenerating(false);
    }
  }, [content, selectedStyle, llmProvider, imageProvider]);

  const handleReset = (keepContent = true) => {
    setStep(0);
    setStyles([]);
    setSelectedStyle(null);
    setCards([]);
    if (!keepContent) setContent('');
  };

  const okCount = cards.filter((c) => c.image_url).length;

  return (
    <div className="poster-generator-container" style={{ maxWidth: 960, margin: '0 auto' }}>
      <Card title="帖子转卡片" style={{ marginBottom: 24 }}>
        <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginBottom: 8 }}>
          <div>
            <div style={{ marginBottom: 4, color: '#888' }}>提示词模型（文本）</div>
            <Select value={llmProvider} onChange={handleLlmChange} style={{ width: 230 }} options={LLM_OPTIONS} />
          </div>
          <div>
            <div style={{ marginBottom: 4, color: '#888' }}>生图模型</div>
            <Select value={imageProvider} onChange={handleImageChange} style={{ width: 240 }} options={IMAGE_OPTIONS} />
          </div>
        </div>
        <div style={{ color: '#aaa', fontSize: 12 }}>配置保存在浏览器本地；对应 API Key 在 config/.env 中填写</div>
      </Card>

      <Steps
        current={step}
        items={[{ title: '贴入帖子' }, { title: '选择风格' }, { title: '生成卡片' }]}
        style={{ marginBottom: 24 }}
      />

      {step === 0 && (
        <Card title="1. 粘贴帖子内容">
          <TextArea
            rows={10}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder={'把 X / 其他平台刷到的清单式总结帖整个粘贴进来，例如：\n\n「2026 年最值得养成的 10 个习惯：\n1. 早起 30 分钟……\n2. 每周运动 3 次……\n……」'}
          />
          <Button
            type="primary"
            icon={<RocketOutlined />}
            loading={stylesLoading}
            onClick={handleGetStyles}
            block
            style={{ marginTop: 16 }}
          >
            {stylesLoading ? 'AI 正在设计风格方案...' : '生成风格方案'}
          </Button>
        </Card>
      )}

      {step === 1 && (
        <Card
          title="2. 选择风格与排版"
          extra={<Button onClick={() => handleReset(true)}>返回修改帖子</Button>}
        >
          <Row gutter={[16, 16]}>
            {styles.map((s) => {
              const selected = selectedStyle?.id === s.id;
              return (
                <Col span={8} key={s.id}>
                  <div
                    onClick={() => setSelectedStyle(s)}
                    style={{
                      height: '100%',
                      padding: 16,
                      borderRadius: 8,
                      cursor: 'pointer',
                      border: selected ? '2px solid #1677ff' : '1px solid #d9d9d9',
                      background: selected ? '#f0f7ff' : '#fff',
                      boxSizing: 'border-box',
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: 16, marginBottom: 8 }}>
                      {selected && <span style={{ color: '#1677ff', marginRight: 6 }}>✓</span>}
                      {s.name}
                    </div>
                    <div style={{ marginBottom: 8 }}>
                      <Tag color="blue">视觉</Tag>
                      <span style={{ fontSize: 13, color: '#555' }}>{s.vibe}</span>
                    </div>
                    <div>
                      <Tag color="purple">排版</Tag>
                      <span style={{ fontSize: 13, color: '#555' }}>{s.layout}</span>
                    </div>
                  </div>
                </Col>
              );
            })}
          </Row>
          <Button
            type="primary"
            block
            disabled={!selectedStyle}
            loading={generating}
            onClick={handleGenerate}
            style={{ marginTop: 20 }}
          >
            {generating ? '生成中...' : `用「${selectedStyle?.name || '所选风格'}」生成卡片`}
          </Button>
        </Card>
      )}

      {step === 2 && (
        <Card
          title="3. 生成结果"
          extra={
            <div>
              <Button onClick={() => setStep(1)} disabled={generating} style={{ marginRight: 8 }}>
                重选风格
              </Button>
              <Button icon={<ReloadOutlined />} onClick={() => handleGenerate()} disabled={generating}>
                重新生成
              </Button>
            </div>
          }
        >
          {generating && (
            <div style={{ textAlign: 'center', padding: '48px 0' }}>
              <Spin size="large" />
              <p style={{ marginTop: 16, color: '#666' }}>
                正在生成提示词并绘制卡片，内容较多时会自动分卡，约需 1-2 分钟，请勿关闭页面...
              </p>
            </div>
          )}

          {!generating && cards.length > 0 && (
            <>
              <Alert
                type={okCount === cards.length ? 'success' : 'warning'}
                showIcon
                style={{ marginBottom: 16 }}
                message={`共 ${cards.length} 张卡片，成功 ${okCount} 张${okCount < cards.length ? '（失败的可点"重新生成"重试）' : ''}`}
              />
              <Row gutter={[16, 16]}>
                {cards.map((card) => (
                  <Col span={8} key={card.page}>
                    <Card
                      size="small"
                      title={`第 ${card.page} / ${cards.length} 张`}
                      extra={
                        card.image_url ? (
                          <a href={card.image_url} target="_blank" rel="noreferrer" download>
                            <DownloadOutlined /> 下载
                          </a>
                        ) : null
                      }
                    >
                      {card.image_url ? (
                        <img src={card.image_url} alt={`卡片 ${card.page}`} style={{ width: '100%', borderRadius: 6 }} />
                      ) : (
                        <div
                          style={{
                            aspectRatio: '9 / 16',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            background: '#fff1f0',
                            color: '#cf1322',
                            borderRadius: 6,
                            padding: 12,
                            textAlign: 'center',
                            fontSize: 13,
                          }}
                        >
                          生成失败：{card.error}
                        </div>
                      )}
                      <Collapse
                        ghost
                        size="small"
                        style={{ marginTop: 8 }}
                        items={[{ key: '1', label: '查看生图提示词', children: <div style={{ fontSize: 12, color: '#666', whiteSpace: 'pre-wrap' }}>{card.prompt}</div> }]}
                      />
                    </Card>
                  </Col>
                ))}
              </Row>
              <Button block style={{ marginTop: 16 }} onClick={() => handleReset(true)}>
                再做一套（保留帖子内容）
              </Button>
            </>
          )}

          {!generating && cards.length === 0 && (
            <Empty description="生成失败，可返回重选风格" />
          )}
        </Card>
      )}
    </div>
  );
};

export default PosterGenerator;
