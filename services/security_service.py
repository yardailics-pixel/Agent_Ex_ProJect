"""
安全服务模块
负责用户数据的加密存储、导出、删除和清理功能

核心功能：
1. 数据加密和解密（使用Fernet算法）
2. 用户数据导出
3. 用户数据删除
4. 过期数据清理
5. 敏感信息过滤
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
import re
from cryptography.fernet import Fernet
from models import db, User, ConversationMemory, History, Chat
from config import Config

class SecurityManager:
    """
    安全管理器类
    提供数据加密、导出、删除和清理功能
    """
    
    def __init__(self):
        """初始化安全管理器"""
        # 是否启用加密功能
        self.encryption_enabled = Config.ENCRYPTION_ENABLED
    
    def generate_encryption_key(self) -> str:
        """
        生成加密密钥（Fernet算法）
        
        返回:
            str: 加密密钥（base64编码）
        """
        return Fernet.generate_key().decode()
    
    def encrypt_data(self, data: str, encryption_key: bytes) -> str:
        """
        加密数据
        
        参数:
            data: 要加密的数据
            encryption_key: 加密密钥（bytes类型）
        
        返回:
            str: 加密后的数据
        
        异常:
            ValueError: 加密失败
        """
        if not self.encryption_enabled:
            return data
        
        try:
            fernet = Fernet(encryption_key)
            encrypted = fernet.encrypt(data.encode())
            return encrypted.decode()
        except Exception as e:
            raise ValueError(f"加密失败: {str(e)}")
    
    def decrypt_data(self, encrypted_data: str, encryption_key: bytes) -> str:
        """
        解密数据
        
        参数:
            encrypted_data: 加密的数据
            encryption_key: 解密密钥（bytes类型）
        
        返回:
            str: 解密后的数据
        
        异常:
            ValueError: 解密失败
        """
        if not self.encryption_enabled:
            return encrypted_data
        
        try:
            fernet = Fernet(encryption_key)
            decrypted = fernet.decrypt(encrypted_data.encode())
            return decrypted.decode()
        except Exception as e:
            raise ValueError(f"解密失败: {str(e)}")
    
    def export_user_data(self, user_id: int) -> Dict:
        """
        导出用户所有数据
        
        参数:
            user_id: 用户ID
        
        返回:
            Dict: 用户数据（包含聊天、历史记录、记忆、偏好设置）
        
        异常:
            ValueError: 用户不存在
        """
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户 {user_id} 不存在")
        
        # 构建导出数据结构
        export_data = {
            'user_info': {
                'username': user.username,
                'role': user.role,
                'created_at': user.created_at.isoformat() if hasattr(user, 'created_at') else None
            },
            'chats': [],
            'histories': [],
            'memories': [],
            'preferences': None,
            'exported_at': datetime.utcnow().isoformat()
        }
        
        # 导出聊天记录
        chats = Chat.query.filter_by(user_id=user_id).all()
        for chat in chats:
            chat_data = {
                'id': chat.id,
                'model_id': chat.model_id,
                'created_at': chat.created_at.isoformat()
            }
            export_data['chats'].append(chat_data)
        
        # 导出消息历史
        histories = History.query.filter_by(user_id=user_id).all()
        for history in histories:
            history_data = {
                'id': history.id,
                'chat_id': history.chat_id,
                'role': history.role,
                'content': history.content,
                'timestamp': history.timestamp.isoformat()
            }
            export_data['histories'].append(history_data)
        
        # 导出记忆（需要解密）
        if Config.ENCRYPTION_ENABLED:
            encryption_key = user.get_encryption_key()
            memories = ConversationMemory.query.filter_by(user_id=user_id).all()
            for memory in memories:
                memory.decrypt_content(encryption_key)
                memory_data = {
                    'id': memory.id,
                    'chat_id': memory.chat_id,
                    'memory_type': memory.memory_type,
                    'content': memory.content,
                    'metadata': memory.memory_metadata,
                    'importance_score': memory.importance_score,
                    'created_at': memory.created_at.isoformat()
                }
                export_data['memories'].append(memory_data)
        else:
            memories = ConversationMemory.query.filter_by(user_id=user_id).all()
            for memory in memories:
                memory_data = {
                    'id': memory.id,
                    'chat_id': memory.chat_id,
                    'memory_type': memory.memory_type,
                    'content': memory.content,
                    'metadata': memory.memory_metadata,
                    'importance_score': memory.importance_score,
                    'created_at': memory.created_at.isoformat()
                }
                export_data['memories'].append(memory_data)
        
        # 导出用户偏好设置
        from models import UserPreference
        preference = UserPreference.query.filter_by(user_id=user_id).first()
        if preference:
            export_data['preferences'] = {
                'default_model_id': preference.default_model_id,
                'theme': preference.theme,
                'language': preference.language,
                'auto_save_memory': preference.auto_save_memory,
                'memory_retention_days': preference.memory_retention_days,
                'max_memory_items': preference.max_memory_items,
                'enable_cache': preference.enable_cache,
                'cache_ttl': preference.cache_ttl
            }
        
        return export_data
    
    def delete_user_data(self, user_id: int, delete_account: bool = False) -> Dict:
        """
        删除用户数据（可选删除账户）
        
        参数:
            user_id: 用户ID
            delete_account: 是否删除账户（默认只删除数据）
        
        返回:
            Dict: 删除统计（chats, histories, memories, preferences）
        """
        deleted_counts = {
            'chats': 0,
            'histories': 0,
            'memories': 0,
            'preferences': 0
        }
        
        # 删除所有聊天及相关数据
        chats = Chat.query.filter_by(user_id=user_id).all()
        for chat in chats:
            # 删除聊天下的消息历史
            histories = History.query.filter_by(chat_id=chat.id).all()
            for history in histories:
                db.session.delete(history)
                deleted_counts['histories'] += 1
            
            # 删除聊天下的记忆
            memories = ConversationMemory.query.filter_by(chat_id=chat.id).all()
            for memory in memories:
                db.session.delete(memory)
                deleted_counts['memories'] += 1
            
            # 删除聊天本身
            db.session.delete(chat)
            deleted_counts['chats'] += 1
        
        # 删除用户偏好设置
        from models import UserPreference
        preference = UserPreference.query.filter_by(user_id=user_id).first()
        if preference:
            db.session.delete(preference)
            deleted_counts['preferences'] += 1
        
        # 如果要求删除账户，删除用户记录
        if delete_account:
            user = User.query.get(user_id)
            if user:
                db.session.delete(user)
        
        db.session.commit()
        
        return deleted_counts
    
    def cleanup_expired_data(self, user_id: int = None) -> Dict:
        """
        清理过期数据
        
        参数:
            user_id: 用户ID（可选，不传则清理所有用户的过期数据）
        
        返回:
            Dict: 清理统计（expired_memories, old_histories）
        """
        cleanup_counts = {
            'expired_memories': 0,
            'old_histories': 0
        }
        
        # 清理过期的记忆
        query = ConversationMemory.query.filter(
            ConversationMemory.expires_at < datetime.utcnow()
        )
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        expired_memories = query.all()
        for memory in expired_memories:
            db.session.delete(memory)
            cleanup_counts['expired_memories'] += 1
        
        # 清理90天前的历史记录
        cutoff_date = datetime.utcnow() - timedelta(days=90)
        
        history_query = History.query.filter(
            History.timestamp < cutoff_date
        )
        
        if user_id:
            history_query = history_query.filter_by(user_id=user_id)
        
        old_histories = history_query.all()
        for history in old_histories:
            db.session.delete(history)
            cleanup_counts['old_histories'] += 1
        
        db.session.commit()
        
        return cleanup_counts
    
    def sanitize_prompt_content(self, content: str) -> str:
        """
        过滤提示词中的敏感信息
        
        参数:
            content: 提示词内容
        
        返回:
            str: 过滤后的内容（敏感信息被替换为占位符）
        """
        # 敏感信息模式列表
        sensitive_patterns = [
            # 密码
            (r'password\s*[:=]\s*\S+', '[PASSWORD_REMOVED]'),
            # API密钥
            (r'api[_-]?key\s*[:=]\s*\S+', '[API_KEY_REMOVED]'),
            # Token
            (r'token\s*[:=]\s*\S+', '[TOKEN_REMOVED]'),
            # 密钥
            (r'secret\s*[:=]\s*\S+', '[SECRET_REMOVED]'),
            # 邮箱
            (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL_REMOVED]'),
            # 美国电话格式
            (r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', '[PHONE_REMOVED]'),
            # 中国手机号
            (r'\b\d{11}\b', '[PHONE_REMOVED]'),
            # 银行卡号
            (r'\b\d{15,19}\b', '[CARD_REMOVED]')
        ]
        
        # 逐个替换敏感信息
        sanitized = content
        for pattern, replacement in sensitive_patterns:
            sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    def validate_data_export(self, user_id: int) -> bool:
        """
        验证用户是否有权导出数据
        
        参数:
            user_id: 用户ID
        
        返回:
            bool: 是否有权限
        """
        user = User.query.get(user_id)
        if not user:
            return False
        
        # 管理员和普通用户都可以导出自己的数据
        if user.role == 'admin':
            return True
        
        return True
    
    def get_data_retention_info(self, user_id: int) -> Dict:
        """
        获取用户数据保留信息
        
        参数:
            user_id: 用户ID
        
        返回:
            Dict: 数据保留信息
        """
        from models import UserPreference
        
        preference = UserPreference.query.filter_by(user_id=user_id).first()
        
        retention_info = {
            'memory_retention_days': preference.memory_retention_days if preference else 30,
            'max_memory_items': preference.max_memory_items if preference else 100,
            'auto_cleanup': preference.auto_save_memory if preference else True,
            'data_categories': {
                'chats': Chat.query.filter_by(user_id=user_id).count(),
                'histories': History.query.filter_by(user_id=user_id).count(),
                'memories': ConversationMemory.query.filter_by(user_id=user_id).count()
            }
        }
        
        return retention_info

# 创建全局实例
security_manager = SecurityManager()