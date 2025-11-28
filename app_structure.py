#!/usr/bin/env python3
"""
资金分析平台 - 应用架构实现框架
基于三层架构：路由层 → 服务层 → 模型层
"""

from pathlib import Path
import sys

# 确保在项目根目录运行
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# ==================== 模型层 (Models) ====================

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any

class CaseStatus(Enum):
    ACTIVE = "active"
    PENDING = "pending"
    COMPLETED = "completed"
    ARCHIVED = "archived"

class FileType(Enum):
    EXCEL = "excel"
    PDF = "pdf"
    TXT = "txt"

class TransactionType(Enum):
    NORMAL = "normal"
    LARGE = "large"
    FREQUENT = "frequent"
    SUSPICIOUS = "suspicious"

@dataclass
class Case:
    """案件领域模型"""
    id: str
    name: str
    description: str
    status: CaseStatus
    created_at: datetime
    updated_at: datetime
    file_count: int = 0

@dataclass
class Batch:
    """批次领域模型"""
    id: str
    case_id: str
    name: str
    file_count: int
    status: str
    created_at: datetime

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

@dataclass
class TransactionRecord:
    """交易记录模型"""
    id: str
    file_id: str
    transaction_date: datetime
    amount: float
    counterparty: str
    transaction_type: TransactionType
    record_hash: str

# ==================== 核心支持 (Core) ====================

import logging
from logging.handlers import RotatingFileHandler

class Config:
    """配置管理"""
    CASES_DIR = Path("cases")
    TEMP_UPLOADS_DIR = Path("temp_uploads")
    LOGS_DIR = Path("logs")
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    SUPPORTED_FORMATS = ['.xlsx', '.xls', '.pdf', '.txt']
    
    @classmethod
    def ensure_directories(cls):
        """确保必要的目录存在"""
        for dir_path in [cls.CASES_DIR, cls.TEMP_UPLOADS_DIR, cls.LOGS_DIR]:
            dir_path.mkdir(exist_ok=True)

class LoggingConfig:
    """日志配置"""
    @staticmethod
    def setup_logging():
        """设置统一的日志配置"""
        Config.LOGS_DIR.mkdir(exist_ok=True)
        
        # 创建日志格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # 文件处理器
        file_handler = RotatingFileHandler(
            Config.LOGS_DIR / "app.log",
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setFormatter(formatter)
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        # 配置根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

class AppError(Exception):
    """应用基础异常类"""
    def __init__(self, message: str, error_code: str = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class FileUploadError(AppError):
    """文件上传异常"""
    pass

class DataProcessingError(AppError):
    """数据处理异常"""
    pass

class ValidationError(AppError):
    """数据验证异常"""
    pass

# ==================== 服务层 (Services) ====================

import hashlib
import uuid
from pathlib import Path
import pandas as pd

# 导入账单清洗系统
from app.bill_cleaners import CleaningService, BillCleaningError

class FileIngestService:
    """文件接收服务"""
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.supported_formats = Config.SUPPORTED_FORMATS
        self.max_file_size = Config.MAX_FILE_SIZE
    
    def validate_file(self, filename: str, file_size: int) -> bool:
        """验证文件格式和大小"""
        file_ext = Path(filename).suffix.lower()
        
        if file_ext not in self.supported_formats:
            raise FileUploadError(f"不支持的文件格式: {file_ext}")
        
        if file_size > self.max_file_size:
            raise FileUploadError(f"文件大小超过限制: {file_size} > {self.max_file_size}")
        
        return True
    
    def generate_file_hash(self, file_path: Path) -> str:
        """生成文件内容哈希"""
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def save_upload_file(self, file_data: bytes, filename: str, case_id: str) -> FileIndex:
        """保存上传文件"""
        file_id = str(uuid.uuid4())
        case_temp_dir = Config.TEMP_UPLOADS_DIR / case_id
        case_temp_dir.mkdir(exist_ok=True)
        
        file_path = case_temp_dir / filename
        with open(file_path, 'wb') as f:
            f.write(file_data)
        
        file_size = file_path.stat().st_size
        content_hash = self.generate_file_hash(file_path)
        
        self.logger.info(f"文件已保存: {file_path}, 大小: {file_size}, 哈希: {content_hash}")
        
        return FileIndex(
            id=file_id,
            batch_id="",  # 将在导入流水线中设置
            filename=filename,
            file_size=file_size,
            content_hash=content_hash,
            upload_status="uploaded",
            created_at=datetime.now()
        )

class CleaningService:
    """数据清洗服务"""
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.cleaners = {
            '.xlsx': ExcelCleaner(),
            '.xls': ExcelCleaner(),
            '.pdf': PDFCleaner(),
            '.txt': TXTCleaner()
        }
    
    def clean_file(self, file_path: Path, file_type: str) -> pd.DataFrame:
        """清洗文件数据"""
        file_ext = file_path.suffix.lower()
        
        if file_ext not in self.cleaners:
            raise DataProcessingError(f"不支持的文件类型: {file_ext}")
        
        cleaner = self.cleaners[file_ext]
        df = cleaner.clean(file_path)
        
        # 标准化数据格式
        df = self.standardize_data(df)
        
        self.logger.info(f"文件清洗完成: {file_path}, 记录数: {len(df)}")
        return df
    
    def standardize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化数据格式"""
        # 统一列名
        column_mapping = {
            '交易日期': 'transaction_date',
            '交易时间': 'transaction_time',
            '交易金额': 'amount',
            '交易对方': 'counterparty',
            '交易类型': 'transaction_type',
            '账户名称': 'account_name'
        }
        
        df = df.rename(columns=column_mapping)
        
        # 数据类型转换
        if 'transaction_date' in df.columns:
            df['transaction_date'] = pd.to_datetime(df['transaction_date'])
        
        if 'amount' in df.columns:
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        
        return df

class ExcelCleaner:
    """Excel文件清洗器"""
    def clean(self, file_path: Path) -> pd.DataFrame:
        """清洗Excel文件"""
        try:
            # 尝试读取Excel文件
            df = pd.read_excel(file_path)
            return df
        except Exception as e:
            raise DataProcessingError(f"Excel文件读取失败: {e}")

class PDFCleaner:
    """PDF文件清洗器"""
    def clean(self, file_path: Path) -> pd.DataFrame:
        """清洗PDF文件"""
        # 这里应该实现PDF解析逻辑
        # 暂时返回空DataFrame
        return pd.DataFrame()

class TXTCleaner:
    """TXT文件清洗器"""
    def clean(self, file_path: Path) -> pd.DataFrame:
        """清洗TXT文件"""
        # 这里应该实现TXT解析逻辑
        # 暂时返回空DataFrame
        return pd.DataFrame()

class CleaningService:
    """数据清洗服务"""
    
    def __init__(self):
        self.cleaning_service = CleaningService()
    
    def clean_file(self, file_path: Path, file_type: str, 
                   case_name: str = '', case_id: str = '',
                   person_type: str = '', source_type: str = '') -> pd.DataFrame:
        """清洗文件"""
        logger.info(f"开始清洗文件: {file_path}, 类型: {file_type}")
        
        try:
            df = self.cleaning_service.clean_file(
                file_path, file_type,
                case_name=case_name,
                case_id=case_id,
                person_type=person_type,
                source_type=source_type
            )
            
            logger.info(f"文件清洗完成: {file_path}, 记录数: {len(df)}")
            return df
            
        except BillCleaningError as e:
            raise DataProcessingError(f"文件清洗失败: {e}")
        except Exception as e:
            logger.error(f"清洗过程出错: {e}")
            raise DataProcessingError(f"文件清洗过程出错: {e}")

class FundInteractionService:
    """资金交互分析服务"""
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.optimizer = FundInteractionOptimizer()
    
    async def analyze_interactions(self, case_id: str, person_ids: List[str]) -> Dict[str, Any]:
        """分析资金交互关系"""
        self.logger.info(f"开始分析资金交互: case_id={case_id}, persons={len(person_ids)}")
        
        # 1. 从数据库获取相关交易数据
        transactions = await self.get_transactions_for_persons(case_id, person_ids)
        
        # 2. 使用优化算法计算交互关系
        interactions = self.optimizer.calculate_interactions(transactions, person_ids)
        
        # 3. 生成分析结果
        result = {
            'case_id': case_id,
            'total_transactions': len(transactions),
            'interactions': interactions,
            'analysis_time': datetime.now().isoformat()
        }
        
        self.logger.info(f"资金交互分析完成: {len(interactions)}个交互关系")
        return result
    
    async def get_transactions_for_persons(self, case_id: str, person_ids: List[str]) -> List[Dict]:
        """获取指定人员的交易数据"""
        # 这里应该实现从数据库查询的逻辑
        # 暂时返回模拟数据
        return []

class FundInteractionOptimizer:
    """资金交互优化器"""
    def calculate_interactions(self, transactions: List[Dict], person_ids: List[str]) -> List[Dict]:
        """计算交互关系"""
        interactions = []
        
        # 这里应该实现22种交互模式的检测逻辑
        # 暂时返回模拟数据
        for i, person_a in enumerate(person_ids):
            for person_b in person_ids[i+1:]:
                interaction = {
                    'from': person_a,
                    'to': person_b,
                    'transaction_count': 10,
                    'total_amount': 100000.0,
                    'interaction_type': 'bidirectional',
                    'first_date': '2024-01-01',
                    'last_date': '2024-12-31'
                }
                interactions.append(interaction)
        
        return interactions

class CacheService:
    """缓存服务"""
    def __init__(self):
        self.cache = {}
        self.max_size = 1000
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        return self.cache.get(key)
    
    def set(self, key: str, value: Any, ttl: int = 3600):
        """设置缓存数据"""
        if len(self.cache) >= self.max_size:
            # LRU淘汰策略
            self._evict_oldest()
        
        self.cache[key] = {
            'value': value,
            'timestamp': datetime.now(),
            'ttl': ttl
        }
    
    def _evict_oldest(self):
        """淘汰最旧的缓存项"""
        if self.cache:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k]['timestamp'])
            del self.cache[oldest_key]

class ProgressService:
    """进度管理服务"""
    def __init__(self):
        self.tasks = {}
    
    def create_task(self, task_id: str, task_type: str) -> Dict[str, Any]:
        """创建新任务"""
        self.tasks[task_id] = {
            'id': task_id,
            'type': task_type,
            'status': 'pending',
            'progress': 0,
            'result': None,
            'created_at': datetime.now()
        }
        return self.tasks[task_id]
    
    def update_progress(self, task_id: str, progress: int, status: str = 'running'):
        """更新任务进度"""
        if task_id in self.tasks:
            self.tasks[task_id]['progress'] = progress
            self.tasks[task_id]['status'] = status
    
    def complete_task(self, task_id: str, result: Any):
        """完成任务"""
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = 'completed'
            self.tasks[task_id]['progress'] = 100
            self.tasks[task_id]['result'] = result
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        return self.tasks.get(task_id)

# ==================== 路由层 (API) ====================

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
import asyncio

app = FastAPI(title="资金分析平台", version="1.0.0")

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

# 模板引擎
templates = Jinja2Templates(directory="templates")

# 全局服务实例
file_service = FileIngestService()
cleaning_service = CleaningService()
fund_service = FundInteractionService()
cache_service = CacheService()
progress_service = ProgressService()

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
    case_id: str,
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
            uploaded_files.append(file_index)
        
        return JSONResponse({
            "status": "success",
            "message": f"成功上传 {len(uploaded_files)} 个文件",
            "files": [{
                "id": f.id,
                "filename": f.filename,
                "size": f.file_size,
                "hash": f.content_hash
            } for f in uploaded_files]
        })
        
    except FileUploadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {e}")

@app.post("/api/fund-interaction/analyze")
async def analyze_fund_interaction(
    case_id: str,
    person_ids: List[str]
):
    """资金交互分析API"""
    try:
        # 创建异步任务
        task_id = str(uuid.uuid4())
        progress_service.create_task(task_id, "fund_interaction")
        
        # 异步执行分析
        asyncio.create_task(
            run_fund_interaction_analysis(task_id, case_id, person_ids)
        )
        
        return JSONResponse({
            "task_id": task_id,
            "status": "accepted",
            "message": "分析任务已提交"
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析任务提交失败: {e}")

@app.get("/api/fund-interaction/progress/{task_id}")
async def get_analysis_progress(task_id: str):
    """获取分析进度API"""
    task = progress_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return JSONResponse(task)

async def run_fund_interaction_analysis(task_id: str, case_id: str, person_ids: List[str]):
    """运行资金交互分析"""
    try:
        # 更新进度
        progress_service.update_progress(task_id, 10)
        
        # 模拟分析过程
        await asyncio.sleep(2)
        progress_service.update_progress(task_id, 30)
        
        await asyncio.sleep(2)
        progress_service.update_progress(task_id, 60)
        
        await asyncio.sleep(2)
        progress_service.update_progress(task_id, 90)
        
        # 执行分析
        result = await fund_service.analyze_interactions(case_id, person_ids)
        
        # 完成任务
        progress_service.complete_task(task_id, result)
        
    except Exception as e:
        progress_service.update_progress(task_id, 0, "failed")
        logging.error(f"分析任务失败: {e}")

# ==================== 应用初始化 ====================

def create_app():
    """创建FastAPI应用"""
    # 确保目录存在
    Config.ensure_directories()
    
    # 设置日志
    LoggingConfig.setup_logging()
    
    # 创建FastAPI应用
    app = FastAPI(
        title="资金分析平台",
        description="专业的金融数据分析解决方案",
        version="1.0.0"
    )
    
    return app

if __name__ == "__main__":
    import uvicorn
    
    # 创建应用
    application = create_app()
    
    # 启动服务
    uvicorn.run(
        "__main__:application",
        host="0.0.0.0",
        port=8000,
        reload=True,
        workers=1
    )