#!/usr/bin/env python3
"""
案件管理器 - 处理真实案件数据的上传、下载、修改等操作
"""

import os
import json
import sqlite3
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import uuid
import logging

logger = logging.getLogger(__name__)

class CaseManager:
    """案件管理器"""
    
    def __init__(self, cases_dir: Path):
        self.cases_dir = cases_dir
        self.cases_dir.mkdir(exist_ok=True)
        
    def create_case(self, case_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建新案件"""
        try:
            case_id = case_data.get('id') or str(uuid.uuid4())
            case_name = case_data.get('name')
            description = case_data.get('description', '')
            status = case_data.get('status', 'active')
            
            if not case_name:
                raise ValueError("案件名称不能为空")
            
            # 创建案件目录
            case_dir = self.cases_dir / case_id
            case_dir.mkdir(exist_ok=True)
            
            # 创建案件信息文件
            case_info = {
                "id": case_id,
                "name": case_name,
                "description": description,
                "status": status,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "file_count": 0,
                "total_size": 0
            }
            
            # 保存案件信息
            with open(case_dir / "case_info.json", "w", encoding="utf-8") as f:
                json.dump(case_info, f, ensure_ascii=False, indent=2)
            
            # 创建必要的子目录
            (case_dir / "files").mkdir(exist_ok=True)
            (case_dir / "analysis").mkdir(exist_ok=True)
            (case_dir / "exports").mkdir(exist_ok=True)
            
            logger.info(f"案件创建成功: {case_id} - {case_name}")
            return case_info
            
        except Exception as e:
            logger.error(f"案件创建失败: {e}")
            raise
    
    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        """获取案件信息"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return None
            
            case_info_file = case_dir / "case_info.json"
            if not case_info_file.exists():
                return None
            
            with open(case_info_file, "r", encoding="utf-8") as f:
                case_info = json.load(f)
            
            # 获取文件列表
            files_dir = case_dir / "files"
            if files_dir.exists():
                files = []
                for file_path in files_dir.glob("*"):
                    if file_path.is_file():
                        file_info = {
                            "name": file_path.name,
                            "size": file_path.stat().st_size,
                            "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
                            "type": file_path.suffix.lower()
                        }
                        files.append(file_info)
                case_info["files"] = files
                case_info["file_count"] = len(files)
            
            return case_info
            
        except Exception as e:
            logger.error(f"获取案件信息失败: {e}")
            return None
    
    def update_case(self, case_id: str, updates: Dict[str, Any]) -> bool:
        """更新案件信息"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return False
            
            case_info_file = case_dir / "case_info.json"
            if not case_info_file.exists():
                return False
            
            # 读取现有信息
            with open(case_info_file, "r", encoding="utf-8") as f:
                case_info = json.load(f)
            
            # 更新字段
            for key, value in updates.items():
                if key in case_info and key not in ['id', 'created_at']:
                    case_info[key] = value
            
            # 更新修改时间
            case_info["updated_at"] = datetime.now().isoformat()
            
            # 保存更新
            with open(case_info_file, "w", encoding="utf-8") as f:
                json.dump(case_info, f, ensure_ascii=False, indent=2)
            
            logger.info(f"案件更新成功: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"案件更新失败: {e}")
            return False
    
    def delete_case(self, case_id: str) -> bool:
        """删除案件"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return False
            
            # 删除案件目录
            shutil.rmtree(case_dir)
            
            logger.info(f"案件删除成功: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"案件删除失败: {e}")
            return False
    
    def list_cases(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取案件列表"""
        try:
            cases = []
            
            for case_dir in self.cases_dir.iterdir():
                if case_dir.is_dir():
                    case_info = self.get_case(case_dir.name)
                    if case_info:
                        if status is None or case_info.get('status') == status:
                            cases.append(case_info)
            
            # 按更新时间排序
            cases.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
            
            return cases
            
        except Exception as e:
            logger.error(f"获取案件列表失败: {e}")
            return []
    
    def add_file_to_case(self, case_id: str, file_path: Path, filename: str = None) -> bool:
        """向案件添加文件"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return False
            
            files_dir = case_dir / "files"
            files_dir.mkdir(exist_ok=True)
            
            # 确定目标文件名
            if filename is None:
                filename = file_path.name
            
            target_path = files_dir / filename
            
            # 如果文件已存在，添加数字后缀
            counter = 1
            original_name = target_path.stem
            original_suffix = target_path.suffix
            
            while target_path.exists():
                filename = f"{original_name}_{counter}{original_suffix}"
                target_path = files_dir / filename
                counter += 1
            
            # 复制文件
            shutil.copy2(file_path, target_path)
            
            # 更新案件信息
            self._update_case_file_count(case_id)
            
            logger.info(f"文件添加到案件成功: {case_id} - {filename}")
            return True
            
        except Exception as e:
            logger.error(f"添加文件到案件失败: {e}")
            return False
    
    def get_case_files(self, case_id: str) -> List[Dict[str, Any]]:
        """获取案件文件列表"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return []
            
            files_dir = case_dir / "files"
            if not files_dir.exists():
                return []
            
            files = []
            for file_path in files_dir.iterdir():
                if file_path.is_file():
                    file_info = {
                        "id": str(uuid.uuid4()),
                        "name": file_path.name,
                        "size": file_path.stat().st_size,
                        "path": str(file_path),
                        "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
                        "type": file_path.suffix.lower(),
                        "upload_time": datetime.now().isoformat()
                    }
                    files.append(file_info)
            
            # 按修改时间排序
            files.sort(key=lambda x: x.get('modified', ''), reverse=True)
            
            return files
            
        except Exception as e:
            logger.error(f"获取案件文件列表失败: {e}")
            return []
    
    def download_case_file(self, case_id: str, filename: str) -> Optional[Path]:
        """下载案件文件"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return None
            
            file_path = case_dir / "files" / filename
            if not file_path.exists():
                return None
            
            return file_path
            
        except Exception as e:
            logger.error(f"下载案件文件失败: {e}")
            return None
    
    def delete_case_file(self, case_id: str, filename: str) -> bool:
        """删除案件文件"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return False
            
            file_path = case_dir / "files" / filename
            if not file_path.exists():
                return False
            
            file_path.unlink()
            
            # 更新案件信息
            self._update_case_file_count(case_id)
            
            logger.info(f"删除案件文件成功: {case_id} - {filename}")
            return True
            
        except Exception as e:
            logger.error(f"删除案件文件失败: {e}")
            return False
    
    def _update_case_file_count(self, case_id: str):
        """更新案件文件计数"""
        try:
            case_info = self.get_case(case_id)
            if case_info:
                files = self.get_case_files(case_id)
                total_size = sum(f.get('size', 0) for f in files)
                
                updates = {
                    "file_count": len(files),
                    "total_size": total_size,
                    "updated_at": datetime.now().isoformat()
                }
                
                self.update_case(case_id, updates)
                
        except Exception as e:
            logger.error(f"更新案件文件计数失败: {e}")
    
    def export_case(self, case_id: str, format_type: str = 'zip') -> Optional[Path]:
        """导出案件"""
        try:
            case_dir = self.cases_dir / case_id
            if not case_dir.exists():
                return None
            
            if format_type == 'zip':
                # 创建ZIP文件
                import zipfile
                
                export_file = case_dir / "exports" / f"case_{case_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
                export_file.parent.mkdir(exist_ok=True)
                
                with zipfile.ZipFile(export_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    # 添加案件信息
                    case_info_file = case_dir / "case_info.json"
                    if case_info_file.exists():
                        zipf.write(case_info_file, "case_info.json")
                    
                    # 添加文件
                    files_dir = case_dir / "files"
                    if files_dir.exists():
                        for file_path in files_dir.iterdir():
                            if file_path.is_file():
                                zipf.write(file_path, f"files/{file_path.name}")
                
                logger.info(f"案件导出成功: {case_id}")
                return export_file
                
        except Exception as e:
            logger.error(f"导出案件失败: {e}")
            return None
    
    def get_case_statistics(self, case_id: str) -> Dict[str, Any]:
        """获取案件统计信息"""
        try:
            case_info = self.get_case(case_id)
            if not case_info:
                return {}
            
            files = self.get_case_files(case_id)
            
            # 基本统计
            stats = {
                "total_files": len(files),
                "total_size": sum(f.get('size', 0) for f in files),
                "file_types": {},
                "date_range": {
                    "earliest": None,
                    "latest": None
                }
            }
            
            # 文件类型统计
            for file_info in files:
                file_type = file_info.get('type', 'unknown')
                stats["file_types"][file_type] = stats["file_types"].get(file_type, 0) + 1
            
            # 时间范围统计
            if files:
                modified_dates = [f.get('modified') for f in files if f.get('modified')]
                if modified_dates:
                    stats["date_range"]["earliest"] = min(modified_dates)
                    stats["date_range"]["latest"] = max(modified_dates)
            
            return stats
            
        except Exception as e:
            logger.error(f"获取案件统计信息失败: {e}")
            return {}

# ==================== 使用示例 ====================

if __name__ == "__main__":
    # 创建案件管理器
    case_manager = CaseManager(Path("test_cases"))
    
    # 创建测试案件
    test_case = {
        "name": "经济纠纷调查案件",
        "description": "涉及多个账户的资金流向分析",
        "status": "active"
    }
    
    case_info = case_manager.create_case(test_case)
    print(f"创建案件: {case_info}")
    
    # 获取案件列表
    cases = case_manager.list_cases()
    print(f"案件列表: {cases}")
    
    # 获取单个案件
    case = case_manager.get_case(case_info["id"])
    print(f"案件详情: {case}")
    
    # 更新案件
    updates = {"description": "更新后的案件描述"}
    success = case_manager.update_case(case_info["id"], updates)
    print(f"更新案件: {success}")
    
    # 获取统计信息
    stats = case_manager.get_case_statistics(case_info["id"])
    print(f"统计信息: {stats}")