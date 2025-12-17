"""
晴海导航 - 测试数据生成脚本
生成海产品数据和海洋辐射污染数据

使用方法:
    Docker 环境:
        docker exec -it seafood_web python generate_data.py
    
    本地环境:
        python generate_data.py
"""

import os
import sys
import django
import random
from datetime import datetime, timedelta
from decimal import Decimal

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SeafoodManageSystem.settings')
django.setup()

from seafood.models import Product
from home.models import OceanNuclearPollution, Notice
from user.models import User

# ============================================
# 配置参数
# ============================================

# 海产品种类
SEAFOOD_TYPES = [
    '大黄鱼', '小黄鱼', '带鱼', '鲳鱼', '鲈鱼', '石斑鱼', '金枪鱼', '三文鱼',
    '鳕鱼', '比目鱼', '海鳗', '鲷鱼', '马鲛鱼', '沙丁鱼', '秋刀鱼',
    '对虾', '基围虾', '龙虾', '皮皮虾', '青蟹', '梭子蟹', '帝王蟹',
    '扇贝', '生蚝', '鲍鱼', '海参', '海胆', '蛤蜊', '花甲', '蚬子',
    '鱿鱼', '章鱼', '墨鱼', '海螺', '海蜇', '海带', '紫菜', '裙带菜'
]

# 中国沿海主要城市及其经纬度范围（产地）
COASTAL_REGIONS = [
    {'name': '大连', 'lat_range': (38.8, 39.2), 'lng_range': (121.4, 121.8)},
    {'name': '青岛', 'lat_range': (35.9, 36.3), 'lng_range': (120.1, 120.5)},
    {'name': '烟台', 'lat_range': (37.3, 37.7), 'lng_range': (121.2, 121.6)},
    {'name': '威海', 'lat_range': (37.1, 37.5), 'lng_range': (122.0, 122.4)},
    {'name': '连云港', 'lat_range': (34.5, 34.9), 'lng_range': (119.1, 119.5)},
    {'name': '上海', 'lat_range': (31.0, 31.4), 'lng_range': (121.4, 121.8)},
    {'name': '宁波', 'lat_range': (29.7, 30.1), 'lng_range': (121.5, 121.9)},
    {'name': '舟山', 'lat_range': (29.9, 30.3), 'lng_range': (122.1, 122.5)},
    {'name': '温州', 'lat_range': (27.8, 28.2), 'lng_range': (120.6, 121.0)},
    {'name': '福州', 'lat_range': (25.9, 26.3), 'lng_range': (119.2, 119.6)},
    {'name': '厦门', 'lat_range': (24.4, 24.8), 'lng_range': (118.0, 118.4)},
    {'name': '汕头', 'lat_range': (23.3, 23.7), 'lng_range': (116.6, 117.0)},
    {'name': '深圳', 'lat_range': (22.4, 22.8), 'lng_range': (113.8, 114.2)},
    {'name': '珠海', 'lat_range': (22.0, 22.4), 'lng_range': (113.5, 113.9)},
    {'name': '湛江', 'lat_range': (21.1, 21.5), 'lng_range': (110.3, 110.7)},
    {'name': '北海', 'lat_range': (21.3, 21.7), 'lng_range': (109.0, 109.4)},
    {'name': '海口', 'lat_range': (19.9, 20.3), 'lng_range': (110.2, 110.6)},
    {'name': '三亚', 'lat_range': (18.2, 18.6), 'lng_range': (109.4, 109.8)},
]

# 海洋辐射监测点（包括日本福岛附近、中国近海）
RADIATION_MONITORING_POINTS = [
    # 日本福岛周边（高辐射区）
    {'name': '福岛近海', 'lat_range': (37.0, 38.0), 'lng_range': (140.5, 142.0), 'base_count': 150, 'variance': 80},
    {'name': '日本东海岸', 'lat_range': (35.0, 37.0), 'lng_range': (139.5, 141.0), 'base_count': 80, 'variance': 40},
    {'name': '北太平洋', 'lat_range': (38.0, 42.0), 'lng_range': (145.0, 155.0), 'base_count': 50, 'variance': 30},
    
    # 中国近海（低辐射区，正常背景值）
    {'name': '渤海', 'lat_range': (37.5, 40.0), 'lng_range': (118.0, 122.0), 'base_count': 5, 'variance': 3},
    {'name': '黄海北部', 'lat_range': (35.0, 37.5), 'lng_range': (119.0, 124.0), 'base_count': 8, 'variance': 4},
    {'name': '黄海南部', 'lat_range': (32.0, 35.0), 'lng_range': (120.0, 125.0), 'base_count': 10, 'variance': 5},
    {'name': '东海北部', 'lat_range': (28.0, 32.0), 'lng_range': (121.0, 127.0), 'base_count': 15, 'variance': 8},
    {'name': '东海南部', 'lat_range': (24.0, 28.0), 'lng_range': (118.0, 125.0), 'base_count': 12, 'variance': 6},
    {'name': '台湾海峡', 'lat_range': (23.0, 26.0), 'lng_range': (117.0, 120.0), 'base_count': 8, 'variance': 4},
    {'name': '南海北部', 'lat_range': (18.0, 23.0), 'lng_range': (109.0, 117.0), 'base_count': 6, 'variance': 3},
]


def generate_id_number():
    """生成随机身份证号（模拟）"""
    # 地区码
    area_codes = ['110101', '310101', '330201', '350102', '440301', '370202']
    area = random.choice(area_codes)
    # 出生日期
    year = random.randint(1970, 2000)
    month = random.randint(1, 12)
    day = random.randint(1, 28)
    birth = f"{year}{month:02d}{day:02d}"
    # 顺序码
    seq = f"{random.randint(1, 999):03d}"
    # 校验码
    check = random.choice('0123456789X')
    return f"{area}{birth}{seq}{check}"


def generate_products(count=200):
    """生成海产品数据"""
    print(f"\n📦 开始生成 {count} 条海产品数据...")
    
    products = []
    now = datetime.now()
    
    for i in range(count):
        # 随机选择产地
        region = random.choice(COASTAL_REGIONS)
        lat = random.uniform(*region['lat_range'])
        lng = random.uniform(*region['lng_range'])
        
        # 随机选择海产品类型
        seafood_type = random.choice(SEAFOOD_TYPES)
        
        # 随机生产时间（过去60天内）
        days_ago = random.randint(0, 60)
        production_time = now - timedelta(days=days_ago, hours=random.randint(0, 23))
        
        # 保质期（7-30天不等）
        shelf_life = random.randint(7, 30)
        expiration_time = production_time + timedelta(days=shelf_life)
        
        # 状态：根据过期时间和随机概率决定
        # state=0 表示待售中（包括已过期但未售出的），state=1 表示已售出
        if expiration_time < now:
            # 过期产品：30%被售出，70%未售出（显示为过期）
            state = random.choices([0, 1], weights=[70, 30])[0]
        else:
            # 未过期产品：40%已售出，60%待售
            state = random.choices([0, 1], weights=[60, 40])[0]
        
        # 数量（0.5-50kg）
        quantity = round(random.uniform(0.5, 50), 2)
        
        product = Product(
            class_name=seafood_type,
            quantity=quantity,
            lat=round(lat, 6),
            lng=round(lng, 6),
            producer=generate_id_number(),
            production_time=production_time,
            expiration_time=expiration_time,
            state=state
        )
        products.append(product)
        
        if (i + 1) % 50 == 0:
            print(f"  已生成 {i + 1}/{count}...")
    
    # 批量创建
    Product.objects.bulk_create(products)
    print(f"✅ 海产品数据生成完成！共 {count} 条")
    
    # 统计信息
    total = Product.objects.count()
    sold = Product.objects.filter(state=1).count()
    unsold = Product.objects.filter(state=0).count()
    expired = Product.objects.filter(expiration_time__lt=now).count()
    print(f"  📊 统计：总计 {total}，已售出 {sold}，待售中 {unsold}，已过期 {expired}")


def generate_radiation_data(days=90):
    """
    生成海洋辐射污染数据
    为了支持折线图展示，需要生成连续日期的数据
    """
    print(f"\n☢️ 开始生成 {days} 天的辐射监测数据...")
    
    radiation_records = []
    today = datetime.now().date()
    
    # 为每个监测区域生成每天的数据
    for day_offset in range(days):
        current_date = today - timedelta(days=day_offset)
        
        for point in RADIATION_MONITORING_POINTS:
            # 每个区域每天生成多个监测点数据（2-5个）
            num_points = random.randint(2, 5)
            
            for _ in range(num_points):
                lat = random.uniform(*point['lat_range'])
                lng = random.uniform(*point['lng_range'])
                
                # 基础辐射值 + 随机波动
                base = point['base_count']
                variance = point['variance']
                
                # 添加时间趋势（模拟辐射扩散，越近日期值越高）
                time_factor = 1 + (days - day_offset) / days * 0.3
                
                # 添加季节因素（夏季略高）
                month = current_date.month
                season_factor = 1.2 if month in [6, 7, 8] else 1.0
                
                count = int(base * time_factor * season_factor + random.uniform(-variance, variance))
                count = max(1, count)  # 确保至少为1
                
                record = OceanNuclearPollution(
                    count=count,
                    lat=round(lat, 6),
                    lng=round(lng, 6),
                    date=current_date
                )
                radiation_records.append(record)
        
        if (day_offset + 1) % 30 == 0:
            print(f"  已生成 {day_offset + 1}/{days} 天数据...")
    
    # 批量创建
    OceanNuclearPollution.objects.bulk_create(radiation_records)
    print(f"✅ 辐射监测数据生成完成！共 {len(radiation_records)} 条")
    
    # 统计各区域数据
    print(f"  📊 监测区域统计：")
    for point in RADIATION_MONITORING_POINTS[:5]:
        avg_count = OceanNuclearPollution.objects.filter(
            lat__gte=point['lat_range'][0],
            lat__lte=point['lat_range'][1],
            lng__gte=point['lng_range'][0],
            lng__lte=point['lng_range'][1]
        ).values('count')
        if avg_count:
            avg = sum(r['count'] for r in avg_count) / len(avg_count)
            print(f"    - {point['name']}: 平均辐射值 {avg:.1f}")


def generate_test_users():
    """生成测试用户"""
    print("\n👤 创建测试用户...")
    
    test_users = [
        {'user_name': 'admin', 'password': 'admin123', 'email': 'admin@seafood.com', 'identity': 2},
        {'user_name': 'test', 'password': 'test123', 'email': 'test@seafood.com', 'identity': 1},
        {'user_name': 'demo', 'password': 'demo123', 'email': 'demo@seafood.com', 'identity': 1},
    ]
    
    from user.views import hash_code
    
    for user_data in test_users:
        if not User.objects.filter(user_name=user_data['user_name']).exists():
            user = User.objects.create(
                user_name=user_data['user_name'],
                password=hash_code(user_data['password']),
                email=user_data['email'],
                identity=user_data['identity']
            )
            print(f"  ✅ 创建用户: {user_data['user_name']} / {user_data['password']}")
        else:
            print(f"  ⏭️ 用户已存在: {user_data['user_name']}")


def clear_data():
    """清空现有数据"""
    print("\n🗑️ 清空现有数据...")
    
    product_count = Product.objects.count()
    radiation_count = OceanNuclearPollution.objects.count()
    
    Product.objects.all().delete()
    OceanNuclearPollution.objects.all().delete()
    
    print(f"  已删除 {product_count} 条海产品数据")
    print(f"  已删除 {radiation_count} 条辐射监测数据")


def main():
    """主函数"""
    print("=" * 50)
    print("🌊 晴海导航 - 测试数据生成器")
    print("=" * 50)
    
    # 询问是否清空数据
    if '--clear' in sys.argv or '-c' in sys.argv:
        clear_data()
    elif Product.objects.exists() or OceanNuclearPollution.objects.exists():
        print("\n⚠️ 检测到已有数据，是否清空？")
        print("  使用参数 --clear 或 -c 来清空数据后重新生成")
        print("  当前将追加数据...")
    
    # 生成数据
    generate_test_users()
    generate_products(count=200)  # 生成200条海产品
    generate_radiation_data(days=90)  # 生成90天的辐射数据
    
    print("\n" + "=" * 50)
    print("🎉 所有数据生成完成！")
    print("=" * 50)
    print("\n测试账号：")
    print("  - admin / admin123 (管理员)")
    print("  - test / test123 (普通用户)")
    print("  - demo / demo123 (普通用户)")
    print()


if __name__ == '__main__':
    main()
