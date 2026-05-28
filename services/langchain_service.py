"""
提示词模板管理服务模块
负责管理提示词模板的创建、编辑、版本控制和复用

核心功能：
1. 提示词模板的增删改查
2. 模板版本控制（历史版本回溯和对比）
3. 模板验证和变量提取
4. Langchain Chain功能集成（顺序链、条件链）
5. 模板导入导出
"""
from typing import Dict, List, Optional, Any
from datetime import datetime
import re
import json
from models import db, PromptTemplate, PromptVersion, User

class PromptTemplateManager:
    """
    提示词模板管理器类
    提供模板的创建、编辑、版本控制和验证功能
    """
    def __init__(self):
        """初始化模板管理器"""
        # 内存中的模板缓存（可选）
        self.templates = {}
    
    def create_template(self, user_id: int, name: str, description: str,
                       category: str, template_content: str, 
                       variables: List[str], is_public: bool = False) -> PromptTemplate:
        """
        创建新的提示词模板
        
        参数:
            user_id: 用户ID
            name: 模板名称
            description: 模板描述
            category: 分类（如：general, coding, writing等）
            template_content: 模板内容（支持变量占位符 {变量名}）
            variables: 变量列表
            is_public: 是否公开（默认私有）
        
        返回:
            PromptTemplate: 创建的模板对象
        """
        # 创建模板对象
        template = PromptTemplate(
            user_id=user_id,
            name=name,
            description=description,
            category=category,
            template_content=template_content,
            variables=variables,
            is_public=is_public
        )
        db.session.add(template)
        db.session.commit()
        
        # 创建初始版本记录
        self._create_version(template.id, template_content, variables, 
                           "初始版本", user_id)
        
        return template
    
    def _create_version(self, template_id: int, template_content: str,
                       variables: List[str], change_log: str, user_id: int) -> PromptVersion:
        """
        创建模板版本记录（内部方法）
        
        参数:
            template_id: 模板ID
            template_content: 模板内容
            variables: 变量列表
            change_log: 变更日志
            user_id: 创建者ID
        
        返回:
            PromptVersion: 版本对象
        """
        # 获取最新版本号
        latest_version = db.session.query(
            db.func.max(PromptVersion.version_number)
        ).filter_by(template_id=template_id).scalar() or 0
        
        # 创建新版本
        version = PromptVersion(
            template_id=template_id,
            version_number=latest_version + 1,
            template_content=template_content,
            variables=variables,
            change_log=change_log,
            created_by=user_id
        )
        db.session.add(version)
        db.session.commit()
        
        return version
    
    def update_template(self, template_id: int, user_id: int,
                       name: str = None, description: str = None,
                       category: str = None, template_content: str = None,
                       variables: List[str] = None, change_log: str = "更新模板") -> PromptTemplate:
        """
        更新模板
        
        参数:
            template_id: 模板ID
            user_id: 用户ID（用于权限验证）
            name: 新名称（可选）
            description: 新描述（可选）
            category: 新分类（可选）
            template_content: 新内容（可选）
            variables: 新变量列表（可选）
            change_log: 变更日志
        
        返回:
            PromptTemplate: 更新后的模板对象
        
        异常:
            ValueError: 模板不存在
            PermissionError: 无权限修改
        """
        template = PromptTemplate.query.get(template_id)
        if not template:
            raise ValueError(f"模板 {template_id} 不存在")
        
        # 权限验证
        if template.user_id != user_id:
            raise PermissionError("无权限修改此模板")
        
        # 保存旧内容用于版本比较
        old_content = template.template_content
        old_variables = template.variables
        
        # 更新字段（只更新传入的参数）
        if name:
            template.name = name
        if description:
            template.description = description
        if category:
            template.category = category
        if template_content:
            template.template_content = template_content
        if variables:
            template.variables = variables
        
        template.updated_at = datetime.utcnow()
        db.session.commit()
        
        # 如果内容或变量发生变化，创建新版本记录
        if template_content or variables:
            self._create_version(
                template_id,
                template_content or old_content,
                variables or old_variables,
                change_log,
                user_id
            )
        
        return template
    
    def get_template(self, template_id: int, user_id: int) -> Optional[PromptTemplate]:
        """
        获取单个模板
        
        参数:
            template_id: 模板ID
            user_id: 用户ID（用于权限验证）
        
        返回:
            Optional[PromptTemplate]: 模板对象，如果不存在返回None
        
        异常:
            PermissionError: 无权限访问
        """
        template = PromptTemplate.query.get(template_id)
        if not template:
            return None
        
        # 权限验证：只能访问自己的模板或公开模板
        if template.user_id != user_id and not template.is_public:
            raise PermissionError("无权限访问此模板")
        
        return template
    
    def get_user_templates(self, user_id: int, category: str = None) -> List[PromptTemplate]:
        """
        获取用户的模板列表（包括自己的和公开的）
        
        参数:
            user_id: 用户ID
            category: 分类筛选（可选）
        
        返回:
            List[PromptTemplate]: 模板列表（按更新时间排序）
        """
        query = PromptTemplate.query.filter(
            (PromptTemplate.user_id == user_id) | (PromptTemplate.is_public == True)
        )
        
        if category:
            query = query.filter_by(category=category)
        
        return query.order_by(PromptTemplate.updated_at.desc()).all()
    
    def get_template_versions(self, template_id: int, user_id: int) -> List[PromptVersion]:
        """
        获取模板的所有版本历史
        
        参数:
            template_id: 模板ID
            user_id: 用户ID
        
        返回:
            List[PromptVersion]: 版本列表
        """
        template = self.get_template(template_id, user_id)
        if not template:
            return []
        
        return template.versions
    
    def get_template_version(self, version_id: int, user_id: int) -> Optional[PromptVersion]:
        """
        获取指定版本
        
        参数:
            version_id: 版本ID
            user_id: 用户ID
        
        返回:
            Optional[PromptVersion]: 版本对象
        
        异常:
            PermissionError: 无权限访问
        """
        version = PromptVersion.query.get(version_id)
        if not version:
            return None
        
        # 权限验证
        template = PromptTemplate.query.get(version.template_id)
        if template.user_id != user_id and not template.is_public:
            raise PermissionError("无权限访问此版本")
        
        return version
    
    def restore_version(self, template_id: int, version_number: int, 
                       user_id: int, change_log: str = "恢复历史版本") -> PromptTemplate:
        """
        恢复到指定历史版本
        
        参数:
            template_id: 模板ID
            version_number: 版本号
            user_id: 用户ID
            change_log: 变更日志
        
        返回:
            PromptTemplate: 更新后的模板对象
        
        异常:
            ValueError: 模板或版本不存在
        """
        template = self.get_template(template_id, user_id)
        if not template:
            raise ValueError(f"模板 {template_id} 不存在")
        
        # 获取指定版本
        version = PromptVersion.query.filter_by(
            template_id=template_id,
            version_number=version_number
        ).first()
        
        if not version:
            raise ValueError(f"版本 {version_number} 不存在")
        
        # 恢复模板内容
        template.template_content = version.template_content
        template.variables = version.variables
        template.updated_at = datetime.utcnow()
        db.session.commit()
        
        # 创建新的版本记录（恢复操作也记录为新版本）
        self._create_version(
            template_id,
            version.template_content,
            version.variables,
            change_log,
            user_id
        )
        
        return template
    
    def delete_template(self, template_id: int, user_id: int) -> bool:
        """
        删除模板（包括所有版本）
        
        参数:
            template_id: 模板ID
            user_id: 用户ID
        
        返回:
            bool: 是否删除成功
        
        异常:
            PermissionError: 无权限删除
        """
        template = PromptTemplate.query.get(template_id)
        if not template:
            return False
        
        # 权限验证
        if template.user_id != user_id:
            raise PermissionError("无权限删除此模板")
        
        # 删除所有版本记录
        PromptVersion.query.filter_by(template_id=template_id).delete()
        # 删除模板
        db.session.delete(template)
        db.session.commit()
        
        return True
    
    def format_template(self, template_content: str, variables: Dict[str, Any]) -> str:
        """
        格式化模板（替换变量占位符）
        
        参数:
            template_content: 模板内容
            variables: 变量字典
        
        返回:
            str: 格式化后的内容
        
        异常:
            ValueError: 格式化失败
        """
        try:
            formatted = template_content
            for key, value in variables.items():
                placeholder = f"{{{key}}}"
                formatted = formatted.replace(placeholder, str(value))
            return formatted
        except Exception as e:
            raise ValueError(f"模板格式化失败: {str(e)}")
    
    def extract_variables(self, template_content: str) -> List[str]:
        """
        从模板内容中提取变量列表
        
        参数:
            template_content: 模板内容
        
        返回:
            List[str]: 变量列表（去重）
        """
        # 匹配 {变量名} 格式的占位符
        pattern = r'\{([^{}]+)\}'
        matches = re.findall(pattern, template_content)
        return list(set(matches))
    
    def validate_template(self, template_content: str) -> Dict[str, Any]:
        """
        验证模板内容的有效性
        
        参数:
            template_content: 模板内容
        
        返回:
            Dict: 验证结果，包含valid, variables, errors, warnings
        """
        # 提取变量
        variables = self.extract_variables(template_content)
        
        errors = []
        warnings = []
        
        # 检查内容是否为空
        if not template_content.strip():
            errors.append("模板内容不能为空")
        
        # 检查变量数量（超过10个给出警告）
        if len(variables) > 10:
            warnings.append(f"变量数量较多 ({len(variables)}个)，建议简化模板")
        
        # 检查括号是否匹配
        unclosed_braces = template_content.count('{') - template_content.count('}')
        if unclosed_braces != 0:
            errors.append(f"括号不匹配，缺少 {abs(unclosed_braces)} 个闭合括号")
        
        return {
            'valid': len(errors) == 0,
            'variables': variables,
            'errors': errors,
            'warnings': warnings
        }
    
    def get_categories(self, user_id: int) -> List[str]:
        """
        获取用户可用的模板分类列表
        
        参数:
            user_id: 用户ID
        
        返回:
            List[str]: 分类列表
        """
        categories = db.session.query(
            PromptTemplate.category
        ).filter(
            (PromptTemplate.user_id == user_id) | (PromptTemplate.is_public == True)
        ).distinct().all()
        
        return [cat[0] for cat in categories if cat[0]]

    def get_default_template(self, user_id: int) -> Optional[PromptTemplate]:
        """
        获取用户的默认提示词模板

        参数:
            user_id: 用户ID

        返回:
            PromptTemplate: 默认模板，如果没有则返回None
        """
        # 查找用户创建的默认模板
        template = PromptTemplate.query.filter_by(
            user_id=user_id,
            is_public=False
        ).order_by(
            PromptTemplate.updated_at.desc()
        ).first()

        # 如果没有用户模板，查找系统默认模板
        if not template:
            template = PromptTemplate.query.filter_by(
                user_id=None,
                is_public=True
            ).first()

        return template

class LangChainIntegration:
    """
    Langchain集成类
    提供Chain功能（顺序链、条件链）和模板导入导出
    """
    
    def __init__(self):
        """初始化Langchain集成"""
        self.template_manager = PromptTemplateManager()
    
    def create_prompt_chain(self, template_id: int, user_id: int,
                           variables: Dict[str, Any]) -> str:
        """
        创建单模板提示词链
        
        参数:
            template_id: 模板ID
            user_id: 用户ID
            variables: 变量字典
        
        返回:
            str: 格式化后的提示词
        
        异常:
            ValueError: 模板不存在
        """
        template = self.template_manager.get_template(template_id, user_id)
        if not template:
            raise ValueError(f"模板 {template_id} 不存在")
        
        return self.template_manager.format_template(
            template.template_content,
            variables
        )
    
    def create_sequential_chain(self, template_ids: List[int], user_id: int,
                               variables: Dict[str, Any]) -> List[str]:
        """
        创建顺序链（依次执行多个模板，前一个的输出作为后一个的输入）
        
        参数:
            template_ids: 模板ID列表（按顺序执行）
            user_id: 用户ID
            variables: 初始变量字典
        
        返回:
            List[str]: 每个模板的输出结果列表
        """
        results = []
        current_variables = variables.copy()
        
        for template_id in template_ids:
            # 执行当前模板
            result = self.create_prompt_chain(template_id, user_id, current_variables)
            results.append(result)
            
            # 将当前输出作为下一个模板的输入变量
            current_variables['previous_output'] = result
        
        return results
    
    def create_conditional_chain(self, condition: str, template_ids: Dict[str, int],
                                user_id: int, variables: Dict[str, Any]) -> str:
        """
        创建条件链（根据条件选择执行不同的模板）
        
        参数:
            condition: 条件值
            template_ids: 条件到模板ID的映射（如 {'positive': 1, 'negative': 2}）
            user_id: 用户ID
            variables: 变量字典
        
        返回:
            str: 选中模板的输出结果
        
        异常:
            ValueError: 条件不在可用模板中
        """
        if condition not in template_ids:
            raise ValueError(f"条件 '{condition}' 不在可用模板中")
        
        template_id = template_ids[condition]
        return self.create_prompt_chain(template_id, user_id, variables)
    
    def export_template(self, template_id: int, user_id: int) -> Dict[str, Any]:
        """
        导出模板（包含所有版本历史）
        
        参数:
            template_id: 模板ID
            user_id: 用户ID
        
        返回:
            Dict: 模板数据（包含版本历史）
        
        异常:
            ValueError: 模板不存在
        """
        template = self.template_manager.get_template(template_id, user_id)
        if not template:
            raise ValueError(f"模板 {template_id} 不存在")
        
        return {
            'name': template.name,
            'description': template.description,
            'category': template.category,
            'template_content': template.template_content,
            'variables': template.variables,
            'versions': [
                {
                    'version_number': v.version_number,
                    'template_content': v.template_content,
                    'variables': v.variables,
                    'change_log': v.change_log,
                    'created_at': v.created_at.isoformat()
                }
                for v in template.versions
            ],
            'exported_at': datetime.utcnow().isoformat()
        }
    
    def import_template(self, user_id: int, template_data: Dict[str, Any]) -> PromptTemplate:
        """
        导入模板
        
        参数:
            user_id: 用户ID
            template_data: 模板数据（导出的格式）
        
        返回:
            PromptTemplate: 创建的模板对象
        
        异常:
            ValueError: 模板验证失败
        """
        # 验证模板内容
        validation = self.template_manager.validate_template(
            template_data['template_content']
        )
        
        if not validation['valid']:
            raise ValueError(f"模板验证失败: {validation['errors']}")
        
        # 创建模板
        template = self.template_manager.create_template(
            user_id=user_id,
            name=template_data['name'],
            description=template_data.get('description', ''),
            category=template_data.get('category', 'imported'),
            template_content=template_data['template_content'],
            variables=template_data.get('variables', []),
            is_public=False
        )
        
        return template

# 创建全局实例
langchain_integration = LangChainIntegration()
prompt_manager = PromptTemplateManager()