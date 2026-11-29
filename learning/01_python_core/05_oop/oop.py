"""05 · 类与三大特性（封装 / 继承 / 多态） —— 精简复习骨架"""
from abc import ABC, abstractmethod
from dataclasses import dataclass

# ★ 重点：类属性被所有实例共享，实例属性写在 __init__ 里；可变类属性是经典坑
class Animal:
    kingdom = "动物界"          # 类属性
    def __init__(self, name):
        self.name = name        # 实例属性
    def speak(self):
        raise NotImplementedError   # 父类只定接口
    def __str__(self):          # 补充：定义打印样式，调试/日志友好
        return f"{self.__class__.__name__}({self.name})"

# 封装 + 继承 + 多态：子类各自实现 speak，调用方不判断类型
class Dog(Animal):
    def speak(self):
        return "汪汪"

class Cat(Animal):
    def speak(self):
        return "喵喵"

# ★ 重点：封装用 property 控制读写，把校验收进 setter，别散在业务代码里
class Product:
    def __init__(self, price):
        self.price = price      # 走 setter 校验
    @property
    def price(self):
        return self._price
    @price.setter
    def price(self, value):
        if value < 0:
            raise ValueError("价格不能为负")
        self._price = value

# 补充（常用）：@dataclass 自动生成 __init__/__repr__/__eq__，写纯数据类省模板
@dataclass
class Point:
    x: int
    y: int

# ★ 重点：ABC 定接口、强制子类实现 —— 09 项目的数据层就是这么解耦的
class Storage(ABC):
    @abstractmethod
    def save(self, obj):
        ...

def main():
    for a in (Dog("旺财"), Cat("咪咪")):
        print(f"多态: {a} 说 {a.speak()} | 类属性共享: {a.kingdom}")
    p = Product(10)
    p.price = 20
    print(f"property 校验后: {p.price} | dataclass: {Point(1, 2)}")
    try:
        Product(-1)
    except ValueError as e:
        print(f"封装拦住非法值: {e}")

if __name__ == "__main__":
    main()
