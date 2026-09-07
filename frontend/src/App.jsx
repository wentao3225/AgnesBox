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

function AppShell() {
  const location = useLocation();
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider collapsible>
        <div className="logo" />
        <Menu
          theme="dark"
          selectedKeys={[ROUTE_MENU_KEYS[location.pathname] || '1']}
          mode="inline"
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
        <Header style={{ background: '#fff', padding: '0 24px', display: 'flex', alignItems: 'center' }}>
          <h1 style={{ margin: 0, fontSize: '20px' }}>AgnesBox - AI创作平台</h1>
        </Header>
        <Content style={{ margin: '24px 16px', padding: 24, background: '#fff', minHeight: 280 }}>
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
    <ConfigProvider locale={zhCN}>
      <Router>
        <AppShell />
      </Router>
    </ConfigProvider>
  );
}

export default App;
