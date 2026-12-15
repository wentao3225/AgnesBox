import React from 'react';
import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom';
import { Layout, ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { PictureOutlined, VideoCameraOutlined, HistoryOutlined } from '@ant-design/icons';
import ImageGenerator from './pages/ImageGenerator';
import VideoGenerator from './pages/VideoGenerator';
import History from './pages/History';
import './App.css';

const { Content } = Layout;

const FONT_STACK =
  "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif";

const NAV_ITEMS = [
  { to: '/', label: '图片生成', icon: PictureOutlined, end: true },
  { to: '/video', label: '视频生成', icon: VideoCameraOutlined },
  { to: '/history', label: '历史记录', icon: HistoryOutlined },
];

function AppShell() {
  return (
    <Layout className="app-layout">
      <header className="app-header">
        <div className="brand">
          <span className="logo-mark">A</span>
          <span className="brand-name">AgnesBox</span>
        </div>
        <nav className="top-nav">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
              >
                <Icon />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </header>
      <Content className="app-content">
        <Routes>
          <Route path="/" element={<ImageGenerator />} />
          <Route path="/video" element={<VideoGenerator />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </Content>
    </Layout>
  );
}

function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          // Docker 设计规范（DESIGN.md）：单一品牌蓝 + 暖白画布 + 近黑墨色
          colorPrimary: '#475bff',
          colorInfo: '#475bff',
          colorLink: '#475bff',
          colorText: '#101010',
          colorTextSecondary: '#3f4348',
          colorTextTertiary: '#606369',
          colorBorder: '#d4d3d0',
          colorBorderSecondary: '#e2e1de',
          colorBgLayout: '#fffdfa',
          colorBgContainer: '#fffdfa',
          borderRadius: 3,
          fontFamily: FONT_STACK,
        },
        components: {
          Card: { borderRadiusLG: 3, headerFontSize: 16 },
          Button: { controlHeight: 36, fontWeight: 400 },
          Input: { borderRadius: 0 },
          Select: { borderRadius: 0 },
          InputNumber: { borderRadius: 0 },
          Tag: { borderRadiusSM: 3 },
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
