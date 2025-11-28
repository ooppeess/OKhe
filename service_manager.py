#!/usr/bin/env python3
"""
资金分析平台 - 服务管理器
提供启动、停止、重启、状态检查等功能
"""

import os
import sys
import subprocess
import signal
import time
import psutil
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent

def get_process_info():
    """获取进程信息"""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
            if 'uvicorn' in cmdline and 'app_structure' in cmdline:
                processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'cmdline': cmdline
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return processes

def start_service(port=8000, reload=True):
    """启动服务"""
    print("正在启动资金分析平台服务...")
    
    # 检查是否已在运行
    processes = get_process_info()
    if processes:
        print("⚠️  检测到服务已在运行:")
        for proc in processes:
            print(f"   PID: {proc['pid']}, 命令: {proc['cmdline'][:100]}...")
        return False
    
    # 启动命令
    cmd = [
        sys.executable, 'start_service.py',
        '--port', str(port)
    ]
    
    if reload:
        cmd.append('--reload')
    
    try:
        # 设置环境变量
        env = os.environ.copy()
        env['PYTHONPATH'] = str(PROJECT_ROOT)
        
        # 启动服务（后台运行）
        process = subprocess.Popen(cmd, env=env, cwd=PROJECT_ROOT)
        
        print(f"✅ 服务启动命令已提交，PID: {process.pid}")
        time.sleep(3)  # 等待服务启动
        
        # 检查是否成功启动
        processes = get_process_info()
        if processes:
            print("✅ 服务启动成功！")
            print(f"🌐 访问地址: http://localhost:{port}")
            print(f"📊 API文档: http://localhost:{port}/docs")
            return True
        else:
            print("❌ 服务启动失败，请检查日志")
            return False
            
    except Exception as e:
        print(f"❌ 启动服务时出错: {e}")
        return False

def stop_service():
    """停止服务"""
    print("正在停止资金分析平台服务...")
    
    processes = get_process_info()
    if not processes:
        print("ℹ️  未检测到运行中的服务")
        return True
    
    stopped_count = 0
    for proc in processes:
        try:
            os.kill(proc['pid'], signal.SIGTERM)
            print(f"✅ 已停止进程 PID: {proc['pid']}")
            stopped_count += 1
        except ProcessLookupError:
            print(f"⚠️  进程 PID: {proc['pid']} 已不存在")
        except Exception as e:
            print(f"❌ 停止进程 PID: {proc['pid']} 失败: {e}")
    
    # 等待进程完全退出
    time.sleep(2)
    
    # 检查是否还有残留进程
    remaining_processes = get_process_info()
    if remaining_processes:
        print("⚠️  发现残留进程，强制终止...")
        for proc in remaining_processes:
            try:
                os.kill(proc['pid'], signal.SIGKILL)
                print(f"✅ 已强制终止进程 PID: {proc['pid']}")
            except Exception as e:
                print(f"❌ 强制终止进程失败: {e}")
    
    if stopped_count > 0:
        print(f"✅ 已成功停止 {stopped_count} 个进程")
        return True
    else:
        print("❌ 没有进程被停止")
        return False

def restart_service(port=8000, reload=True):
    """重启服务"""
    print("正在重启资金分析平台服务...")
    
    if stop_service():
        time.sleep(2)  # 等待完全停止
        return start_service(port, reload)
    else:
        print("❌ 停止服务失败，无法重启")
        return False

def show_status():
    """显示服务状态"""
    print("资金分析平台服务状态:")
    print("-" * 40)
    
    processes = get_process_info()
    
    if processes:
        print("✅ 服务正在运行")
        for proc in processes:
            print(f"   PID: {proc['pid']}")
            print(f"   启动命令: {proc['cmdline'][:80]}...")
            
            # 获取进程详细信息
            try:
                p = psutil.Process(proc['pid'])
                print(f"   CPU使用率: {p.cpu_percent()}%")
                print(f"   内存使用: {p.memory_info().rss / 1024 / 1024:.1f} MB")
                print(f"   启动时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(p.create_time()))}")
            except:
                pass
            print()
    else:
        print("❌ 服务未运行")

def show_help():
    """显示帮助信息"""
    print("""
资金分析平台 - 服务管理器

使用方法:
    python service_manager.py <command> [options]

命令:
    start    - 启动服务
    stop     - 停止服务  
    restart  - 重启服务
    status   - 查看服务状态
    help     - 显示帮助信息

选项:
    --port PORT    - 指定端口号 (默认: 8000)
    --no-reload    - 禁用自动重载 (生产环境使用)

示例:
    python service_manager.py start
    python service_manager.py start --port 8080
    python service_manager.py restart --no-reload
    python service_manager.py status
""")

def main():
    """主函数"""
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    # 解析参数
    port = 8000
    reload = True
    
    if '--port' in sys.argv:
        try:
            port_index = sys.argv.index('--port')
            port = int(sys.argv[port_index + 1])
        except (IndexError, ValueError):
            print("❌ 端口号参数错误")
            return
    
    if '--no-reload' in sys.argv:
        reload = False
    
    # 执行命令
    if command == 'start':
        start_service(port, reload)
    elif command == 'stop':
        stop_service()
    elif command == 'restart':
        restart_service(port, reload)
    elif command == 'status':
        show_status()
    elif command == 'help':
        show_help()
    else:
        print(f"❌ 未知命令: {command}")
        show_help()

if __name__ == "__main__":
    main()