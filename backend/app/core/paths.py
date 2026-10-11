from pathlib import Path


def get_project_root() -> Path:
    """获取项目根目录：AgnesBox/"""
    # app/core/paths.py -> AgnesBox/
    return Path(__file__).resolve().parent.parent.parent.parent
