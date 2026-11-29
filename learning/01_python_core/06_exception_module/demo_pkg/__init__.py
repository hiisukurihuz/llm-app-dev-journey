"""最小包示例：__init__.py 让目录成为包，并用 __all__ 控制 from 包 import * 的导出面"""
from .greet import greet

__all__ = ["greet"]
