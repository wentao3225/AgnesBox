import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import { Layout, Menu, ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { PictureOutlined, VideoCameraOutlined, HistoryOutlined } from '@ant-design/icons';
import ImageGenerator from './pages/ImageGenerator';
import VideoGenerator from './pages/VideoGenerator';
import History from './pages/History';
import './App.css';

const { Header, Content, Sider } = Layout;

const ROUTE_MENU_KEYS = {
  '/': '1',
  '/video': '2',
  '/history': '3',
};

const FONT_STACK =
  "'Space Grotesk','DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif";

function AppShell() {
  const location = useLocation();
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        width={216}
        style={{ background: 'linear-gradient(180deg, #2A1F42 0%, #1B1330 100%)' }}
      >
        <div className="logo">
          <span className="logo-mark">A</span>
        </div>
        <Menu
          theme="dark"
          selectedKeys={[ROUTE_MENU_KEYS[location.pathname] || '1']}
          mode="inline"
          style={{ background: 'transparent', borderInlineEnd: 0 }}
        >
          <Menu.Item key="1" icon={<PictureOutlined />}>
            <Link to="/">图片生成</Link>
          </Menu.Item>
          <Menu.Item key="2" icon={<VideoCameraOutlined />}>
            <Link to="/video">视频生成</Link>
          </Menu.Item>
          <Menu.Item key="3" icon={<HistoryOutlined />}>
            <Link to="/history">历史记录</Link>
          </Menu.Item>
        </Menu>
      </Sider>
      <Layout>
        <Header
          style={{
            background: '#fff',
            padding: '0 24px',
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            borderBottom: '1px solid #EFE7FC',
          }}
        >
          <span className="brand-dot" />
          <h1 style={{ margin: 0, fontSize: 18, fontWeight: 600, letterSpacing: 0.2 }}>
            AgnesBox
          </h1>
          <span className="header-sub">AI 图片与视频创作</span>
        </Header>
        <Content
          style={{
            margin: '12px 16px',
            padding: 16,
            background: '#FAF5FF',
            minHeight: 280,
          }}
        >
          <Routes>
            <Route path="/" element={<ImageGenerator />} />
            <Route path="/video" element={<VideoGenerator />} />
            <Route path="/history" element={<History />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: '#7C3AED',
          colorInfo: '#7C3AED',
          colorLink: '#7C3AED',
          colorText: '#0F172A',
          colorTextSecondary: '#475569',
          colorBorder: '#EFE7FC',
          colorBorderSecondary: '#EFE7FC',
          colorBgLayout: '#FAF5FF',
          borderRadius: 10,
          fontFamily: FONT_STACK,
        },
        components: {
          Card: { borderRadiusLG: 14, headerFontSize: 16 },
          Button: { controlHeight: 36, fontWeight: 500 },
          Tag: { borderRadiusSM: 6 },
        },
      }}
    >
      <Router>
        <AppShell />
      </Router>
    </ConfigProvider>
  );
}

export default App;
