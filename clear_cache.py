"""
清除模型缓存
"""
import os
import sys
project_path = r'C:\Users\kk\Desktop\Agent_Ex'
if project_path not in sys.path:
    sys.path.insert(0, project_path)

from dotenv import load_dotenv
load_dotenv()

from flask import Flask
from app import app
from model import ModelCache, db

with app.app_context():
    print('[1] 清除所有模型缓存')
    
    count = ModelCache.query.delete()
    db.session.commit()
    
    print(f'  清除了 {count} 条缓存记录')
    
    print('[DONE]')
