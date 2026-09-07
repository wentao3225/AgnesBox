"""
AgnesBox 启动入口
- 开发时：python run.py
- 打包后：双击 agnesbox.exe
"""
import uvicorn
import webbrowser
import threading
import time
import sys
import os
from pathlib import Path


def _get_project_root() -> Path:
    # run.py 在 app 包可导入（frozen 时 sys.path 尚未挂 _internal）之前就要用到根目录，
    # 因此独立实现，不复用 app.core.paths
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def _ensure_config(project_root: Path):
    """确保 config/.env 存在"""
    config_dir = project_root / "config"
    env_file = config_dir / ".env"
    if not env_file.exists():
        config_dir.mkdir(parents=True, exist_ok=True)
        env_file.write_text(
            "# AgnesBox 配置\n"
            "AGNES_API_KEY=\n"
            "AGNES_API_BASE_URL=https://apihub.agnes-ai.com\n"
            "DEBUG=false\n",
            encoding="utf-8",
        )
        print(f"[AgnesBox] 已创建配置文件: {env_file}")
        print("[AgnesBox] 请编辑 config/.env 填入你的 AGNES_API_KEY")
        return False
    return True


def _open_browser(host: str, port: int, delay: float = 1.5):
    """延迟打开浏览器"""
    time.sleep(delay)
    url = f"http://{host}:{port}"
    print(f"[AgnesBox] 打开浏览器: {url}")
    webbrowser.open(url)


def main():
    project_root = _get_project_root()

    # 切换工作目录
    os.chdir(str(project_root))

    # 打包后需要将 _internal 添加到 sys.path
    if getattr(sys, 'frozen', False):
        internal_dir = project_root / "_internal"
        if internal_dir.exists() and str(internal_dir) not in sys.path:
            sys.path.insert(0, str(internal_dir))

    # 确保配置文件存在
    if not _ensure_config(project_root):
        print("[AgnesBox] 请先编辑 config/.env 填入 AGNES_API_KEY，然后重新运行")
        input("按回车键退出...")
        return

    host = "127.0.0.1"
    port = 9000

    # 导入 app（必须在 sys.path 设置之后）
    from main import app

    # 后台线程打开浏览器
    browser_thread = threading.Thread(target=_open_browser, args=(host, port), daemon=True)
    browser_thread.start()

    print(f"[AgnesBox] 服务启动中: http://{host}:{port}")
    print("[AgnesBox] 按 Ctrl+C 停止服务")

    try:
        uvicorn.run(
            app,
            host=host,
            port=port,
            reload=False,
            log_level="info",
        )
    except KeyboardInterrupt:
        print("\n[AgnesBox] 服务已停止")


if __name__ == "__main__":
    main()
