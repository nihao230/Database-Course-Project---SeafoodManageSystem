from django.shortcuts import render, redirect
from django.conf import settings
from django.db import connection
from django.db.models import Q
from user.models import User
from home.models import Notice, OceanNuclearPollution
from seafood.models import Product
import erniebot
import json
import re
from datetime import datetime

# ==========================================
# 1. 提示词构造类 (Prompt Generators)
# ==========================================

class SQLPrompt:
    def __init__(self) -> None:
        self.rulers = '''你是晴海导航的智能数据专家。你的任务是将用户的自然语言问题转化为结构化的JSON查询参数。
请严格遵守以下规则：
1. 只返回纯JSON数据，不要包含Markdown代码块（如```json），不要包含任何解释性文字。
2. 识别用户的意图：是查询"pollution"（污染）、"product"（水产品）还是"notice"（公告/通知）。
3. 如果用户只是闲聊（如"你好"、"谢谢"），返回 {"intent": "chat", "message": "..."}。
4. 智能提取时间、地点、关键词等信息。
'''

    def json_obj(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "intent": {"enum": ["data_query", "chat"], "description": "用户意图"},
                "message": {"type": "string", "description": "如果是闲聊，生成一句亲切的回复"},
                "table": {"enum": ["oceannuclearpollution", "product", "notice"], "description": "要查询的数据表"},
                "query_params": {
                    "type": "object",
                    "properties": {
                        "keywords": {"type": "string", "description": "模糊搜索关键词，如产品名、公告标题"},
                        "location": {"type": "object", "properties": {"lat": {"type": "number"}, "lng": {"type": "number"}}, "description": "地理位置坐标"},
                        "date_range": {
                            "type": "object", 
                            "properties": {
                                "start": {"type": "string", "format": "date"}, 
                                "end": {"type": "string", "format": "date"},
                                "specific": {"type": "string", "format": "date"}
                            }
                        },
                        "status": {"enum": ["sold", "unsold", "expired", "active"], "description": "状态筛选"},
                        "limit": {"type": "integer", "default": 20}
                    }
                }
            }
        }

    def __str__(self) -> str:
        example = '''
示例：
用户：查询上海附近的污染
JSON：{"intent": "data_query", "table": "oceannuclearpollution", "query_params": {"location": {"lat": 31.23, "lng": 121.47}}}

用户：看看有没有未售出的带鱼
JSON：{"intent": "data_query", "table": "product", "query_params": {"keywords": "带鱼", "status": "unsold"}}

用户：最近有什么重要通知吗
JSON：{"intent": "data_query", "table": "notice", "query_params": {"limit": 5}}

用户：你好呀
JSON：{"intent": "chat", "message": "你好！我是晴海智能助手，很高兴为你服务。"}
'''
        return self.rulers + "\n请根据Schema生成JSON：\n" + json.dumps(self.json_obj()) + example

# ==========================================
# 2. 文心一言 API 包装类
# ==========================================

class ErnieBotWrap():
    def __init__(self):
        erniebot.api_type = getattr(settings, 'ERNIE_API_TYPE', 'aistudio')
        erniebot.access_token = getattr(settings, 'ERNIE_ACCESS_TOKEN', '')
        self.model = 'ernie-3.5'

    def get_res_json(self, query, system_prompt):
        try:
            response = erniebot.ChatCompletion.create(
                model=self.model,
                messages=[{'role': 'user', 'content': query}],
                system=str(system_prompt),
                top_p=0.1,
                temperature=0.1,
                _config_=dict(api_type="AISTUDIO"),
            )
            result = response.get_result()
            print(f"AI Raw Response: {result}")
            
            # 增强的JSON提取逻辑
            match = re.search(r'\{.*\}', result, re.DOTALL)
            if match:
                json_str = match.group(0)
                # 修复常见的JSON格式错误
                json_str = json_str.replace("'", '"').replace("False", "false").replace("True", "true")
                return json.loads(json_str)
            return None
        except Exception as e:
            print(f"AI Error: {e}")
            return None

# ==========================================
# 3. 视图函数 (Views)
# ==========================================

from django.http import JsonResponse
from django.core.serializers import serialize

def chat_api(request):
    """智能聊天接口"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    if not request.session.get('is_login', None):
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    query = request.POST.get('query', '').strip()
    if not query:
        return JsonResponse({'type': 'chat', 'message': '请输入查询内容'})

    try:
        ernie = ErnieBotWrap()
        ai_res = ernie.get_res_json(query, SQLPrompt())
        
        if not ai_res:
            return JsonResponse({'type': 'chat', 'message': '抱歉，我暂时无法理解这个问题，请换个说法试试。'})

        if ai_res.get('intent') == 'chat':
            return JsonResponse({'type': 'chat', 'message': ai_res.get('message', '我在听！')})

        table = ai_res.get('table')
        params = ai_res.get('query_params', {})
        
        data = []
        result_type = ""
        message = ""

        if table == 'oceannuclearpollution':
            # 污染数据查询逻辑
            result_type = 'pollution'
            qs = OceanNuclearPollution.objects.all()
            
            # 地点筛选
            if 'location' in params and params['location'].get('lat'):
                lat = params['location']['lat']
                lng = params['location']['lng']
                # 简单的范围查询 (±2度)
                qs = qs.filter(lat__range=(lat-2, lat+2), lng__range=(lng-2, lng+2))
                message = f"为您查询到坐标 ({lat}, {lng}) 附近的污染数据"
            
            # 时间筛选
            date_info = params.get('date_range', {})
            if date_info.get('specific'):
                qs = qs.filter(date=date_info['specific'])
                message += f" ({date_info['specific']})"
            elif date_info.get('start'):
                qs = qs.filter(date__gte=date_info['start'])
            
            qs = qs.order_by('date')[:50]
            data = [
                {'count': item.count, 'lat': item.lat, 'lng': item.lng, 'date': item.date.strftime('%Y-%m-%d')}
                for item in qs
            ]
            if not message: message = "查询到的污染监测数据"

        elif table == 'product':
            # 产品查询逻辑
            result_type = 'products'
            qs = Product.objects.all()
            
            # 关键词模糊搜索
            if params.get('keywords'):
                qs = qs.filter(class_name__icontains=params['keywords'])
            
            # 状态筛选
            status = params.get('status')
            if status == 'sold':
                qs = qs.filter(state=1)
            elif status == 'unsold':
                qs = qs.filter(state=0)
            
            # 时间筛选
            date_info = params.get('date_range', {})
            if date_info.get('specific'):
                qs = qs.filter(production_time__date=date_info['specific'])
            elif date_info.get('start'):
                qs = qs.filter(production_time__date__gte=date_info['start'])

            qs = qs.order_by('-production_time')[:params.get('limit', 20)]
            
            data = []
            for item in qs:
                data.append({
                    'product_id': item.product_id,
                    'class_name': item.class_name,
                    'quantity': item.quantity,
                    'lat': item.lat,
                    'lng': item.lng,
                    'production_time': item.production_time.strftime('%Y-%m-%d %H:%M'),
                    'expiration_time': item.expiration_time.strftime('%Y-%m-%d %H:%M'),
                    'state': item.state
                })
            message = f"为您找到 {len(data)} 条相关海产品"

        elif table == 'notice':
            # 公告查询逻辑
            result_type = 'notices'
            qs = Notice.objects.all()
            
            if params.get('keywords'):
                qs = qs.filter(Q(title__icontains=params['keywords']) | Q(content__icontains=params['keywords']))
            
            qs = qs.order_by('-start_time')[:5]
            
            data = []
            for item in qs:
                data.append({
                    'title': item.title,
                    'content': item.content,
                    'start_time': item.start_time.strftime('%Y-%m-%d'),
                    'pic_url': item.pic_url
                })
            message = f"为您找到 {len(data)} 条公告通知"

        if not data:
            return JsonResponse({'type': 'chat', 'message': '🤔 抱歉，没有找到符合条件的数据。'})
            
        return JsonResponse({
            'type': 'data',
            'result_type': result_type,
            'message': message,
            'data': data,
            'count': len(data)
        })

    except Exception as e:
        print(f"Chat API Error: {e}")
        return JsonResponse({'type': 'chat', 'message': '😵 系统繁忙，请稍后再试。'})

def helperpage(request):
    if not request.session.get('is_login', None):
        return redirect('/user/login/')
    
    user_name = request.session['user_name']
    user = User.objects.get(user_name=user_name)
    
    return render(request, 'helperpage.html', {
        'identity': user.identity,
        'user_name': user_name
    })

def select_info(request):
    """保留旧接口兼容性，重定向到主页"""
    return redirect('/aihelper/helperpage/')