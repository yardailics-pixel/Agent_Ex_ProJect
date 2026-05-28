"""
记忆管理服务模块
负责管理用户对话记忆的存储、检索、更新和清理

核心功能：
1. 记忆的增删改查
2. 记忆加密存储
3. 智能检索（基于关键词匹配）
4. 自动清理过期记忆
5. 上下文构建（用于增强AI对话）
"""
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict
import json
import re
from models import db, ConversationMemory, User, Chat, History
from config import Config

class MemoryManager:
    """
    记忆管理器类
    提供记忆的存储、检索、更新和清理功能
    """
    
    def __init__(self):
        """初始化记忆管理器"""
        # 是否启用记忆功能
        self.enabled = Config.MEMORY_ENABLED
        # 记忆保留天数
        self.retention_days = Config.MEMORY_RETENTION_DAYS
        # 最大记忆条目数
        self.max_items = Config.MAX_MEMORY_ITEMS
        # 是否自动清理
        self.auto_cleanup = Config.MEMORY_AUTO_CLEANUP
    
    def save_memory(self, user_id: int, chat_id: int, memory_type: str,
                    content: str, metadata: Dict = None, 
                    importance_score: float = 0.5) -> ConversationMemory:
        """
        保存记忆
        
        参数:
            user_id: 用户ID
            chat_id: 对话ID
            memory_type: 记忆类型（personal_info/preference/task/context）
            content: 记忆内容
            metadata: 元数据（可选）
            importance_score: 重要性评分（0-1）
        
        返回:
            ConversationMemory: 保存的记忆对象
        
        异常:
            ValueError: 用户不存在
        """
        if not self.enabled:
            return None
        
        # 验证用户存在
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户 {user_id} 不存在")
        
        # 创建记忆对象
        memory = ConversationMemory(
            user_id=user_id,
            chat_id=chat_id,
            memory_type=memory_type,
            content=content,
            metadata=metadata or {},
            importance_score=importance_score,
            expires_at=datetime.utcnow() + timedelta(days=self.retention_days)
        )
        
        # 如果启用加密，加密记忆内容
        if Config.ENCRYPTION_ENABLED:
            memory.encrypt_content(user.get_encryption_key())
        
        # 保存到数据库
        db.session.add(memory)
        db.session.commit()
        
        # 自动清理过期记忆
        if self.auto_cleanup:
            self._cleanup_old_memories(user_id)
        
        return memory
    
    def get_memory(self, memory_id: int, user_id: int) -> Optional[ConversationMemory]:
        """
        根据ID获取单个记忆
        
        参数:
            memory_id: 记忆ID
            user_id: 用户ID（用于权限验证）
        
        返回:
            Optional[ConversationMemory]: 记忆对象，如果不存在返回None
        
        异常:
            PermissionError: 无权限访问此记忆
        """
        memory = ConversationMemory.query.get(memory_id)
        if not memory:
            return None
        
        # 验证权限
        if memory.user_id != user_id:
            raise PermissionError("无权限访问此记忆")
        
        # 解密内容（如果加密）
        if Config.ENCRYPTION_ENABLED:
            user = User.query.get(user_id)
            memory.decrypt_content(user.get_encryption_key())
        
        # 更新访问时间和访问次数
        memory.last_accessed_at = datetime.utcnow()
        memory.access_count += 1
        db.session.commit()
        
        return memory
    
    def get_chat_memories(self, chat_id: int, user_id: int, 
                         memory_type: str = None) -> List[ConversationMemory]:
        """
        获取指定对话的记忆列表
        
        参数:
            chat_id: 对话ID
            user_id: 用户ID
            memory_type: 记忆类型筛选（可选）
        
        返回:
            List[ConversationMemory]: 记忆列表（按重要性和访问时间排序）
        """
        query = ConversationMemory.query.filter_by(
            chat_id=chat_id,
            user_id=user_id
        ).filter(
            ConversationMemory.expires_at > datetime.utcnow()  # 只返回未过期的
        )
        
        # 按类型筛选
        if memory_type:
            query = query.filter_by(memory_type=memory_type)
        
        # 按重要性和访问时间排序
        memories = query.order_by(
            ConversationMemory.importance_score.desc(),
            ConversationMemory.last_accessed_at.desc()
        ).all()
        
        # 解密内容
        if Config.ENCRYPTION_ENABLED:
            user = User.query.get(user_id)
            for memory in memories:
                memory.decrypt_content(user.get_encryption_key())
        
        return memories
    
    def get_user_memories(self, user_id: int, memory_type: str = None,
                         limit: int = None) -> List[ConversationMemory]:
        """
        获取用户的所有记忆
        
        参数:
            user_id: 用户ID
            memory_type: 记忆类型筛选（可选）
            limit: 返回数量限制（可选）
        
        返回:
            List[ConversationMemory]: 记忆列表
        """
        query = ConversationMemory.query.filter_by(
            user_id=user_id
        ).filter(
            ConversationMemory.expires_at > datetime.utcnow()
        )
        
        if memory_type:
            query = query.filter_by(memory_type=memory_type)
        
        query = query.order_by(
            ConversationMemory.importance_score.desc(),
            ConversationMemory.last_accessed_at.desc()
        )
        
        if limit:
            query = query.limit(limit)
        
        memories = query.all()
        
        if Config.ENCRYPTION_ENABLED:
            user = User.query.get(user_id)
            for memory in memories:
                memory.decrypt_content(user.get_encryption_key())
        
        return memories
    
    def search_memories(self, user_id: int, query: str, 
                       memory_type: str = None, limit: int = 10) -> List[ConversationMemory]:
        """
        搜索记忆（基于关键词匹配）
        
        参数:
            user_id: 用户ID
            query: 搜索关键词
            memory_type: 记忆类型筛选（可选）
            limit: 返回数量限制
        
        返回:
            List[ConversationMemory]: 匹配的记忆列表（按相关性排序）
        """
        query_lower = query.lower()
        
        memories_query = ConversationMemory.query.filter_by(user_id=user_id).filter(
            ConversationMemory.expires_at > datetime.utcnow()
        )
        
        if memory_type:
            memories_query = memories_query.filter_by(memory_type=memory_type)
        
        all_memories = memories_query.all()
        
        # 计算每个记忆的相关性得分
        scored_memories = []
        for memory in all_memories:
            if Config.ENCRYPTION_ENABLED:
                user = User.query.get(user_id)
                memory.decrypt_content(user.get_encryption_key())
            
            score = self._calculate_relevance_score(memory.content, query_lower)
            if score > 0:
                scored_memories.append((memory, score))
        
        # 按得分排序
        scored_memories.sort(key=lambda x: x[1], reverse=True)
        
        return [memory for memory, score in scored_memories[:limit]]
    
    def _calculate_relevance_score(self, content: str, query: str) -> float:
        """
        计算记忆与查询的相关性得分
        
        参数:
            content: 记忆内容
            query: 查询关键词
        
        返回:
            float: 相关性得分
        """
        content_lower = content.lower()
        
        # 精确匹配得分（每个匹配加2分）
        exact_match_score = content_lower.count(query) * 2.0
        
        # 分词匹配得分（每个词匹配加1分）
        words = query.split()
        word_match_score = sum(content_lower.count(word) for word in words) * 1.0
        
        # 语义匹配得分（只要有一个词匹配就加0.5分）
        semantic_score = 0.0
        if any(word in content_lower for word in words):
            semantic_score = 0.5
        
        return exact_match_score + word_match_score + semantic_score
    
    def update_memory(self, memory_id: int, user_id: int,
                     content: str = None, metadata: Dict = None,
                     importance_score: float = None) -> ConversationMemory:
        """
        更新记忆
        
        参数:
            memory_id: 记忆ID
            user_id: 用户ID
            content: 新内容（可选）
            metadata: 新元数据（可选）
            importance_score: 新重要性评分（可选）
        
        返回:
            ConversationMemory: 更新后的记忆对象
        
        异常:
            ValueError: 记忆不存在
        """
        memory = self.get_memory(memory_id, user_id)
        if not memory:
            raise ValueError(f"记忆 {memory_id} 不存在")
        
        # 更新内容
        if content:
            memory.content = content
            if Config.ENCRYPTION_ENABLED:
                user = User.query.get(user_id)
                memory.encrypt_content(user.get_encryption_key())
        
        # 更新元数据
        if metadata:
            memory.memory_metadata = metadata
        
        # 更新重要性评分
        if importance_score is not None:
            memory.importance_score = importance_score
        
        memory.last_accessed_at = datetime.utcnow()
        db.session.commit()
        
        return memory
    
    def delete_memory(self, memory_id: int, user_id: int) -> bool:
        """
        删除记忆
        
        参数:
            memory_id: 记忆ID
            user_id: 用户ID
        
        返回:
            bool: 是否删除成功
        
        异常:
            PermissionError: 无权限删除
        """
        memory = ConversationMemory.query.get(memory_id)
        if not memory:
            return False
        
        # 验证权限
        if memory.user_id != user_id:
            raise PermissionError("无权限删除此记忆")
        
        db.session.delete(memory)
        db.session.commit()
        
        return True
    
    def _cleanup_old_memories(self, user_id: int):
        """
        清理过期和多余的记忆
        
        参数:
            user_id: 用户ID
        """
        # 删除过期的记忆
        expired_memories = ConversationMemory.query.filter_by(user_id=user_id).filter(
            ConversationMemory.expires_at < datetime.utcnow()
        ).all()
        
        for memory in expired_memories:
            db.session.delete(memory)
        
        # 如果超过最大条目数，删除最不重要且最久未访问的记忆
        total_memories = ConversationMemory.query.filter_by(user_id=user_id).count()
        if total_memories > self.max_items:
            excess_memories = ConversationMemory.query.filter_by(user_id=user_id).order_by(
                ConversationMemory.importance_score.asc(),
                ConversationMemory.last_accessed_at.asc()
            ).limit(total_memories - self.max_items).all()
            
            for memory in excess_memories:
                db.session.delete(memory)
        
        db.session.commit()
    
    def export_memories(self, user_id: int, chat_id: int = None) -> Dict[str, Any]:
        """
        导出用户记忆
        
        参数:
            user_id: 用户ID
            chat_id: 对话ID（可选，不传则导出所有）
        
        返回:
            Dict: 导出的记忆数据
        """
        query = ConversationMemory.query.filter_by(user_id=user_id)
        
        if chat_id:
            query = query.filter_by(chat_id=chat_id)
        
        memories = query.all()
        
        if Config.ENCRYPTION_ENABLED:
            user = User.query.get(user_id)
            for memory in memories:
                memory.decrypt_content(user.get_encryption_key())
        
        return {
            'user_id': user_id,
            'chat_id': chat_id,
            'exported_at': datetime.utcnow().isoformat(),
            'total_memories': len(memories),
            'memories': [
                {
                    'id': memory.id,
                    'chat_id': memory.chat_id,
                    'memory_type': memory.memory_type,
                    'content': memory.content,
                    'metadata': memory.memory_metadata,
                    'importance_score': memory.importance_score,
                    'created_at': memory.created_at.isoformat()
                }
                for memory in memories
            ]
        }
    
    def import_memories(self, user_id: int, chat_id: int, 
                       memories_data: List[Dict]) -> int:
        """
        导入记忆
        
        参数:
            user_id: 用户ID
            chat_id: 目标对话ID
            memories_data: 记忆数据列表
        
        返回:
            int: 成功导入的数量
        """
        imported_count = 0
        
        for memory_data in memories_data:
            try:
                memory = ConversationMemory(
                    user_id=user_id,
                    chat_id=chat_id,
                    memory_type=memory_data['memory_type'],
                    content=memory_data['content'],
                    metadata=memory_data.get('metadata', {}),
                    importance_score=memory_data.get('importance_score', 0.5),
                    expires_at=datetime.utcnow() + timedelta(days=self.retention_days)
                )
                
                if Config.ENCRYPTION_ENABLED:
                    user = User.query.get(user_id)
                    memory.encrypt_content(user.get_encryption_key())
                
                db.session.add(memory)
                imported_count += 1
            except Exception as e:
                print(f"导入记忆失败: {str(e)}")
                continue
        
        db.session.commit()
        return imported_count
    
    def get_memory_stats(self, user_id: int) -> Dict[str, Any]:
        """
        获取用户记忆统计信息
        
        参数:
            user_id: 用户ID
        
        返回:
            Dict: 统计信息
        """
        total_memories = ConversationMemory.query.filter_by(user_id=user_id).count()
        
        # 按类型统计
        memories_by_type = db.session.query(
            ConversationMemory.memory_type,
            db.func.count(ConversationMemory.id)
        ).filter_by(user_id=user_id).group_by(
            ConversationMemory.memory_type
        ).all()
        
        # 平均重要性评分
        avg_importance = db.session.query(
            db.func.avg(ConversationMemory.importance_score)
        ).filter_by(user_id=user_id).scalar() or 0
        
        # 总访问次数
        total_accesses = db.session.query(
            db.func.sum(ConversationMemory.access_count)
        ).filter_by(user_id=user_id).scalar() or 0
        
        return {
            'total_memories': total_memories,
            'memories_by_type': {mem_type: count for mem_type, count in memories_by_type},
            'avg_importance_score': round(avg_importance, 2),
            'total_accesses': total_accesses,
            'retention_days': self.retention_days,
            'max_items': self.max_items
        }

class ContextBuilder:
    """
    上下文构建器类
    根据当前对话和记忆智能构建上下文，增强AI理解能力
    """
    
    def __init__(self, memory_manager: MemoryManager):
        """
        初始化上下文构建器
        
        参数:
            memory_manager: 记忆管理器实例
        """
        self.memory_manager = memory_manager
    
    def build_context(self, user_id: int, chat_id: int,
                     current_message: str, max_context_length: int = 2000) -> str:
        """
        构建对话上下文（通用版本 - 智能检索用户添加的记忆）

        核心逻辑：
        1. 获取用户添加的所有记忆
        2. 根据当前对话内容，智能判断哪些记忆与当前对话相关
        3. 将相关记忆作为上下文传递给模型

        参数:
            user_id: 用户ID
            chat_id: 对话ID
            current_message: 当前消息
            max_context_length: 最大上下文长度

        返回:
            str: 构建好的上下文文本
        """
        # 获取最近对话历史（取最近10条）
        recent_history = History.query.filter_by(
            chat_id=chat_id,
            user_id=user_id
        ).order_by(
            History.timestamp.desc()
        ).limit(10).all()

        recent_history.reverse()

        relevant_memories = []

        # 策略：获取用户添加的所有记忆，不再局限于特定问题类型
        # 1. 获取用户所有类型的记忆
        all_memories = self.memory_manager.get_user_memories(
            user_id=user_id,
            limit=20  # 获取最多20条记忆
        )

        # 2. 如果当前消息与某条记忆相关，则保留
        current_lower = current_message.lower()

        for memory in all_memories:
            content_lower = memory.content.lower()

            # 检查当前消息是否与记忆内容相关
            # 策略：记忆内容中的关键词出现在当前消息中
            is_relevant = False

            # 提取记忆中的关键词（2个字以上的词，排除常见虚词）
            memory_words = [w for w in content_lower if len(w) >= 2]
            stop_words = ['的', '是', '在', '了', '和', '与', '或', '但', '如果', '这个', '那个', '什么', '怎么', '如何', '为什么']

            for word in memory_words:
                if word in current_lower and word not in stop_words:
                    is_relevant = True
                    break

            # 也检查当前消息中的关键词是否出现在记忆中
            if not is_relevant:
                current_words = [w for w in current_lower if len(w) >= 2]
                for word in current_words:
                    if word in content_lower and word not in stop_words:
                        is_relevant = True
                        break

            if is_relevant:
                relevant_memories.append(memory)

        # 如果没有找到任何相关记忆（当前对话与记忆没有关键词重叠）
        # 获取最近添加的记忆（按时间排序）作为上下文
        if not relevant_memories and all_memories:
            # 按创建时间排序，获取最新的5条
            sorted_memories = sorted(all_memories, key=lambda m: m.created_at, reverse=True)
            relevant_memories = sorted_memories[:5]

        context_parts = []

        # 添加相关记忆（过滤掉问题式的内容）
        if relevant_memories:
            # 过滤掉问题式的记忆
            filtered_memories = []
            for memory in relevant_memories:
                content = memory.content.strip()
                # 过滤条件：不以疑问词结尾
                if not any(content.endswith(q) for q in ['什么', '谁', '吗', '呢', '哪', '为什么', '如何', '怎么样']):
                    filtered_memories.append(memory)
                elif len(filtered_memories) < 3:
                    # 如果过滤后太少，也保留一些
                    filtered_memories.append(memory)

            if filtered_memories:
                context_parts.append("用户记忆:")
                for memory in filtered_memories[:5]:  # 最多5条
                    context_parts.append(f"- {memory.content}")
                context_parts.append("")

        # 添加最近对话
        if recent_history:
            context_parts.append("最近对话:")
            for history in recent_history[-5:]:  # 只取最近5条
                role = "用户" if history.role == 'user' else "助手"
                context_parts.append(f"{role}: {history.content}")
            context_parts.append("")

        # 拼接上下文
        full_context = "\n".join(context_parts)

        # 限制长度
        if len(full_context) > max_context_length:
            full_context = full_context[:max_context_length] + "..."

        return full_context
    
    def extract_key_information(self, user_id: int, chat_id: int,
                               messages: List[Dict]) -> List[Dict]:
        """
        从消息中提取关键信息（用于自动保存记忆）
        
        参数:
            user_id: 用户ID
            chat_id: 对话ID
            messages: 消息列表
        
        返回:
            List[Dict]: 提取的关键信息列表
        """
        key_info = []
        
        for message in messages:
            if message['role'] == 'user':
                content = message['content']
                
                # 检测个人信息
                if self._contains_personal_info(content):
                    key_info.append({
                        'type': 'personal_info',
                        'content': content,
                        'importance': 0.9
                    })
                # 检测偏好设置
                elif self._contains_preference(content):
                    key_info.append({
                        'type': 'preference',
                        'content': content,
                        'importance': 0.7
                    })
                # 检测任务信息
                elif self._contains_task(content):
                    key_info.append({
                        'type': 'task',
                        'content': content,
                        'importance': 0.6
                    })
        
        return key_info
    
    def _contains_personal_info(self, text: str) -> bool:
        """检测文本是否包含个人信息"""
        patterns = [
            r'我叫|我的名字是',
            r'我的邮箱|我的电话',
            r'我住在|我的地址',
            r'我的年龄|我的生日'
        ]
        return any(re.search(pattern, text) for pattern in patterns)
    
    def _contains_preference(self, text: str) -> bool:
        """检测文本是否包含偏好设置"""
        patterns = [
            r'我喜欢|我偏好|我倾向于',
            r'我希望|我想要',
            r'我习惯|我通常'
        ]
        return any(re.search(pattern, text) for pattern in patterns)
    
    def _contains_task(self, text: str) -> bool:
        """检测文本是否包含任务信息"""
        patterns = [
            r'帮我|请帮我|能否帮我',
            r'我需要|我想要',
            r'任务|目标|计划'
        ]
        return any(re.search(pattern, text) for pattern in patterns)

# 创建全局实例
memory_manager = MemoryManager()
context_builder = ContextBuilder(memory_manager)