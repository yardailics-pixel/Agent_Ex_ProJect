import json
import os
import sqlite3
from typing import Dict, List, Any, Optional

# 确保环境变量被正确加载
try:
    from dotenv import load_dotenv
    import os
    # 获取当前文件所在目录的父目录（项目根目录）
    current_file = os.path.abspath(__file__)
    project_root = os.path.dirname(os.path.dirname(current_file))
    env_path = os.path.join(project_root, '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path)
        print(f"[INFO] Loaded environment variables from: {env_path}")
    else:
        print(f"[WARNING] .env file not found at: {env_path}")
except ImportError:
    print("[WARNING] dotenv module not installed")
    pass

class SkillService:
    """技能服务类 - 提供多种AI技能的调用能力"""
    
    def __init__(self):
        self.skills = {
            'web_search': {
                'id': 'web_search',
                'name': '实时网络搜索',
                'description': '调用Tavily AI接口实现实时网络搜索，返回经过处理的干净摘要信息',
                'category': '搜索',
                'icon': 'fa-solid fa-search'
            },
            'database_query': {
                'id': 'database_query',
                'name': '数据库查询',
                'description': '根据自然语言查询自动生成SQL语句，支持MySQL/SQLite数据库查询',
                'category': '数据',
                'icon': 'fa-solid fa-database'
            },
            'file_analysis': {
                'id': 'file_analysis',
                'name': '文件分析',
                'description': '支持上传Excel、Word或PDF文件，由AI进行分析并生成报告',
                'category': '文件',
                'icon': 'fa-solid fa-file-text'
            }
        }
    
    def get_all_skills(self) -> List[Dict[str, Any]]:
        """获取所有可用技能列表"""
        return list(self.skills.values())
    
    def get_skill_by_id(self, skill_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取技能信息"""
        return self.skills.get(skill_id)
    
    def execute_web_search(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """
        执行实时网络搜索
        :param query: 用户查询关键词
        :param max_results: 返回结果数量
        :return: 搜索结果字典
        """
        try:
            # 尝试导入Tavily API
            from tavily import TavilyClient
            import os
            
            api_key = os.getenv('TAVILY_API_KEY')
            if not api_key:
                return {
                    'success': False,
                    'message': '未配置Tavily API密钥',
                    'data': []
                }
            
            client = TavilyClient(api_key=api_key)
            response = client.search(query=query, max_results=max_results)
            
            results = []
            for result in response.get('results', []):
                results.append({
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'content': result.get('content', ''),
                    'summary': result.get('summary', '')
                })
            
            # 生成综合摘要
            summary = self._generate_search_summary(results)
            
            return {
                'success': True,
                'message': '搜索成功',
                'data': results,
                'summary': summary,
                'total_results': len(results)
            }
        
        except ImportError:
            return {
                'success': False,
                'message': '未安装tavily-python库，请运行 pip install tavily-python',
                'data': []
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'搜索失败: {str(e)}',
                'data': []
            }
    
    def _generate_search_summary(self, results: List[Dict[str, Any]]) -> str:
        """根据搜索结果生成综合摘要"""
        if not results:
            return ''
        
        summaries = [r.get('summary', '') for r in results if r.get('summary')]
        return '\n\n'.join(summaries[:3])  # 取前3个摘要
    
    def test_database_connection(self, db_type: str = 'sqlite', db_path: str = None) -> Dict[str, Any]:
        """
        测试数据库连接
        :param db_type: 数据库类型（sqlite/mysql）
        :param db_path: 数据库路径或连接信息
        :return: 连接结果字典
        """
        try:
            if db_type == 'sqlite':
                if not db_path:
                    current_file = os.path.abspath(__file__)
                    project_root = os.path.dirname(os.path.dirname(current_file))
                    db_path = os.path.join(project_root, 'instance', 'app.db')
                
                if not os.path.exists(db_path):
                    return {
                        'success': False,
                        'message': f'数据库文件不存在: {db_path}'
                    }
                
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute('SELECT 1')
                result = cursor.fetchone()
                conn.close()
                
                if result and result[0] == 1:
                    return {
                        'success': True,
                        'message': 'SQLite数据库连接成功'
                    }
                else:
                    return {
                        'success': False,
                        'message': '数据库连接验证失败'
                    }
            
            elif db_type == 'mysql':
                import pymysql
                
                if db_path:
                    parts = db_path.split(':')
                    config = {
                        'host': parts[0] if len(parts) > 0 else 'localhost',
                        'port': int(parts[1]) if len(parts) > 1 else 3306,
                        'user': parts[2] if len(parts) > 2 else 'root',
                        'password': parts[3] if len(parts) > 3 else '',
                        'database': parts[4] if len(parts) > 4 else ''
                    }
                else:
                    config = {
                        'host': os.getenv('MYSQL_HOST', 'localhost'),
                        'port': int(os.getenv('MYSQL_PORT', '3306')),
                        'user': os.getenv('MYSQL_USER', 'root'),
                        'password': os.getenv('MYSQL_PASSWORD', ''),
                        'database': os.getenv('MYSQL_DATABASE', '')
                    }
                
                conn = pymysql.connect(**config)
                cursor = conn.cursor()
                cursor.execute('SELECT 1')
                result = cursor.fetchone()
                conn.close()
                
                if result and result[0] == 1:
                    return {
                        'success': True,
                        'message': f'MySQL数据库连接成功 ({config["host"]}:{config["port"]})'
                    }
                else:
                    return {
                        'success': False,
                        'message': '数据库连接验证失败'
                    }
            else:
                return {
                    'success': False,
                    'message': f'不支持的数据库类型: {db_type}'
                }
        
        except ImportError:
            return {
                'success': False,
                'message': '未安装必要的数据库驱动库'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'连接失败: {str(e)}'
            }
    
    def execute_database_query(self, query: str, db_type: str = 'sqlite', db_path: str = None) -> Dict[str, Any]:
        """
        执行数据库查询（仅支持SELECT语句）
        :param query: 用户自然语言查询
        :param db_type: 数据库类型（sqlite/mysql）
        :param db_path: 数据库路径或连接信息
        :return: 查询结果字典
        """
        try:
            sql_query = None
            
            # 如果已经是SELECT语句，直接使用
            if query.strip().upper().startswith('SELECT'):
                sql_query = query.strip()
            else:
                # 尝试从自然语言生成SQL（传递数据库类型和路径）
                sql_query = self._generate_sql_from_natural_language(query, db_type, db_path)
            
            # 验证生成的SQL
            if not sql_query:
                return {
                    'success': False,
                    'message': '无法将您的查询转换为SQL语句，请尝试使用更明确的查询方式',
                    'data': []
                }
            
            # 安全检查：仅允许SELECT查询
            if not sql_query.upper().startswith('SELECT'):
                return {
                    'success': False,
                    'message': '安全限制：仅允许执行SELECT查询语句',
                    'data': []
                }
            
            print(f"[DB QUERY] 生成的SQL: {sql_query}")
            
            # 执行查询
            if db_type == 'sqlite':
                return self._execute_sqlite_query(sql_query, db_path)
            elif db_type == 'mysql':
                return self._execute_mysql_query(sql_query, db_path)
            else:
                return {
                    'success': False,
                    'message': f'不支持的数据库类型: {db_type}',
                    'data': []
                }
        
        except Exception as e:
            return {
                'success': False,
                'message': f'数据库查询失败: {str(e)}',
                'data': []
            }
    
    def _generate_sql_from_natural_language(self, query: str, db_type: str = 'sqlite', db_path: str = None) -> Optional[str]:
        """
        根据自然语言查询生成SQL语句
        先尝试使用规则匹配，再尝试LLM生成
        :param query: 用户查询
        :param db_type: 数据库类型
        :param db_path: 数据库路径/配置
        """
        # 先尝试规则匹配
        sql_result = self._match_simple_query(query)
        if sql_result:
            return sql_result
        
        # 如果规则匹配失败，尝试LLM生成
        from services.model_manager import get_model_manager
        
        try:
            mm = get_model_manager()
            models = mm.get_available_models()
            if not models:
                return None
            
            # 获取数据库表结构
            schema = self._get_database_schema(db_type, db_path)
            
            prompt = f"""
将以下自然语言查询转换为SQL SELECT语句：

用户查询：{query}

数据库表结构：
{schema}

要求：
1. 仅生成SELECT语句，不要包含其他内容
2. 使用上述表结构中的表名和字段名
3. 如果无法确定表名或字段名，使用合理的默认名称
4. 不要执行DELETE、UPDATE、INSERT等危险操作
5. 只输出SQL语句，不要有任何解释性文字

输出格式：仅输出SQL语句
"""
            
            messages = [{'role': 'user', 'content': prompt}]
            response, _, _ = mm.call_model(models[0]['name'], messages, 1)
            
            response = str(response).strip()
            if response.upper().startswith('SELECT'):
                return response
            return None
        except Exception as e:
            print(f"[ERROR] SQL生成失败: {e}")
            return None
    
    def _match_simple_query(self, query: str) -> Optional[str]:
        """
        简单规则匹配，处理常见查询
        """
        query = query.lower().strip()
        
        # 查询用户表
        if '用户' in query and ('所有' in query or '全部' in query or '记录' in query):
            return 'SELECT * FROM users'
        
        # 查询聊天记录
        if '聊天' in query and ('记录' in query or '历史' in query):
            return 'SELECT * FROM chats'
        
        # 查询消息记录
        if '消息' in query and ('记录' in query or '历史' in query):
            return 'SELECT * FROM messages'
        
        # 查询记忆记录
        if '记忆' in query and ('记录' in query or '所有' in query):
            return 'SELECT * FROM memory'
        
        # 查询提示词记录
        if '提示词' in query and ('记录' in query or '所有' in query):
            return 'SELECT * FROM prompt'
        
        # 查询特定用户
        if '用户' in query and 'id' in query:
            import re
            match = re.search(r'id\s*[=:：]\s*(\d+)', query)
            if match:
                return f'SELECT * FROM users WHERE id = {match.group(1)}'
        
        # 查询特定聊天
        if '聊天' in query and 'id' in query:
            import re
            match = re.search(r'id\s*[=:：]\s*(\d+)', query)
            if match:
                return f'SELECT * FROM chats WHERE id = {match.group(1)}'
        
        return None
    
    def _get_database_schema(self, db_type: str = 'sqlite', db_path: str = None) -> str:
        """
        获取数据库的表结构信息
        :param db_type: 数据库类型
        :param db_path: 数据库路径/配置
        :return: 表结构描述字符串
        """
        schema = []
        
        if db_type == 'sqlite':
            if not db_path:
                current_file = os.path.abspath(__file__)
                project_root = os.path.dirname(os.path.dirname(current_file))
                db_path = os.path.join(project_root, 'instance', 'app.db')
            
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # 获取所有表名
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [row[0] for row in cursor.fetchall()]
                
                for table in tables:
                    # 获取表结构
                    cursor.execute(f"PRAGMA table_info({table});")
                    columns = cursor.fetchall()
                    column_names = [col[1] for col in columns]
                    schema.append(f"- {table}: {', '.join(column_names)}")
                
                conn.close()
            except Exception as e:
                print(f"[ERROR] 获取SQLite表结构失败: {e}")
                # 返回默认表结构
                schema = [
                    '- users: id, name, email, created_at',
                    '- chats: id, user_id, title, created_at',
                    '- messages: id, chat_id, content, role, created_at',
                    '- memory: id, user_id, chat_id, content, memory_type, created_at',
                    '- prompt: id, user_id, name, content, created_at'
                ]
        
        elif db_type == 'mysql':
            # MySQL连接配置
            try:
                import pymysql
                
                if db_path:
                    parts = db_path.split(':')
                    config = {
                        'host': parts[0] if len(parts) > 0 else 'localhost',
                        'port': int(parts[1]) if len(parts) > 1 else 3306,
                        'user': parts[2] if len(parts) > 2 else 'root',
                        'password': parts[3] if len(parts) > 3 else '',
                        'database': parts[4] if len(parts) > 4 else ''
                    }
                else:
                    config = {
                        'host': os.getenv('MYSQL_HOST', 'localhost'),
                        'port': int(os.getenv('MYSQL_PORT', '3306')),
                        'user': os.getenv('MYSQL_USER', 'root'),
                        'password': os.getenv('MYSQL_PASSWORD', ''),
                        'database': os.getenv('MYSQL_DATABASE', '')
                    }
                
                conn = pymysql.connect(**config)
                cursor = conn.cursor()
                
                cursor.execute("SHOW TABLES;")
                tables = [row[0] for row in cursor.fetchall()]
                
                for table in tables:
                    cursor.execute(f"DESCRIBE {table};")
                    columns = cursor.fetchall()
                    column_names = [col[0] for col in columns]
                    schema.append(f"- {table}: {', '.join(column_names)}")
                
                conn.close()
            except Exception as e:
                print(f"[ERROR] 获取MySQL表结构失败: {e}")
                schema = ['- (无法获取表结构)']
        
        return '\n'.join(schema)
    
    def _execute_sqlite_query(self, sql_query: str, db_path: str = None) -> Dict[str, Any]:
        """执行SQLite查询"""
        try:
            if not db_path:
                # 使用绝对路径
                current_file = os.path.abspath(__file__)
                project_root = os.path.dirname(os.path.dirname(current_file))
                db_path = os.path.join(project_root, 'instance', 'app.db')
                print(f"[INFO] SQLite database path: {db_path}")
            
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            
            cursor = conn.cursor()
            cursor.execute(sql_query)
            
            columns = [desc[0] for desc in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            conn.close()
            
            return {
                'success': True,
                'message': '查询成功',
                'data': rows,
                'columns': columns,
                'row_count': len(rows)
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'SQLite查询失败: {str(e)}',
                'data': []
            }
    
    def _execute_mysql_query(self, sql_query: str, db_config: str = None) -> Dict[str, Any]:
        """执行MySQL查询"""
        try:
            import pymysql
            
            # 解析数据库配置
            if db_config:
                # 格式: host:port:user:password:database
                parts = db_config.split(':')
                config = {
                    'host': parts[0] if len(parts) > 0 else 'localhost',
                    'port': int(parts[1]) if len(parts) > 1 else 3306,
                    'user': parts[2] if len(parts) > 2 else 'root',
                    'password': parts[3] if len(parts) > 3 else '',
                    'database': parts[4] if len(parts) > 4 else ''
                }
            else:
                # 使用环境变量配置
                config = {
                    'host': os.getenv('MYSQL_HOST', 'localhost'),
                    'port': int(os.getenv('MYSQL_PORT', '3306')),
                    'user': os.getenv('MYSQL_USER', 'root'),
                    'password': os.getenv('MYSQL_PASSWORD', ''),
                    'database': os.getenv('MYSQL_DATABASE', '')
                }
            
            conn = pymysql.connect(**config)
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            
            cursor.execute(sql_query)
            rows = cursor.fetchall()
            
            conn.close()
            
            return {
                'success': True,
                'message': '查询成功',
                'data': rows,
                'columns': list(rows[0].keys()) if rows else [],
                'row_count': len(rows)
            }
        except ImportError:
            return {
                'success': False,
                'message': '未安装pymysql库，请运行 pip install pymysql',
                'data': []
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'MySQL查询失败: {str(e)}',
                'data': []
            }
    
    def execute_file_analysis(self, file_path: str, analysis_type: str = 'summary') -> Dict[str, Any]:
        """
        执行文件分析
        :param file_path: 文件路径
        :param analysis_type: 分析类型（summary/table/insights）
        :return: 分析结果
        """
        try:
            file_ext = file_path.split('.')[-1].lower()
            
            if file_ext in ['xlsx', 'xls']:
                return self._analyze_excel_file(file_path, analysis_type)
            elif file_ext == 'docx':
                return self._analyze_docx_file(file_path, analysis_type)
            elif file_ext == 'pdf':
                return self._analyze_pdf_file(file_path, analysis_type)
            else:
                return {
                    'success': False,
                    'message': f'不支持的文件格式: {file_ext}',
                    'data': {}
                }
        except Exception as e:
            return {
                'success': False,
                'message': f'文件分析失败: {str(e)}',
                'data': {}
            }
    
    def _analyze_excel_file(self, file_path: str, analysis_type: str) -> Dict[str, Any]:
        """分析Excel文件"""
        try:
            import pandas as pd
            
            df = pd.read_excel(file_path)
            
            if analysis_type == 'summary':
                summary = {
                    'rows': len(df),
                    'columns': len(df.columns),
                    'column_names': list(df.columns),
                    'dtypes': df.dtypes.astype(str).to_dict(),
                    'sample_data': df.head(5).to_dict('records'),
                    'basic_stats': df.describe().to_dict() if not df.empty else {}
                }
                
                # 生成AI分析报告
                report = self._generate_analysis_report(df, "Excel")
                
                return {
                    'success': True,
                    'message': 'Excel分析完成',
                    'data': summary,
                    'report': report,
                    'file_type': 'excel'
                }
            else:
                return {
                    'success': True,
                    'message': 'Excel分析完成',
                    'data': df.to_dict('records'),
                    'file_type': 'excel'
                }
        except ImportError:
            return {
                'success': False,
                'message': '未安装pandas库，请运行 pip install pandas openpyxl',
                'data': {}
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Excel分析失败: {str(e)}',
                'data': {}
            }
    
    def _analyze_docx_file(self, file_path: str, analysis_type: str) -> Dict[str, Any]:
        """分析Word文档"""
        try:
            from docx import Document
            
            doc = Document(file_path)
            content = '\n'.join([para.text for para in doc.paragraphs])
            
            # 生成AI分析报告
            report = self._generate_text_report(content, "Word文档")
            
            return {
                'success': True,
                'message': 'Word分析完成',
                'data': {
                    'content': content,
                    'word_count': len(content),
                    'paragraph_count': len(doc.paragraphs)
                },
                'report': report,
                'file_type': 'docx'
            }
        except ImportError:
            return {
                'success': False,
                'message': '未安装python-docx库，请运行 pip install python-docx',
                'data': {}
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Word分析失败: {str(e)}',
                'data': {}
            }
    
    def _analyze_pdf_file(self, file_path: str, analysis_type: str) -> Dict[str, Any]:
        """分析PDF文件"""
        try:
            import pdfplumber
            
            content = ''
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    content += page.extract_text() + '\n'
            
            # 生成AI分析报告
            report = self._generate_text_report(content, "PDF文档")
            
            return {
                'success': True,
                'message': 'PDF分析完成',
                'data': {
                    'content': content,
                    'word_count': len(content),
                    'page_count': len(pdf.pages) if 'pdf' in locals() else 0
                },
                'report': report,
                'file_type': 'pdf'
            }
        except ImportError:
            return {
                'success': False,
                'message': '未安装pdfplumber库，请运行 pip install pdfplumber',
                'data': {}
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'PDF分析失败: {str(e)}',
                'data': {}
            }
    
    def _generate_analysis_report(self, df, file_type: str) -> str:
        """生成表格数据分析报告"""
        from services.model_manager import get_model_manager
        
        try:
            mm = get_model_manager()
            models = mm.get_available_models()
            if not models:
                return "无法生成分析报告：未找到可用模型"
            
            prompt = f"""
请分析以下{file_type}表格数据并生成详细分析报告：

数据摘要：
- 行数: {len(df)}
- 列数: {len(df.columns)}
- 列名: {list(df.columns)}

数据样本（前3行）：
{df.head(3).to_string()}

统计信息：
{df.describe().to_string()}

请提供：
1. 数据概览
2. 主要发现和洞察
3. 数据质量评估
4. 建议的分析方向
"""
            
            messages = [{'role': 'user', 'content': prompt}]
            response, _, _ = mm.call_model(models[0]['name'], messages, 1)
            
            return response
        except Exception as e:
            return f"报告生成失败: {str(e)}"
    
    def _generate_text_report(self, content: str, file_type: str) -> str:
        """生成文本内容分析报告"""
        from services.model_manager import get_model_manager
        
        try:
            mm = get_model_manager()
            models = mm.get_available_models()
            if not models:
                return "无法生成分析报告：未找到可用模型"
            
            prompt = f"""
请分析以下{file_type}内容并生成详细总结报告：

内容（前2000字）：
{content[:2000]}

请提供：
1. 内容概述
2. 主要观点和结论
3. 关键数据和事实
4. 总结和建议
"""
            
            messages = [{'role': 'user', 'content': prompt}]
            response, _, _ = mm.call_model(models[0]['name'], messages, 1)
            
            return response
        except Exception as e:
            return f"报告生成失败: {str(e)}"
    
    def generate_pdf_report(self, data: Dict[str, Any], output_path: str) -> bool:
        """
        生成PDF格式分析报告
        :param data: 分析数据
        :param output_path: 输出路径
        :return: 是否成功
        """
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet
            
            doc = SimpleDocTemplate(output_path, pagesize=letter)
            styles = getSampleStyleSheet()
            elements = []
            
            # 标题
            elements.append(Paragraph("AI分析报告", styles['Title']))
            elements.append(Spacer(1, 20))
            
            # 报告内容
            if 'report' in data:
                elements.append(Paragraph("分析摘要", styles['Heading2']))
                elements.append(Spacer(1, 10))
                elements.append(Paragraph(data['report'], styles['BodyText']))
                elements.append(Spacer(1, 20))
            
            # 数据表格
            if 'data' in data and isinstance(data['data'], dict):
                if 'column_names' in data['data'] and 'sample_data' in data['data']:
                    elements.append(Paragraph("数据预览", styles['Heading2']))
                    elements.append(Spacer(1, 10))
                    
                    # 创建表格
                    columns = data['data']['column_names']
                    rows = data['data']['sample_data'][:5]
                    
                    if rows:
                        table_data = [columns]
                        for row in rows:
                            table_data.append([str(row.get(col, '')) for col in columns])
                        
                        table = Table(table_data)
                        table.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                            ('GRID', (0, 0), (-1, -1), 1, colors.black)
                        ]))
                        elements.append(table)
            
            # 构建PDF
            doc.build(elements)
            return True
        except ImportError:
            print("未安装reportlab库")
            return False
        except Exception as e:
            print(f"PDF生成失败: {e}")
            return False

# 创建全局技能服务实例
skill_service = SkillService()