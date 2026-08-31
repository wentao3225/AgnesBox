"""
AgnesBox 构建脚本
用法：python build.py
"""
import subprocess
import shutil
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
DIST_DIR = ROOT_DIR / "dist"
BUILD_DIR = ROOT_DIR / "build"


def run(cmd: str, cwd: Path = None):
    """运行命令并检查结果"""
    print(f"  -> {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  [错误] {result.stderr}")
        sys.exit(1)
    return result.stdout


def step(msg: str):
    print(f"\n{'='*50}")
    print(f"  {msg}")
    print(f"{'='*50}")


def clean():
    step("清理旧构建")
    for d in [DIST_DIR, BUILD_DIR]:
        if d.exists():
            shutil.rmtree(d)
            print(f"  删除: {d}")


def build_frontend():
    step("构建前端 (React + Vite)")
    print("  安装依赖...")
    run("npm install", FRONTEND_DIR)
    print("  构建生产版本...")
    run("npm run build", FRONTEND_DIR)
    dist = FRONTEND_DIR / "dist"
    if not dist.exists():
        print("  [错误] 前端构建失败，dist 目录不存在")
        sys.exit(1)
    print(f"  前端构建完成: {dist}")


def copy_frontend_to_backend():
    step("复制前端文件到后端目录")
    src = FRONTEND_DIR / "dist"
    dst = BACKEND_DIR / "frontend"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    print(f"  {src} -> {dst}")


def copy_config():
    step("复制配置文件模板")
    src = ROOT_DIR / "config" / ".env.example"
    dst = BACKEND_DIR / "config"
    dst.mkdir(parents=True, exist_ok=True)
    if src.exists():
        shutil.copy2(src, dst / ".env.example")
        print(f"  复制 .env.example")
    else:
        print(f"  .env.example 不存在，跳过")


def build_exe():
    step("PyInstaller 打包")
    print("  安装/更新 PyInstaller...")
    run(f"{sys.executable} -m pip install pyinstaller --upgrade")

    print("  开始打包...")
    spec_file = BACKEND_DIR / "agnesbox.spec"
    cmd = (
        f'"{sys.executable}" -m PyInstaller '
        f'--noconfirm '
        f'--clean '
        f'--distpath "{DIST_DIR}" '
        f'--workpath "{BUILD_DIR}" '
        f'"{spec_file}"'
    )
    run(cmd)


def create_launch_bat():
    step("创建启动脚本")
    bat_content = f'''@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"
start "" agnesbox.exe
'''
    bat_path = DIST_DIR / "agnesbox" / "启动 AgnesBox.bat"
    bat_path.write_text(bat_content, encoding="utf-8")
    print(f"  创建: {bat_path}")


def print_result():
    step("构建完成！")
    exe_dir = DIST_DIR / "agnesbox"
    print(f"""
  输出目录: {exe_dir}

  文件结构:
    agnesbox/
    ├── agnesbox.exe          ← 双击运行
    ├── config/.env           ← 编辑此文件填入 API Key
    ├── agnesbox.db           ← 数据库（自动生成）
    └── _internal/            ← Python 依赖

  使用方法:
    1. 编辑 config/.env，填入 AGNES_API_KEY
    2. 双击 agnesbox.exe 或 启动 AgnesBox.bat
    3. 浏览器会自动打开 http://127.0.0.1:9000
""")


def main():
    print("AgnesBox 构建脚本")
    print(f"项目根目录: {ROOT_DIR}")

    clean()
    build_frontend()
    copy_frontend_to_backend()
    copy_config()
    build_exe()
    create_launch_bat()
    print_result()


if __name__ == "__main__":
    main()
