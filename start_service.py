#!/usr/bin/env python3
"""
资金分析平台 - 服务启动脚本
"""

import os
import sys
import subprocess
import signal
import time
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent

def check_port(port=8000):
    """检查端口是否被占用"""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('localhost', port))
            return True
        except OSError:
            return False

def kill_process_on_port(port=8000):
    """杀掉占用指定端口的进程"""
    try:
        # Windows系统
        if os.name == 'nt':
            result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if f':{port}' in line and 'LISTENING' in line:
                    pid = line.split()[-1]
                    subprocess.run(['taskkill', '/F', '/PID', pid], capture_output=True)
                    print(f"已杀掉占用端口 {port} 的进程 PID: {pid}")
        # Linux/Mac系统
        else:
            result = subprocess.run(['lsof', '-ti', f':{port}'], capture_output=True, text=True)
            if result.stdout.strip():
                pid = result.stdout.strip()
                subprocess.run(['kill', '-9', pid], capture_output=True)
                print(f"已杀掉占用端口 {port} 的进程 PID: {pid}")
    except Exception as e:
        print(f"清理端口时出错: {e}")

def setup_environment():
    """设置环境"""
    print("正在设置环境...")
    
    # 确保必要的目录存在
    directories = ['cases', 'temp_uploads', 'logs', 'static/css', 'static/js']
    for dir_name in directories:
        dir_path = PROJECT_ROOT / dir_name
        dir_path.mkdir(exist_ok=True)
        print(f"✓ 目录已创建: {dir_path}")
    
    # 检查requirements.txt
    requirements_file = PROJECT_ROOT / 'requirements.txt'
    if requirements_file.exists():
        print("✓ 找到依赖文件 requirements.txt")
    else:
        print("⚠ 未找到 requirements.txt 文件")
    
    print("环境设置完成！")

def start_fastapi_server(port=8000, reload=True):
    """启动FastAPI服务器"""
    print(f"\n正在启动FastAPI服务器，端口: {port}")
    
    # 检查端口占用
    if not check_port(port):
        print(f"端口 {port} 已被占用，正在清理...")
        kill_process_on_port(port)
        time.sleep(2)
    
    # 启动命令
    cmd = [
        sys.executable, '-m', 'uvicorn',
        'app_structure:app',  # 使用app_structure模块
        '--host', '0.0.0.0',
        '--port', str(port),
        '--workers', '1'
    ]
    
    if reload:
        cmd.append('--reload')
    
    print(f"启动命令: {' '.join(cmd)}")
    
    try:
        # 设置环境变量
        env = os.environ.copy()
        env['PYTHONPATH'] = str(PROJECT_ROOT)
        
        # 启动服务器
        process = subprocess.Popen(cmd, env=env, cwd=PROJECT_ROOT)
        
        print(f"\n✅ FastAPI服务器已启动！")
        print(f"🌐 访问地址: http://localhost:{port}")
        print(f"📱 移动端访问: http://<你的IP>:{port}")
        print(f"📊 API文档: http://localhost:{port}/docs")
        print(f"🔍 替代文档: http://localhost:{port}/redoc")
        print("\n按 Ctrl+C 停止服务器...")
        
        # 等待进程结束
        process.wait()
        
    except KeyboardInterrupt:
        print("\n\n正在停止服务器...")
        process.terminate()
        process.wait()
        print("✅ 服务器已停止")
    except Exception as e:
        print(f"❌ 启动服务器时出错: {e}")
        sys.exit(1)

def create_basic_files():
    """创建基本文件"""
    print("\n创建基本文件...")
    
    # 创建requirements.txt
    requirements_content = """fastapi==0.104.1
uvicorn[standard]==0.24.0
pandas==2.1.3
numpy==1.24.3
python-multipart==0.0.6
jinja2==3.1.2
aiofiles==23.2.1
"""
    
    requirements_file = PROJECT_ROOT / 'requirements.txt'
    if not requirements_file.exists():
        with open(requirements_file, 'w', encoding='utf-8') as f:
            f.write(requirements_content)
        print("✓ 创建 requirements.txt")
    
    # 创建空的__init__.py文件
    init_files = [
        'app/__init__.py',
        'app/api/__init__.py',
        'app/api/routers/__init__.py',
        'app/services/__init__.py',
        'app/models/__init__.py',
        'app/core/__init__.py',
        'app/utils/__init__.py'
    ]
    
    for init_file in init_files:
        init_path = PROJECT_ROOT / init_file
        init_path.parent.mkdir(parents=True, exist_ok=True)
        if not init_path.exists():
            init_path.touch()
            print(f"✓ 创建 {init_file}")

def main():
    """主函数"""
    print("=" * 60)
    print("资金分析平台 - 服务启动器")
    print("=" * 60)
    
    # 设置环境
    setup_environment()
    
    # 创建基本文件
    create_basic_files()
    
    # 启动服务器
    start_fastapi_server(port=8000, reload=True)

if __name__ == "__main__":
    main()