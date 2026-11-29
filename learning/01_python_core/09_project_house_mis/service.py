"""业务层：编排与校验，不关心数据存在哪、也不负责打印"""
from dao import HouseDao
from model import House

class HouseService:
    def __init__(self, dao: HouseDao):
        # ★ 重点：依赖注入 —— 存储对象从外面传进来，不在业务层里 new 具体实现
        self.dao = dao

    def add_house(self, id, title, district, price, area):
        # 补充：校验放业务层，DAO 只管存，UI 只管展示 —— 三层各干各的
        if price <= 0 or area <= 0:
            raise ValueError("价格与面积必须为正")
        self.dao.add(House(id, title, district, price, area))

    def avg_price(self, district=None):
        rows = [h for h in self.dao.list_all()
                if district is None or h.district == district]
        return round(sum(h.price for h in rows) / len(rows), 2) if rows else 0
