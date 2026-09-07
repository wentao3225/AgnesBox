from pathlib import Path
import sys


def get_project_root() -> Path:
    """获取项目根目录：打包后为 exe 所在目录，开发时为 AgnesBox/"""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    # app/core/paths.py -> AgnesBox/
    return Path(__file__).resolve().parent.parent.parent.parent
