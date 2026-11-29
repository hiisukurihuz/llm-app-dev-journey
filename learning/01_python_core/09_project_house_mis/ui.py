"""UI 层：只负责展示，不写业务规则、不碰存储（换成 Web / FastAPI 时换这一层）"""

def render(rows):
    for h in rows:
        print(f"  {h.id}. {h.district} {h.title} {h.price}万 / {h.area}㎡ / 单价 {h.unit_price}元")
