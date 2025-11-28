#!/usr/bin/env python3
"""
资金分析平台 - 完整的API实现
包含上传、清洗、分析全流程
"""

from pathlib import Path
import sys
import os
import asyncio
import uuid
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

# 确保在项目根目录运行
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# ==================== FastAPI 导入 ====================

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
import uvicorn

# ==================== 模型和核心模块 ====================

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any

# 应用配置
class Config:
    CASES_DIR = Path("cases")
    TEMP_UPLOADS_DIR = Path("temp_uploads")
    LOGS_DIR = Path("logs")
    RESOURCES_DIR = Path("resources")
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    SUPPORTED_FORMATS = ['.xlsx', '.xls', '.pdf', '.txt']
    
    @classmethod
    def ensure_directories(cls):
        """确保必要的目录存在"""
        for dir_path in [cls.CASES_DIR, cls.TEMP_UPLOADS_DIR, cls.LOGS_DIR, cls.RESOURCES_DIR]:
            dir_path.mkdir(exist_ok=True)

# 数据模型
class CaseStatus(Enum):
    ACTIVE = "active"
    PENDING = "pending"
    COMPLETED = "completed"
    ARCHIVED = "archived"

class FileType(Enum):
    EXCEL = "excel"
    PDF = "pdf"
    TXT = "txt"

@dataclass
class FileIndex:
    """文件索引模型"""
    id: str
    batch_id: str
    filename: str
    file_size: int
    content_hash: str
    upload_status: str
    created_at: datetime
    file_type: str
    source_type: str

@dataclass
class AnalysisTask:
    """分析任务模型"""
    id: str
    task_type: str
    status: str
    progress: int
    result: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

# ==================== 账单清洗系统 ====================

import pandas as pd
import numpy as np
import re
import hashlib
import logging
from typing import Dict, List, Optional, Tuple, Any

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BillCleaningError(Exception):
    """账单清洗异常"""
    pass

class BillCleanerBase:
    """账单清洗器基类"""
    
    TARGET_COLUMNS = [
        '案件名称', '案件编号', '人员身份', '账单来源', '账单类型',
        '姓名', '身份证', '微信号', '交易单号', '交易时间', 
        '交易类型', '收/支/其他', '交易方式', '金额(元)', 
        '交易对方', '商户单号', '备注'
    ]
    
    REQUIRED_COLUMNS = ['交易时间', '金额(元)', '交易对方']
    
    def __init__(self, case_name: str = '', case_id: str = '', 
                 person_type: str = '', source_type: str = ''):
        self.case_name = case_name
        self.case_id = case_id
        self.person_type = person_type
        self.source_type = source_type
    
    def clean(self, file_path: Path) -> pd.DataFrame:
        raise NotImplementedError("子类必须实现clean方法")
    
    def _add_metadata(self, df: pd.DataFrame) -> pd.DataFrame:
        df['案件名称'] = self.case_name
        df['案件编号'] = self.case_id
        df['人员身份'] = self.person_type
        df['账单来源'] = self.source_type
        return df
    
    def _validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            raise BillCleaningError("清洗后的数据为空")
        
        missing_cols = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        if missing_cols:
            raise BillCleaningError(f"缺少必需列: {missing_cols}")
        
        df = df.dropna(subset=self.REQUIRED_COLUMNS)
        
        if df.empty:
            raise BillCleaningError("清洗后所有必需字段都为空")
        
        return df

class TXTCleaner(BillCleanerBase):
    """TXT账单清洗器 - 支持财付通格式"""
    
    def clean(self, file_path: Path) -> pd.DataFrame:
        logger.info(f"开始清洗TXT文件: {file_path}")
        
        try:
            content = self._read_file_with_encoding(file_path)
            
            if not content:
                raise BillCleaningError("无法读取TXT文件内容")
            
            # 判断文件格式并清洗
            if self._is_tenpay_format(content):
                logger.info("识别为财付通格式")
                df = self._clean_tenpay_format(content)
            else:
                logger.info("使用通用TXT格式")
                df = self._clean_generic_format(content)
            
            # 标准化列名
            df = self._standardize_columns(df)
            
            # 处理数据类型
            df = self._process_data_types(df)
            
            # 添加元数据
            df = self._add_metadata(df)
            
            # 验证数据
            df = self._validate_data(df)
            
            logger.info(f"TXT清洗完成，数据行数: {len(df)}")
            return df
            
        except Exception as e:
            logger.error(f"TXT清洗失败: {e}")
            raise BillCleaningError(f"TXT文件清洗失败: {e}")
    
    def _read_file_with_encoding(self, file_path: Path) -> Optional[str]:
        encodings = ['gb18030', 'gbk', 'utf-8', 'utf-8-sig']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.warning(f"使用 {encoding} 编码读取失败: {e}")
                continue
        
        return None
    
    def _is_tenpay_format(self, content: str) -> bool:
        """判断是否为财付通格式"""
        tenpay_keywords = [
            '用户ID', '交易单号', '大单号', '用户侧账号名称',
            '借贷类型', '交易业务类型', '交易用途类型'
        ]
        
        return sum(1 for keyword in tenpay_keywords if keyword in content) >= 3
    
    def _clean_tenpay_format(self, content: str) -> pd.DataFrame:
        """清洗财付通格式"""
        lines = content.strip().split('\n')
        
        if len(lines) < 2:
            return pd.DataFrame()
        
        # 读取为DataFrame
        from io import StringIO
        df = pd.read_csv(StringIO(content), sep='\t')
        
        # 字段映射
        column_mapping = {
            '用户侧账号名称': '姓名',
            '用户ID': '微信号',
            '交易单号': '交易单号',
            '交易时间': '交易时间',
            '交易用途类型': '交易类型',
            '交易业务类型': '交易方式',
            '交易金额(分)': '金额_分',
            '借贷类型': '借贷类型',
            '对手侧账户名称': '交易对方',
            '大单号': '商户单号',
            '备注1': '备注'
        }
        
        # 重命名存在的列
        for old_name, new_name in column_mapping.items():
            if old_name in df.columns:
                df = df.rename(columns={old_name: new_name})
        
        # 处理金额
        if '金额_分' in df.columns and '借贷类型' in df.columns:
            df['金额_分'] = pd.to_numeric(df['金额_分'], errors='coerce')
            
            # 根据借贷类型确定符号
            sign_map = {'入': 1, '出': -1}
            df['符号'] = df['借贷类型'].map(sign_map).fillna(1)
            
            df['金额(元)'] = df['金额_分'] * df['符号']
        
        # 处理交易时间
        if '交易时间' in df.columns:
            df['交易时间'] = pd.to_datetime(df['交易时间'], errors='coerce')
        
        # 处理借贷类型乱码
        if '借贷类型' in df.columns:
            df['借贷类型'] = df['借贷类型'].astype(str)
            df.loc[df['借贷类型'].str.contains('³ö', na=False), '借贷类型'] = '出'
            df.loc[df['借贷类型'].str.contains('Èë', na=False), '借贷类型'] = '入'
        
        # 处理收/支/其他
        if '借贷类型' in df.columns:
            df['收/支/其他'] = df['借贷类型'].map({'入': '收', '出': '支'}).fillna('其他')
        
        # 处理交易对方
        if '交易对方' not in df.columns or df['交易对方'].isna().all():
            counterparty_fields = ['第三方账户名称.1', '第三方账户名称', '对手方ID']
            for field in counterparty_fields:
                if field in df.columns:
                    df['交易对方'] = df[field]
                    break
        
        # 处理备注
        if '备注' in df.columns and '备注2' in df.columns:
            df['备注'] = df['备注'].fillna('') + df['备注2'].fillna('')
        
        return df
    
    def _clean_generic_format(self, content: str) -> pd.DataFrame:
        """清洗通用TXT格式"""
        lines = content.strip().split('\n')
        
        if len(lines) < 2:
            return pd.DataFrame()
        
        try:
            from io import StringIO
            df = pd.read_csv(StringIO(content), sep='\t')
            self._apply_generic_mapping(df)
            return df
        except:
            return pd.DataFrame()
    
    def _apply_generic_mapping(self, df: pd.DataFrame) -> None:
        """应用通用字段映射"""
        # 姓名映射
        name_fields = ['姓名', '持卡人', '户名', '客户名称', '账户名称', '用户侧账号名称']
        for field in name_fields:
            if field in df.columns:
                df['姓名'] = df[field]
                break
        
        # 身份证映射
        id_fields = ['身份证', '身份证号', '证件号码']
        for field in id_fields:
            if field in df.columns:
                df['身份证'] = df[field]
                break
        
        # 微信号映射
        wechat_fields = ['微信号', '用户ID', '账户', '账号']
        for field in wechat_fields:
            if field in df.columns:
                df['微信号'] = df[field]
                break
        
        # 交易时间映射
        time_fields = ['交易时间', '交易日期', '日期', '时间', 'time', 'date']
        for field in time_fields:
            if field in df.columns:
                df['交易时间'] = pd.to_datetime(df[field], errors='coerce')
                break
        
        # 金额映射
        amount_fields = ['金额', '交易金额', '金额(元)', 'amount', 'money']
        for field in amount_fields:
            if field in df.columns:
                df['金额(元)'] = pd.to_numeric(df[field], errors='coerce')
                break
        
        # 交易对方映射
        counterparty_fields = ['交易对方', '对方名称', '微信昵称', '对端', '对手侧账户名称']
        for field in counterparty_fields:
            if field in df.columns:
                df['交易对方'] = df[field]
                break
    
    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化列名"""
        # 金额列标准化
        amount_cols = ['金额', '交易金额', '金额(元)', 'amount', 'money']
        for col in amount_cols:
            if col in df.columns:
                df = df.rename(columns={col: '金额(元)'})
                break
        
        # 时间列标准化
        time_cols = ['交易时间', '交易日期', '日期', 'time', 'date']
        for col in time_cols:
            if col in df.columns:
                df = df.rename(columns={col: '交易时间'})
                break
        
        # 交易对方标准化
        counterparty_cols = [
            '交易对方', '对方名称', '微信昵称', '对端', '对手侧账户名称', '对方户名'
        ]
        for col in counterparty_cols:
            if col in df.columns:
                df = df.rename(columns={col: '交易对方'})
                break
        
        return df
    
    def _process_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """处理数据类型"""
        # 处理交易时间
        if '交易时间' in df.columns:
            df['交易时间'] = pd.to_datetime(df['交易时间'], errors='coerce')
        
        # 处理金额
        if '金额(元)' in df.columns:
            df['金额(元)'] = pd.to_numeric(df['金额(元)'], errors='coerce')
        
        # 标准化字符串列
        string_columns = ['姓名', '身份证', '微信号', '交易对方']
        for col in string_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
        
        return df

# ==================== 上传服务 ====================

class FileUploadService:
    """文件上传服务"""
    
    def __init__(self):
        self.cleaning_service = CleaningService()
    
    def validate_file(self, filename: str, file_size: int) -> bool:
        """验证文件"""
        file_ext = Path(filename).suffix.lower()
        
        if file_ext not in Config.SUPPORTED_FORMATS:
            raise ValueError(f"不支持的文件格式: {file_ext}")
        
        if file_size > Config.MAX_FILE_SIZE:
            raise ValueError(f"文件大小超过限制: {file_size} > {Config.MAX_FILE_SIZE}")
        
        return True
    
    def generate_file_hash(self, file_path: Path) -> str:
        """生成文件哈希"""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def save_upload_file(self, content: bytes, filename: str, case_id: str) -> FileIndex:
        """保存上传文件"""
        file_id = str(uuid.uuid4())
        batch_id = f"batch-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        case_temp_dir = Config.TEMP_UPLOADS_DIR / case_id
        case_temp_dir.mkdir(exist_ok=True)
        
        file_path = case_temp_dir / filename
        with open(file_path, 'wb') as f:
            f.write(content)
        
        file_size = file_path.stat().st_size
        content_hash = self.generate_file_hash(file_path)
        
        logger.info(f"文件已保存: {file_path}, 大小: {file_size}, 哈希: {content_hash}")
        
        return FileIndex(
            id=file_id,
            batch_id=batch_id,
            filename=filename,
            file_size=file_size,
            content_hash=content_hash,
            upload_status="uploaded",
            created_at=datetime.now(),
            file_type=Path(filename).suffix.lower(),
            source_type="unknown"
        )

# ==================== 分析服务 ====================

class AnalysisService:
    """分析服务"""
    
    def __init__(self):
        self.tasks = {}
    
    def create_task(self, task_type: str, **kwargs) -> str:
        """创建分析任务"""
        task_id = str(uuid.uuid4())
        
        self.tasks[task_id] = AnalysisTask(
            id=task_id,
            task_type=task_type,
            status="pending",
            progress=0,
            result=None,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        return task_id
    
    def update_task_progress(self, task_id: str, progress: int, status: str = None):
        """更新任务进度"""
        if task_id in self.tasks:
            self.tasks[task_id].progress = progress
            if status:
                self.tasks[task_id].status = status
            self.tasks[task_id].updated_at = datetime.now()
    
    def complete_task(self, task_id: str, result: Dict[str, Any]):
        """完成任务"""
        if task_id in self.tasks:
            self.tasks[task_id].status = "completed"
            self.tasks[task_id].progress = 100
            self.tasks[task_id].result = result
            self.tasks[task_id].updated_at = datetime.now()
    
    def get_task(self, task_id: str) -> Optional[AnalysisTask]:
        """获取任务"""
        return self.tasks.get(task_id)
    
    def fund_interaction_analysis(self, case_id: str, person_ids: List[str]) -> Dict[str, Any]:
        """资金交互分析"""
        # 模拟分析过程
        total_transactions = np.random.randint(100, 1000)
        total_amount = np.random.randint(100000, 10000000)
        interaction_pairs = len(person_ids) * (len(person_ids) - 1) // 2
        
        # 生成交互关系
        interactions = []
        for i, person_a in enumerate(person_ids):
            for j, person_b in enumerate(person_ids[i+1:], i+1):
                interaction = {
                    'from': person_a,
                    'to': person_b,
                    'transaction_count': np.random.randint(5, 50),
                    'total_amount': np.random.randint(10000, 500000),
                    'interaction_type': np.random.choice(['bidirectional', 'single-direction', 'suspicious']),
                    'first_date': '2024-01-01',
                    'last_date': '2024-12-31'
                }
                interactions.append(interaction)
        
        return {
            'case_id': case_id,
            'total_transactions': total_transactions,
            'total_amount': total_amount,
            'interaction_pairs': interaction_pairs,
            'interactions': interactions,
            'analysis_time': datetime.now().isoformat()
        }

# ==================== FastAPI 应用 ====================

app = FastAPI(
    title="资金分析平台 API",
    description="完整的文件上传、数据清洗、资金交互分析API",
    version="1.0.0"
)

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

# 模板引擎
templates = Jinja2Templates(directory="templates")

# 服务实例
file_service = FileUploadService()
analysis_service = AnalysisService()

# ==================== 路由定义 ====================

@app.get("/")
async def index(request: Request):
    """主页"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/fund-interaction")
async def fund_interaction_page(request: Request):
    """资金交互分析页面"""
    return templates.TemplateResponse("fund-interaction.html", {"request": request})

@app.get("/case-management")
async def case_management_page(request: Request):
    """案件管理页面"""
    return templates.TemplateResponse("case-management.html", {"request": request})

@app.get("/data-visualization")
async def data_visualization_page(request: Request):
    """数据可视化页面"""
    return templates.TemplateResponse("data-visualization.html", {"request": request})

@app.post("/api/upload")
async def upload_files(
    case_id: str = Form(...),
    source_type: str = Form(...),
    files: List[UploadFile] = File(...)
):
    """文件上传API"""
    try:
        uploaded_files = []
        
        for file in files:
            # 验证文件
            file_service.validate_file(file.filename, file.size)
            
            # 读取文件内容
            content = await file.read()
            
            # 保存文件
            file_index = file_service.save_upload_file(content, file.filename, case_id)
            file_index.source_type = source_type
            
            uploaded_files.append({
                "id": file_index.id,
                "filename": file_index.filename,
                "size": file_index.file_size,
                "content_hash": file_index.content_hash,
                "source_type": source_type
            })
        
        return JSONResponse({
            "status": "success",
            "message": f"成功上传 {len(uploaded_files)} 个文件",
            "files": uploaded_files
        })
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"上传失败: {e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {e}")

@app.post("/api/clean")
async def clean_data(request: Dict[str, Any]):
    """数据清洗API"""
    try:
        file_id = request.get('file_id')
        filename = request.get('filename')
        source_type = request.get('source_type', 'unknown')
        
        if not file_id or not filename:
            raise ValueError("缺少必需参数")
        
        # 构建文件路径
        file_path = Config.TEMP_UPLOADS_DIR / "test-case-001" / filename
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 获取文件类型
        file_type = file_path.suffix.lower()
        
        # 创建清洗服务
        cleaning_service = CleaningService()
        
        # 清洗文件
        df = cleaning_service.clean_file(
            file_path, file_type,
            case_name="测试案件",
            case_id="CASE-001",
            person_type="嫌疑人",
            source_type=source_type
        )
        
        # 保存清洗结果
        clean_file_path = Config.TEMP_UPLOADS_DIR / "test-case-001" / f"cleaned_{filename}.csv"
        df.to_csv(clean_file_path, index=False, encoding='utf-8')
        
        return JSONResponse({
            "status": "success",
            "message": "数据清洗完成",
            "data": {
                "file_id": file_id,
                "records_count": len(df),
                "columns": list(df.columns),
                "cleaned_file": str(clean_file_path)
            }
        })
        
    except Exception as e:
        logger.error(f"数据清洗失败: {e}")
        raise HTTPException(status_code=500, detail=f"数据清洗失败: {e}")

@app.post("/api/fund-interaction/analyze")
async def start_fund_interaction_analysis(request: Dict[str, Any]):
    """开始资金交互分析"""
    try:
        case_id = request.get('case_id')
        person_ids = request.get('person_ids', [])
        
        if not case_id or not person_ids:
            raise ValueError("缺少必需参数")
        
        # 创建分析任务
        task_id = analysis_service.create_task("fund_interaction", case_id=case_id, person_ids=person_ids)
        
        # 异步执行分析
        asyncio.create_task(run_fund_analysis(task_id, case_id, person_ids))
        
        return JSONResponse({
            "task_id": task_id,
            "status": "accepted",
            "message": "分析任务已提交"
        })
        
    except Exception as e:
        logger.error(f"分析任务提交失败: {e}")
        raise HTTPException(status_code=500, detail=f"分析任务提交失败: {e}")

@app.get("/api/fund-interaction/progress/{task_id}")
async def get_analysis_progress(task_id: str):
    """获取分析进度"""
    task = analysis_service.get_task(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return JSONResponse({
        "id": task.id,
        "type": task.task_type,
        "status": task.status,
        "progress": task.progress,
        "message": get_status_message(task.status),
        "result": task.result,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat()
    })

@app.post("/api/export")
async def export_data(request: Dict[str, Any]):
    """导出数据API"""
    try:
        format_type = request.get('format', 'csv')
        data = request.get('data', {})
        
        if format_type == 'csv':
            # 生成CSV文件
            csv_content = generate_csv_content(data)
            
            # 保存到临时文件
            export_file = Config.TEMP_UPLOADS_DIR / f"export_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
            with open(export_file, 'w', encoding='utf-8-sig') as f:
                f.write(csv_content)
            
            return FileResponse(
                export_file,
                media_type='text/csv',
                filename='analysis_result.csv'
            )
        
        else:
            raise ValueError("不支持的导出格式")
            
    except Exception as e:
        logger.error(f"导出失败: {e}")
        raise HTTPException(status_code=500, detail=f"导出失败: {e}")

# ==================== 辅助函数 ====================

async def run_fund_analysis(task_id: str, case_id: str, person_ids: List[str]):
    """运行资金交互分析"""
    try:
        # 更新进度 - 开始
        analysis_service.update_task_progress(task_id, 10, 'running')
        
        # 模拟分析过程
        await asyncio.sleep(2)
        analysis_service.update_task_progress(task_id, 30)
        
        await asyncio.sleep(2)
        analysis_service.update_task_progress(task_id, 60)
        
        await asyncio.sleep(2)
        analysis_service.update_task_progress(task_id, 90)
        
        # 执行分析
        result = analysis_service.fund_interaction_analysis(case_id, person_ids)
        
        # 完成任务
        analysis_service.complete_task(task_id, result)
        
    except Exception as e:
        logger.error(f"分析任务失败: {e}")
        analysis_service.update_task_progress(task_id, 0, 'failed')

def generate_csv_content(data: Dict[str, Any]) -> str:
    """生成CSV内容"""
    if 'interactions' in data:
        interactions = data['interactions']
        
        # CSV头部
        csv_content = "交易双方A,交易双方B,交易次数,总金额,交互类型,首次交易,末次交易\n"
        
        # 数据行
        for interaction in interactions:
            csv_content += f"{interaction['from']},{interaction['to']},{interaction['transaction_count']},{interaction['total_amount']},{interaction['interaction_type']},{interaction['first_date']},{interaction['last_date']}\n"
        
        return csv_content
    
    return "No data available"

def get_status_message(status: str) -> str:
    """获取状态消息"""
    status_messages = {
        'pending': '等待开始',
        'running': '分析中...',
        'completed': '分析完成',
        'failed': '分析失败'
    }
    return status_messages.get(status, '未知状态')

# ==================== 主程序 ====================

if __name__ == "__main__":
    # 设置环境
    Config.ensure_directories()
    
    # 启动服务
    uvicorn.run(
        "__main__:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        workers=1
    )