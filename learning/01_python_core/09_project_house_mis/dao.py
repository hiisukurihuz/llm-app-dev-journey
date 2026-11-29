"""数据访问层（DAO）：只负责存取，不掺业务规则、不碰 UI"""
from abc import ABC, abstractmethod
from model import House

class HouseDao(ABC):
    # ★ 重点（多态落点）：业务层只依赖这个抽象接口，换存储不改 service / ui
    @abstractmethod
    def add(self, house: House): ...
    @abstractmethod
    def list_all(self): ...

class MemoryHouseDao(HouseDao):
    """内存实现；换成 CSV / MySQL 只需新增一个 HouseDao 子类"""
    def __init__(self):
        self._rows = []
    def add(self, house: House):
        self._rows.append(house)
    def list_all(self):
        return list(self._rows)

# 补充：README 验收标准 7 —— 换掉存储层要改几个文件？答案：只改 dao.py 一处
