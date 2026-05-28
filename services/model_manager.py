"""
模型管理服务模块
负责管理多个AI模型的注册、调用、缓存和性能监控

核心功能：
1. 模型注册与初始化
2. 统一的模型调用接口
3. 智能缓存机制
4. 性能统计与监控
"""
import requests
import time
import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from functools import wraps
from models import db, AIModel, ModelCache, ModelPerformance
from config import ModelConfig, Config

class ModelManager:
    """
    模型管理器类
    提供统一的多模型管理和调用接口
    """
    
    def __init__(self):
        """初始化模型管理器"""
        # 模型缓存字典，key为模型名称
        self.models = {}
        # 是否启用缓存
        self.cache_enabled = Config.CACHE_ENABLED
        # 缓存过期时间（秒）
        self.cache_ttl = Config.CACHE_TTL
        # 初始化数据库中的模型配置
        self._initialize_models()
    
    def _initialize_models(self):
        """
        初始化模型配置
        如果数据库中没有模型记录，从配置文件导入默认模型
        """
        from models import AIModel
        
        # 查询所有已存在的模型
        existing_models = AIModel.query.all()
        
        # 如果数据库为空，初始化默认模型配置
        if not existing_models:
            model_configs = ModelConfig.get_all_models()
            for config in model_configs:
                model = AIModel(
                    model_name=config['name'],           # 模型唯一标识名称
                    display_name=config['display_name'], # 显示名称
                    provider=config['provider'],         # 提供商（DeepSeek/OpenAI/Anthropic/Ollama）
                    api_endpoint=config['api_endpoint'], # API端点地址
                    model_type=config['model_type'],     # 模型类型（chat/completion）
                    max_tokens=config['max_tokens'],     # 最大token数
                    temperature=config['temperature'],   # 温度参数
                    cost_per_1k_tokens=config['cost_per_1k_tokens'], # 每千token成本
                    description=config['description'],   # 模型描述
                    capabilities=config['capabilities'], # 能力列表（JSON）
                    is_active=config['is_active']        # 是否激活
                )
                db.session.add(model)
            db.session.commit()
        
        # 将激活的模型加载到内存中
        for model in AIModel.query.filter_by(is_active=True).all():
            self.models[model.model_name] = model
    
    def get_available_models(self) -> List[Dict]:
        """
        获取所有可用模型列表（包含性能统计）
        
        返回:
            List[Dict]: 模型信息列表，包含性能指标
        """
        from models import AIModel
        
        models = AIModel.query.filter_by(is_active=True).all()
        result = []
        
        for model in models:
            # 查询平均响应时间
            avg_response_time = db.session.query(
                db.func.avg(ModelPerformance.response_time)
            ).filter_by(model_id=model.id).scalar() or 0
            
            # 查询平均token使用量
            avg_tokens = db.session.query(
                db.func.avg(ModelPerformance.tokens_used)
            ).filter_by(model_id=model.id).scalar() or 0
            
            # 查询成功调用数和总调用数
            success_count = db.session.query(
                db.func.count(ModelPerformance.id)
            ).filter_by(model_id=model.id, success=True).scalar() or 0
            
            total_calls = db.session.query(
                db.func.count(ModelPerformance.id)
            ).filter_by(model_id=model.id).scalar() or 0
            
            result.append({
                'id': model.id,
                'name': model.model_name,
                'display_name': model.display_name,
                'provider': model.provider,
                'description': model.description,
                'capabilities': model.capabilities,
                'max_tokens': model.max_tokens,
                'temperature': model.temperature,
                'cost_per_1k_tokens': model.cost_per_1k_tokens,
                'avg_response_time': round(avg_response_time, 2),
                'avg_tokens': round(avg_tokens, 2),
                'success_rate': round(success_count / total_calls * 100, 2) if total_calls > 0 else 100,
                'total_calls': total_calls
            })
        return result
    
    def get_model_by_id(self, model_id: int) -> Optional[AIModel]:
        """根据模型ID获取模型对象"""
        return AIModel.query.get(model_id)
    
    def get_model_by_name(self, model_name: str) -> Optional[AIModel]:
        """根据模型名称获取模型对象"""
        return AIModel.query.filter_by(model_name=model_name).first()
    
    def _get_cache_key(self, message: str, model_config: Dict) -> str:
        """
        生成缓存键（基于消息内容和模型配置）
        
        参数:
            message: 用户消息
            model_config: 模型配置（包含temperature和max_tokens）
        
        返回:
            str: SHA256哈希值作为缓存键
        """
        hash_input = f"{message}_{model_config.get('temperature', 0.7)}_{model_config.get('max_tokens', 4096)}"
        return hashlib.sha256(hash_input.encode()).hexdigest()
    
    def _get_cached_response(self, cache_key: str) -> Optional[str]:
        """
        从缓存中获取响应
        
        参数:
            cache_key: 缓存键
        
        返回:
            Optional[str]: 缓存的响应内容，如果未找到返回None
        """
        if not self.cache_enabled:
            return None
        
        # 查询未过期的缓存记录
        cache_entry = ModelCache.query.filter_by(
            cache_key=cache_key
        ).filter(
            ModelCache.expires_at > datetime.utcnow()
        ).first()
        
        if cache_entry:
            # 更新缓存命中次数
            cache_entry.hit_count += 1
            db.session.commit()
            return cache_entry.response_content
        return None
    
    def _cache_response(self, cache_key: str, model_id: int, response: str):
        """
        将响应缓存到数据库
        
        参数:
            cache_key: 缓存键
            model_id: 模型ID
            response: 响应内容
        """
        if not self.cache_enabled:
            return
        
        # 计算过期时间
        expires_at = datetime.utcnow() + timedelta(seconds=self.cache_ttl)
        
        # 更新或创建缓存记录
        existing_cache = ModelCache.query.filter_by(cache_key=cache_key).first()
        if existing_cache:
            existing_cache.response_content = response
            existing_cache.expires_at = expires_at
        else:
            cache_entry = ModelCache(
                cache_key=cache_key,
                model_id=model_id,
                request_hash=cache_key,
                response_content=response,
                expires_at=expires_at
            )
            db.session.add(cache_entry)
        db.session.commit()
    
    def _track_performance(self, model_id: int, user_id: int, response_time: float, 
                          tokens_used: int, success: bool, error_message: str = None):
        """
        记录模型调用性能数据
        
        参数:
            model_id: 模型ID
            user_id: 用户ID
            response_time: 响应时间（秒）
            tokens_used: 使用的token数
            success: 是否成功
            error_message: 错误信息（可选）
        """
        performance = ModelPerformance(
            model_id=model_id,
            user_id=user_id,
            response_time=response_time,
            tokens_used=tokens_used,
            success=success,
            error_message=error_message
        )
        db.session.add(performance)
        db.session.commit()
    
    def call_model(self, model_name: str, messages: List[Dict], user_id: int,
                   temperature: float = None, max_tokens: int = None,
                   use_cache: bool = True) -> Tuple[str, float, int]:
        """
        调用指定的AI模型（统一接口）
        
        参数:
            model_name: 模型名称
            messages: 消息列表，格式: [{'role': 'user', 'content': '...'}]
            user_id: 用户ID
            temperature: 温度参数（可选，默认使用模型配置）
            max_tokens: 最大token数（可选，默认使用模型配置）
            use_cache: 是否使用缓存
        
        返回:
            Tuple[str, float, int]: (响应内容, 响应时间, token使用量)
        
        异常:
            ValueError: 模型不存在或未激活
            Exception: API调用失败
        """
        # 获取模型对象
        model = self.get_model_by_name(model_name)
        if not model:
            raise ValueError(f"模型 {model_name} 不存在或未激活")
        
        # 提取用户最新消息（用于生成缓存键）
        user_message = messages[-1]['content']
        
        # 构建模型配置（优先使用传入参数，否则使用模型默认配置）
        model_config = {
            'temperature': temperature or model.temperature,
            'max_tokens': max_tokens or model.max_tokens
        }
        
        # 生成缓存键
        cache_key = self._get_cache_key(user_message, model_config)
        
        # 尝试从缓存获取响应
        if use_cache:
            cached_response = self._get_cached_response(cache_key)
            if cached_response:
                return cached_response, 0.0, 0
        
        # 记录开始时间
        start_time = time.time()
        
        try:
            # 调用实际的API
            response = self._make_api_call(model, messages, model_config)
            response_time = time.time() - start_time
            
            # 估算token使用量
            tokens_used = self._estimate_tokens(user_message + response)
            
            # 缓存响应
            if use_cache:
                self._cache_response(cache_key, model.id, response)
            
            # 记录性能数据
            self._track_performance(model.id, user_id, response_time, tokens_used, True)
            
            return response, response_time, tokens_used
            
        except Exception as e:
            # 记录失败信息
            response_time = time.time() - start_time
            error_message = str(e)
            self._track_performance(model.id, user_id, response_time, 0, False, error_message)
            raise
    
    def _make_api_call(self, model: AIModel, messages: List[Dict], 
                      config: Dict) -> str:
        """
        根据提供商类型调用对应的API
        
        参数:
            model: 模型对象
            messages: 消息列表
            config: 配置参数
        
        返回:
            str: API响应内容
        """
        if model.provider in ['DeepSeek', 'OpenAI', 'ZhipuAI', 'ByteDance', 'Alibaba', 'Moonshot']:
            return self._call_openai_compatible(model, messages, config)
        elif model.provider == 'Anthropic':
            return self._call_anthropic(model, messages, config)
        elif model.provider == 'Ollama':
            return self._call_ollama(model, messages, config)
        else:
            raise ValueError(f"不支持的提供商: {model.provider}")
    
    def _call_openai_compatible(self, model: AIModel, messages: List[Dict], 
                               config: Dict) -> str:
        """
        调用OpenAI兼容的API（DeepSeek、OpenAI）
        
        参数:
            model: 模型对象
            messages: 消息列表
            config: 配置参数
        
        返回:
            str: API响应内容
        """
        from config import ModelConfig
        
        # 获取模型配置（包含API密钥）
        model_config = ModelConfig.get_model_by_name(model.model_name)
        if not model_config:
            raise ValueError(f"未找到模型配置: {model.model_name}")
        
        api_key = model_config['api_key']
        if not api_key:
            raise ValueError(f"模型 {model.model_name} 的 API Key 未配置")
        
        # 构建请求头
        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
        
        # 构建请求体
        payload = {
            'model': model.model_name,
            'messages': messages,
            'temperature': config['temperature'],
            'max_tokens': config['max_tokens']
        }
        
        # 发送请求
        response = requests.post(
            f"{model.api_endpoint}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        
        # 提取响应内容
        return response.json()['choices'][0]['message']['content']
    
    def _call_anthropic(self, model: AIModel, messages: List[Dict], 
                       config: Dict) -> str:
        """
        调用Anthropic Claude API
        
        参数:
            model: 模型对象
            messages: 消息列表
            config: 配置参数
        
        返回:
            str: API响应内容
        """
        from config import ModelConfig
        
        model_config = ModelConfig.get_model_by_name(model.model_name)
        if not model_config:
            raise ValueError(f"未找到模型配置: {model.model_name}")
        
        api_key = model_config['api_key']
        if not api_key:
            raise ValueError(f"模型 {model.model_name} 的 API Key 未配置")
        
        # Anthropic API特有头
        headers = {
            'x-api-key': api_key,
            'Content-Type': 'application/json',
            'anthropic-version': '2023-06-01'
        }
        
        # 分离系统消息（Anthropic API将system单独处理）
        system_message = None
        filtered_messages = []
        for msg in messages:
            if msg['role'] == 'system':
                system_message = msg['content']
            else:
                filtered_messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
        
        # 构建请求体
        payload = {
            'model': model.model_name,
            'messages': filtered_messages,
            'max_tokens': config['max_tokens'],
            'temperature': config['temperature']
        }
        
        if system_message:
            payload['system'] = system_message
        
        # 发送请求
        response = requests.post(
            f"{model.api_endpoint}/messages",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        
        # 提取响应内容（Anthropic返回格式不同）
        return response.json()['content'][0]['text']
    
    def _call_ollama(self, model: AIModel, messages: List[Dict], 
                    config: Dict) -> str:
        """
        调用Ollama本地模型API
        
        参数:
            model: 模型对象
            messages: 消息列表
            config: 配置参数
        
        返回:
            str: API响应内容
        """
        headers = {'Content-Type': 'application/json'}
        
        # Ollama API使用prompt格式，将消息拼接
        prompt = '\n'.join([
            f"{msg['role']}: {msg['content']}" 
            for msg in messages
        ])
        
        # 构建请求体
        payload = {
            'model': model.model_name,
            'prompt': prompt,
            'stream': False,
            'options': {
                'temperature': config['temperature'],
                'num_predict': config['max_tokens']
            }
        }
        
        # 发送请求（Ollama默认端口11434）
        response = requests.post(
            f"{model.api_endpoint}/api/generate",
            headers=headers,
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        
        # 提取响应内容
        return response.json()['response']
    
    def _estimate_tokens(self, text: str) -> int:
        """
        估算文本的token数量（简化计算）
        
        参数:
            text: 文本内容
        
        返回:
            int: 估算的token数
        """
        return int(len(text.split()) * 1.3)
    
    def clear_cache(self, model_id: Optional[int] = None):
        """
        清除缓存
        
        参数:
            model_id: 模型ID（可选，不传则清除所有缓存）
        """
        query = ModelCache.query
        if model_id:
            query = query.filter_by(model_id=model_id)
        query.delete()
        db.session.commit()
    
    def get_cache_stats(self) -> Dict:
        """
        获取缓存统计信息
        
        返回:
            Dict: 缓存统计（总数、命中次数、命中率）
        """
        total_entries = ModelCache.query.count()
        total_hits = db.session.query(
            db.func.sum(ModelCache.hit_count)
        ).scalar() or 0
        
        return {
            'total_entries': total_entries,
            'total_hits': total_hits,
            'avg_hit_rate': round(total_hits / total_entries * 100, 2) if total_entries > 0 else 0
        }

# 懒加载模式：只在第一次访问时才创建实例
_model_manager_instance = None

def get_model_manager():
    """获取模型管理器单例（懒加载）"""
    global _model_manager_instance
    if _model_manager_instance is None:
        # 确保在应用上下文中创建实例
        from flask import current_app
        if current_app:
            with current_app.app_context():
                _model_manager_instance = ModelManager()
        else:
            _model_manager_instance = ModelManager()
    return _model_manager_instance

# 为了向后兼容，提供 model_manager 作为属性访问
class _ModelManagerProxy:
    """模型管理器代理类，支持懒加载"""
    def __getattr__(self, name):
        return getattr(get_model_manager(), name)

model_manager = _ModelManagerProxy()