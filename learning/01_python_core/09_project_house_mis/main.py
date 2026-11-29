"""阶段项目入口：组装三层（UI → Service → DAO），跑一遍最小闭环

跑法（仓库根）：python learning\\01_python_core\\09_project_house_mis\\main.py
"""
from dao import MemoryHouseDao
from service import HouseService
from ui import render

def main():
    # ★ 重点：换存储只改这一行（MemoryHouseDao → CsvHouseDao / MysqlHouseDao），下面全不动
    dao = MemoryHouseDao()
    svc = HouseService(dao)

    svc.add_house(1, "两居", "海淀", 500, 89.0)
    svc.add_house(2, "三居", "朝阳", 720, 120.0)
    svc.add_house(3, "一居", "海淀", 320, 55.0)

    print("房源列表：")
    render(dao.list_all())
    print(f"全城均价 {svc.avg_price()} 万 | 海淀均价 {svc.avg_price('海淀')} 万")

if __name__ == "__main__":
    main()
