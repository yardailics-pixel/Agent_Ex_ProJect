"""
添加新模型到数据库
"""
from datetime import datetime
import os
import json
from dotenv import load_dotenv
import pymysql

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
url_part = DATABASE_URL.replace('mysql+pymysql://', '')
user_pass, host_db = url_part.split('@')
user, password = user_pass.split(':')
host_port, db_name = host_db.split('/')
host, port = host_port.split(':')

# 新模型列表
new_models = [
    {
        'name': 'glm-4',
        'display_name': '智谱 GLM-4',
        'provider': 'ZhipuAI',
        'api_endpoint': 'https://open.bigmodel.cn/api/paas/v4',
        'model_type': 'chat',
        'max_tokens': 4096,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '智谱AI提供的国产大模型，支持中文对话',
        'capabilities': ['chat', 'code', 'reasoning'],
        'is_active': True
    },
    {
        'name': 'doubao-pro-32k',
        'display_name': '豆包 Pro 32K',
        'provider': 'ByteDance',
        'api_endpoint': 'https://ark.cn-beijing.volces.com/api/v3',
        'model_type': 'chat',
        'max_tokens': 32768,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '字节跳动豆包大模型，支持超长上下文',
        'capabilities': ['chat', 'code', 'long_context'],
        'is_active': True
    },
    {
        'name': 'qwen-plus',
        'display_name': '通义千问 Plus',
        'provider': 'Alibaba',
        'api_endpoint': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
        'model_type': 'chat',
        'max_tokens': 8192,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '阿里云通义千问大模型，中文理解能力强',
        'capabilities': ['chat', 'code', 'reasoning'],
        'is_active': True
    },
    {
        'name': 'moonshot-v1-8k',
        'display_name': 'Kimi 8K',
        'provider': 'Moonshot',
        'api_endpoint': 'https://api.moonshot.cn/v1',
        'model_type': 'chat',
        'max_tokens': 8192,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '月之暗面Kimi大模型，支持超长上下文',
        'capabilities': ['chat', 'code', 'long_context'],
        'is_active': True
    }
]

try:
    conn = pymysql.connect(
        host=host,
        port=int(port),
        user=user,
        password=password,
        database=db_name
    )

    cursor = conn.cursor()

    for model in new_models:
        # 检查模型是否已存在
        cursor.execute("SELECT id FROM ai_models WHERE model_name = %s", (model['name'],))
        existing = cursor.fetchone()

        if existing:
            print(f"[SKIP] 模型 {model['name']} 已存在，跳过")
        else:
            # 插入新模型
            cursor.execute("""
                INSERT INTO ai_models
                (model_name, display_name, provider, api_endpoint,
                 model_type, max_tokens, temperature, cost_per_1k_tokens,
                 description, capabilities, is_active, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                model['name'],
                model['display_name'],
                model['provider'],
                model['api_endpoint'],
                model['model_type'],
                model['max_tokens'],
                model['temperature'],
                model['cost_per_1k_tokens'],
                model['description'],
                json.dumps(model['capabilities']),
                model['is_active'],
                datetime.now()
            ))
            print(f"[ADD] 模型 {model['name']} 添加成功")

    conn.commit()
    conn.close()

    print("\n[DONE] 所有新模型已添加到数据库")

except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
