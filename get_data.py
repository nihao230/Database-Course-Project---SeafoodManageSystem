import os
import django
import random
from datetime import datetime, timedelta, date

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "SeafoodManageSystem.settings")
django.setup()

from home.models import OceanNuclearPollution

def populate():
    print("正在生成'网格化'的污染数据...")
    
    # 核心修正：使用系统逻辑的“网格坐标”
    # 上海(31.23, 121.47) -> 网格坐标(30.0, 120.0)
    # 这样点击地图上海区域时，后台才能通过 int(31/2)*2=30 查到数据
    grid_lat = 30.0 
    grid_lng = 120.0
    
    center_date = date(2025, 12, 15)
    pollutions = []

    # 1. 生成时间序列数据 (用于折线图)
    print("生成时间趋势数据...")
    start_date = center_date - timedelta(days=30)
    end_date = center_date + timedelta(days=30)
    
    current_date = start_date
    while current_date <= end_date:
        offset = (current_date - center_date).days
        trend = 600 - abs(offset) * 10 
        count = trend + random.randint(-20, 20)
        
        p = OceanNuclearPollution(
            count=max(0, count),
            lat=grid_lat, # 存入 30.0
            lng=grid_lng, # 存入 120.0
            date=current_date
        )
        pollutions.append(p)
        current_date += timedelta(days=1)

    # 2. 生成热力图扩散数据 (视觉效果)
    # 为了让地图看起来不那么单调，我们在网格周围加一些随机点
    # 这些点主要用于看，不一定能被点击查询到
    print("生成热力图扩散点...")
    for _ in range(200):
        day_offset = random.randint(-2, 2)
        p_date = center_date + timedelta(days=day_offset)
        
        # 在上海附近随机撒点
        p = OceanNuclearPollution(
            count=random.randint(200, 800),
            lat=31.23 + random.uniform(-1.5, 1.5),
            lng=121.47 + random.uniform(-1.5, 1.5),
            date=p_date
        )
        pollutions.append(p)

    OceanNuclearPollution.objects.bulk_create(pollutions)
    print(f"完成！已写入 {len(pollutions)} 条数据。")

if __name__ == '__main__':
    populate()