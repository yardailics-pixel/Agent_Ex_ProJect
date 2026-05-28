import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')
    
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'mysql+pymysql://root:123456@localhost:3306/agent_db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    SESSION_TIMEOUT = int(os.getenv('SESSION_TIMEOUT', 86400))
    PERMANENT_SESSION_LIFETIME = timedelta(seconds=SESSION_TIMEOUT)
    
    ENCRYPTION_ENABLED = os.getenv('ENCRYPTION_ENABLED', 'true').lower() == 'true'
    
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_ENABLED = os.getenv('CACHE_ENABLED', 'true').lower() == 'true'
    CACHE_TTL = int(os.getenv('CACHE_TTL', 3600))
    
    MEMORY_ENABLED = os.getenv('MEMORY_ENABLED', 'true').lower() == 'true'
    MEMORY_RETENTION_DAYS = int(os.getenv('MEMORY_RETENTION_DAYS', 30))
    MAX_MEMORY_ITEMS = int(os.getenv('MAX_MEMORY_ITEMS', 100))
    MEMORY_AUTO_CLEANUP = os.getenv('MEMORY_AUTO_CLEANUP', 'true').lower() == 'true'
    
    PERFORMANCE_MONITORING = os.getenv('PERFORMANCE_MONITORING', 'true').lower() == 'true'
    SLOW_QUERY_THRESHOLD = float(os.getenv('SLOW_QUERY_THRESHOLD', 5.0))
    
    LANGCHAIN_TRACING_V2 = os.getenv('LANGCHAIN_TRACING_V2', 'false').lower() == 'true'
    LANGCHAIN_API_KEY = os.getenv('LANGCHAIN_API_KEY', '')
    LANGCHAIN_PROJECT = os.getenv('LANGCHAIN_PROJECT', 'multi-model-chat')
    
    LLAMAINDEX_STORAGE_DIR = os.getenv('LLAMAINDEX_STORAGE_DIR', './storage/llamaindex')
    LLAMAINDEX_CHUNK_SIZE = int(os.getenv('LLAMAINDEX_CHUNK_SIZE', 512))
    LLAMAINDEX_CHUNK_OVERLAP = int(os.getenv('LLAMAINDEX_CHUNK_OVERLAP', 50))

class ModelConfig:
    DEEPSEEK = {
        'name': 'deepseek-chat',
        'display_name': 'DeepSeek Chat',
        'provider': 'DeepSeek',
        'api_endpoint': os.getenv('OPENAI_BASE_URL', 'https://api.deepseek.com/v1'),
        'api_key': os.getenv('OPENAI_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 4096,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.001,
        'description': 'DeepSeek 提供的高性能中文对话模型',
        'capabilities': ['chat', 'code', 'reasoning'],
        'is_active': True
    }
    
    OPENAI = {
        'name': 'gpt-4',
        'display_name': 'GPT-4',
        'provider': 'OpenAI',
        'api_endpoint': os.getenv('OPENAI_ORIGINAL_BASE_URL', 'https://api.openai.com/v1'),
        'api_key': os.getenv('OPENAI_ORIGINAL_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 8192,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.03,
        'description': 'OpenAI 最先进的大型语言模型',
        'capabilities': ['chat', 'code', 'reasoning', 'multimodal'],
        'is_active': False
    }
    
    CLAUDE = {
        'name': 'claude-3-opus',
        'display_name': 'Claude 3 Opus',
        'provider': 'Anthropic',
        'api_endpoint': os.getenv('ANTHROPIC_BASE_URL', 'https://api.anthropic.com/v1'),
        'api_key': os.getenv('ANTHROPIC_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 4096,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.015,
        'description': 'Anthropic 提供的安全、有用的 AI 助手',
        'capabilities': ['chat', 'code', 'reasoning', 'analysis'],
        'is_active': False
    }
    
    OLLAMA = {
        'name': 'llama2',
        'display_name': 'Llama 2 (Local)',
        'provider': 'Ollama',
        'api_endpoint': os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434'),
        'api_key': '',
        'model_type': 'chat',
        'max_tokens': 2048,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '本地运行的开源大语言模型',
        'capabilities': ['chat', 'code'],
        'is_active': False
    }

    # 智谱 AI (GLM-4) - 国内免费模型
    ZHIPU = {
        'name': 'glm-4',
        'display_name': '智谱 GLM-4',
        'provider': 'ZhipuAI',
        'api_endpoint': 'https://open.bigmodel.cn/api/paas/v4',
        'api_key': os.getenv('ZHIPU_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 4096,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '智谱AI提供的国产大模型，支持中文对话',
        'capabilities': ['chat', 'code', 'reasoning'],
        'is_active': True
    }

    # 豆包 (Doubao) - 国内免费模型
    DOUBAO = {
        'name': 'doubao-pro-32k',
        'display_name': '豆包 Pro 32K',
        'provider': 'ByteDance',
        'api_endpoint': 'https://ark.cn-beijing.volces.com/api/v3',
        'api_key': os.getenv('DOUBAO_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 32768,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '字节跳动豆包大模型，支持超长上下文',
        'capabilities': ['chat', 'code', 'long_context'],
        'is_active': True
    }

    # 通义千问 (Qwen) - 国内免费模型
    QWEN = {
        'name': 'qwen-plus',
        'display_name': '通义千问 Plus',
        'provider': 'Alibaba',
        'api_endpoint': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
        'api_key': os.getenv('QWEN_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 8192,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '阿里云通义千问大模型，中文理解能力强',
        'capabilities': ['chat', 'code', 'reasoning'],
        'is_active': True
    }

    # Kimi (Moonshot) - 国内免费模型
    KIMI = {
        'name': 'moonshot-v1-8k',
        'display_name': 'Kimi 8K',
        'provider': 'Moonshot',
        'api_endpoint': 'https://api.moonshot.cn/v1',
        'api_key': os.getenv('KIMI_API_KEY', ''),
        'model_type': 'chat',
        'max_tokens': 8192,
        'temperature': 0.7,
        'cost_per_1k_tokens': 0.0,
        'description': '月之暗面Kimi大模型，支持超长上下文',
        'capabilities': ['chat', 'code', 'long_context'],
        'is_active': True
    }

    @classmethod
    def get_all_models(cls):
        return [cls.DEEPSEEK, cls.OPENAI, cls.CLAUDE, cls.OLLAMA, cls.ZHIPU, cls.DOUBAO, cls.QWEN, cls.KIMI]
    
    @classmethod
    def get_active_models(cls):
        return [model for model in cls.get_all_models() if model['is_active']]
    
    @classmethod
    def get_model_by_name(cls, name):
        for model in cls.get_all_models():
            if model['name'] == name:
                return model
        return None