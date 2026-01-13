#!/usr/bin/env python3
"""
Fin-Agent Web API 启动脚本
用于启动Web服务，包括数据更新功能
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_api import app
from fin_agent.data_updater import get_data_updater

def main():
    print("Starting Fin-Agent Web API with enhanced data updater...")
    print("Frontend available at: http://localhost:5001")
    print("API available at: http://localhost:5001/api/health")
    
    # 确保数据更新服务已启动
    try:
        updater = get_data_updater()
        updater.start()
        print("数据更新服务已启动")
    except Exception as e:
        print(f"启动数据更新服务失败: {e}")
    
    # 以生产模式运行（不使用debug模式以避免multiprocessing问题）
    app.run(debug=False, host='127.0.0.1', port=5001, threaded=True)

if __name__ == "__main__":
    main()