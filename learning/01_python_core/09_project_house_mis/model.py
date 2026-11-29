"""数据层：领域模型（只放数据与自身规则，不碰 IO、不负责打印）"""
from dataclasses import dataclass

@dataclass
class House:
    id: int
    title: str
    district: str
    price: int      # 总价（万）
    area: float     # 面积（㎡）

    @property
    def unit_price(self):
        # ★ 重点：领域规则收在模型自身，UI 层/业务层不用各写一遍
        return round(self.price * 10000 / self.area, 2) if self.area else 0
