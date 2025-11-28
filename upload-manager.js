/**
 * UploadManager - 完整的文件上传、清洗、分析流程管理器
 * 实现从文件上传到最终分析结果的端到端处理
 */
class UploadManager {
    constructor() {
        this.uploadEndpoint = '/api/upload';
        this.cleanEndpoint = '/api/clean';
        this.analysisEndpoint = '/api/analyze';
        this.progressEndpoint = '/api/progress';
        this.currentTaskId = null;
        this.progressInterval = null;
    }

    /**
     * 初始化上传管理器
     */
    init() {
        this.setupEventListeners();
        this.initializeUI();
    }

    /**
     * 设置事件监听器
     */
    setupEventListeners() {
        // 文件上传事件
        const fileInput = document.getElementById('fileInput');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => this.handleFileSelect(e));
        }

        // 拖拽上传事件
        const dropZone = document.getElementById('dropZone');
        if (dropZone) {
            dropZone.addEventListener('dragover', (e) => this.handleDragOver(e));
            dropZone.addEventListener('drop', (e) => this.handleDrop(e));
            dropZone.addEventListener('dragleave', (e) => this.handleDragLeave(e));
        }

        // 上传按钮事件
        const uploadBtn = document.getElementById('uploadBtn');
        if (uploadBtn) {
            uploadBtn.addEventListener('click', () => this.startUploadProcess());
        }

        // 分析类型选择事件
        const analysisType = document.getElementById('analysisType');
        if (analysisType) {
            analysisType.addEventListener('change', (e) => this.updateAnalysisOptions(e.target.value));
        }
    }

    /**
     * 初始化UI组件
     */
    initializeUI() {
        // 初始化进度条
        this.updateProgress(0, '准备就绪');
        
        // 初始化分析类型选项
        this.populateAnalysisTypes();
        
        // 隐藏进度和结果区域
        this.hideProgressArea();
        this.hideResultsArea();
    }

    /**
     * 处理文件选择
     */
    handleFileSelect(event) {
        const files = Array.from(event.target.files);
        this.displaySelectedFiles(files);
    }

    /**
     * 处理拖拽悬停
     */
    handleDragOver(event) {
        event.preventDefault();
        event.currentTarget.classList.add('drag-over');
    }

    /**
     * 处理拖拽离开
     */
    handleDragLeave(event) {
        event.currentTarget.classList.remove('drag-over');
    }

    /**
     * 处理文件拖拽
     */
    handleDrop(event) {
        event.preventDefault();
        event.currentTarget.classList.remove('drag-over');
        
        const files = Array.from(event.dataTransfer.files);
        this.displaySelectedFiles(files);
        
        // 更新文件输入框
        const fileInput = document.getElementById('fileInput');
        if (fileInput) {
            fileInput.files = event.dataTransfer.files;
        }
    }

    /**
     * 显示选中的文件
     */
    displaySelectedFiles(files) {
        const fileList = document.getElementById('fileList');
        if (!fileList) return;

        fileList.innerHTML = '';
        
        files.forEach((file, index) => {
            const fileItem = this.createFileItem(file, index);
            fileList.appendChild(fileItem);
        });

        // 显示文件列表区域
        const fileListArea = document.getElementById('fileListArea');
        if (fileListArea) {
            fileListArea.style.display = 'block';
        }

        // 启用上传按钮
        const uploadBtn = document.getElementById('uploadBtn');
        if (uploadBtn) {
            uploadBtn.disabled = false;
        }
    }

    /**
     * 创建文件项显示
     */
    createFileItem(file, index) {
        const item = document.createElement('div');
        item.className = 'file-item flex items-center justify-between p-3 bg-gray-50 rounded-lg mb-2';
        
        const fileIcon = this.getFileIcon(file.name);
        const fileSize = this.formatFileSize(file.size);
        
        item.innerHTML = `
            <div class="flex items-center space-x-3">
                <div class="file-icon text-2xl">${fileIcon}</div>
                <div>
                    <div class="file-name font-medium text-gray-900">${file.name}</div>
                    <div class="file-size text-sm text-gray-500">${fileSize}</div>
                </div>
            </div>
            <div class="flex items-center space-x-2">
                <span class="file-status text-xs px-2 py-1 bg-blue-100 text-blue-800 rounded-full">待上传</span>
                <button class="remove-file text-red-500 hover:text-red-700" data-index="${index}">
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                    </svg>
                </button>
            </div>
        `;

        // 添加删除文件事件
        const removeBtn = item.querySelector('.remove-file');
        removeBtn.addEventListener('click', () => this.removeFile(index));

        return item;
    }

    /**
     * 获取文件图标
     */
    getFileIcon(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        const iconMap = {
            'xlsx': '📊',
            'xls': '📊',
            'csv': '📄',
            'txt': '📄',
            'pdf': '📑',
            'json': '🔧',
            'xml': '🔧'
        };
        return iconMap[ext] || '📁';
    }

    /**
     * 格式化文件大小
     */
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    /**
     * 移除文件
     */
    removeFile(index) {
        const fileInput = document.getElementById('fileInput');
        if (!fileInput) return;

        const dt = new DataTransfer();
        const files = Array.from(fileInput.files);
        
        files.forEach((file, i) => {
            if (i !== index) {
                dt.items.add(file);
            }
        });

        fileInput.files = dt.files;
        this.displaySelectedFiles(Array.from(fileInput.files));
    }

    /**
     * 开始上传流程
     */
    async startUploadProcess() {
        const fileInput = document.getElementById('fileInput');
        const analysisType = document.getElementById('analysisType');
        
        if (!fileInput || fileInput.files.length === 0) {
            this.showNotification('请选择要上传的文件', 'error');
            return;
        }

        const selectedAnalysisType = analysisType ? analysisType.value : 'fund_flow';
        
        // 显示进度区域
        this.showProgressArea();
        
        // 第一步：上传文件
        this.updateProgress(10, '正在上传文件...');
        const uploadResult = await this.uploadFiles(fileInput.files);
        
        if (!uploadResult.success) {
            this.showNotification('文件上传失败: ' + uploadResult.message, 'error');
            this.updateProgress(0, '上传失败');
            return;
        }

        // 第二步：清洗数据
        this.updateProgress(40, '正在清洗数据...');
        const cleanResult = await this.cleanData(uploadResult.file_ids, selectedAnalysisType);
        
        if (!cleanResult.success) {
            this.showNotification('数据清洗失败: ' + cleanResult.message, 'error');
            this.updateProgress(0, '清洗失败');
            return;
        }

        // 第三步：分析数据
        this.updateProgress(70, '正在分析数据...');
        const analysisResult = await this.analyzeData(cleanResult.cleaned_data_id, selectedAnalysisType);
        
        if (!analysisResult.success) {
            this.showNotification('数据分析失败: ' + analysisResult.message, 'error');
            this.updateProgress(0, '分析失败');
            return;
        }

        // 完成
        this.updateProgress(100, '分析完成！');
        this.displayResults(analysisResult);
        this.showNotification('数据处理完成！', 'success');
    }

    /**
     * 上传文件
     */
    async uploadFiles(files) {
        const formData = new FormData();
        Array.from(files).forEach(file => {
            formData.append('files', file);
        });

        try {
            const response = await fetch(this.uploadEndpoint, {
                method: 'POST',
                body: formData
            });

            const result = await response.json();
            return result;
        } catch (error) {
            console.error('Upload error:', error);
            return { success: false, message: error.message };
        }
    }

    /**
     * 清洗数据
     */
    async cleanData(fileIds, analysisType) {
        const payload = {
            file_ids: fileIds,
            analysis_type: analysisType
        };

        try {
            const response = await fetch(this.cleanEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            const result = await response.json();
            
            if (result.task_id) {
                this.currentTaskId = result.task_id;
                return await this.waitForTaskCompletion(result.task_id);
            }
            
            return result;
        } catch (error) {
            console.error('Clean error:', error);
            return { success: false, message: error.message };
        }
    }

    /**
     * 分析数据
     */
    async analyzeData(cleanedDataId, analysisType) {
        const payload = {
            cleaned_data_id: cleanedDataId,
            analysis_type: analysisType
        };

        try {
            const response = await fetch(this.analysisEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            const result = await response.json();
            
            if (result.task_id) {
                return await this.waitForTaskCompletion(result.task_id);
            }
            
            return result;
        } catch (error) {
            console.error('Analysis error:', error);
            return { success: false, message: error.message };
        }
    }

    /**
     * 等待异步任务完成
     */
    async waitForTaskCompletion(taskId) {
        return new Promise((resolve) => {
            const checkProgress = async () => {
                try {
                    const response = await fetch(`${this.progressEndpoint}?task_id=${taskId}`);
                    const result = await response.json();
                    
                    if (result.status === 'completed') {
                        clearInterval(this.progressInterval);
                        resolve({ success: true, ...result.result });
                    } else if (result.status === 'failed') {
                        clearInterval(this.progressInterval);
                        resolve({ success: false, message: result.error });
                    } else {
                        // 更新进度显示
                        if (result.progress) {
                            this.updateProgress(result.progress, result.message || '处理中...');
                        }
                    }
                } catch (error) {
                    clearInterval(this.progressInterval);
                    resolve({ success: false, message: error.message });
                }
            };

            // 每2秒检查一次进度
            this.progressInterval = setInterval(checkProgress, 2000);
            checkProgress(); // 立即检查一次
        });
    }

    /**
     * 更新进度显示
     */
    updateProgress(percentage, message) {
        const progressBar = document.getElementById('progressBar');
        const progressText = document.getElementById('progressText');
        const progressPercentage = document.getElementById('progressPercentage');

        if (progressBar) {
            progressBar.style.width = percentage + '%';
        }
        if (progressText) {
            progressText.textContent = message;
        }
        if (progressPercentage) {
            progressPercentage.textContent = percentage + '%';
        }
    }

    /**
     * 显示进度区域
     */
    showProgressArea() {
        const progressArea = document.getElementById('progressArea');
        if (progressArea) {
            progressArea.style.display = 'block';
            progressArea.scrollIntoView({ behavior: 'smooth' });
        }
    }

    /**
     * 隐藏进度区域
     */
    hideProgressArea() {
        const progressArea = document.getElementById('progressArea');
        if (progressArea) {
            progressArea.style.display = 'none';
        }
    }

    /**
     * 显示结果区域
     */
    showResultsArea() {
        const resultsArea = document.getElementById('resultsArea');
        if (resultsArea) {
            resultsArea.style.display = 'block';
            resultsArea.scrollIntoView({ behavior: 'smooth' });
        }
    }

    /**
     * 隐藏结果区域
     */
    hideResultsArea() {
        const resultsArea = document.getElementById('resultsArea');
        if (resultsArea) {
            resultsArea.style.display = 'none';
        }
    }

    /**
     * 显示分析结果
     */
    displayResults(result) {
        this.showResultsArea();
        
        // 更新结果摘要
        this.updateResultsSummary(result);
        
        // 显示数据表格
        this.displayDataTable(result.data);
        
        // 显示可视化图表
        this.displayVisualizations(result.visualizations);
        
        // 显示统计信息
        this.displayStatistics(result.statistics);
    }

    /**
     * 更新结果摘要
     */
    updateResultsSummary(result) {
        const summaryContainer = document.getElementById('resultsSummary');
        if (!summaryContainer) return;

        summaryContainer.innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div class="bg-white p-4 rounded-lg shadow">
                    <div class="text-2xl font-bold text-blue-600">${result.total_records || 0}</div>
                    <div class="text-sm text-gray-600">总记录数</div>
                </div>
                <div class="bg-white p-4 rounded-lg shadow">
                    <div class="text-2xl font-bold text-green-600">${result.processed_records || 0}</div>
                    <div class="text-sm text-gray-600">已处理记录</div>
                </div>
                <div class="bg-white p-4 rounded-lg shadow">
                    <div class="text-2xl font-bold text-purple-600">${result.analysis_type || '未知'}</div>
                    <div class="text-sm text-gray-600">分析类型</div>
                </div>
            </div>
        `;
    }

    /**
     * 显示数据表格
     */
    displayDataTable(data) {
        const tableContainer = document.getElementById('dataTableContainer');
        if (!tableContainer || !data || data.length === 0) return;

        const table = this.createDataTable(data);
        tableContainer.innerHTML = '';
        tableContainer.appendChild(table);
    }

    /**
     * 创建数据表格
     */
    createDataTable(data) {
        const table = document.createElement('table');
        table.className = 'min-w-full divide-y divide-gray-200';

        // 创建表头
        const thead = document.createElement('thead');
        thead.className = 'bg-gray-50';
        
        const headerRow = document.createElement('tr');
        const headers = Object.keys(data[0]);
        
        headers.forEach(header => {
            const th = document.createElement('th');
            th.className = 'px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider';
            th.textContent = header;
            headerRow.appendChild(th);
        });
        
        thead.appendChild(headerRow);
        table.appendChild(thead);

        // 创建表体
        const tbody = document.createElement('tbody');
        tbody.className = 'bg-white divide-y divide-gray-200';
        
        data.forEach(row => {
            const tr = document.createElement('tr');
            headers.forEach(header => {
                const td = document.createElement('td');
                td.className = 'px-6 py-4 whitespace-nowrap text-sm text-gray-900';
                td.textContent = row[header] || '';
                tr.appendChild(td);
            });
            tbody.appendChild(tr);
        });
        
        table.appendChild(tbody);
        return table;
    }

    /**
     * 显示可视化图表
     */
    displayVisualizations(visualizations) {
        const vizContainer = document.getElementById('visualizationContainer');
        if (!vizContainer || !visualizations) return;

        // 清空容器
        vizContainer.innerHTML = '';

        // 为每个图表创建容器
        visualizations.forEach((viz, index) => {
            const chartContainer = document.createElement('div');
            chartContainer.className = 'bg-white p-4 rounded-lg shadow mb-4';
            chartContainer.innerHTML = `
                <h4 class="text-lg font-semibold mb-4">${viz.title}</h4>
                <div id="chart-${index}" style="height: 400px;"></div>
            `;
            vizContainer.appendChild(chartContainer);

            // 渲染图表
            this.renderChart(`chart-${index}`, viz);
        });
    }

    /**
     * 渲染图表
     */
    renderChart(containerId, chartData) {
        const container = document.getElementById(containerId);
        if (!container) return;

        // 使用ECharts渲染图表
        const chart = echarts.init(container);
        chart.setOption(chartData);
    }

    /**
     * 显示统计信息
     */
    displayStatistics(statistics) {
        const statsContainer = document.getElementById('statisticsContainer');
        if (!statsContainer || !statistics) return;

        let statsHTML = '<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">';
        
        Object.entries(statistics).forEach(([key, value]) => {
            statsHTML += `
                <div class="bg-white p-4 rounded-lg shadow">
                    <div class="text-sm text-gray-600 mb-1">${this.formatStatKey(key)}</div>
                    <div class="text-xl font-bold text-gray-900">${this.formatStatValue(value)}</div>
                </div>
            `;
        });
        
        statsHTML += '</div>';
        statsContainer.innerHTML = statsHTML;
    }

    /**
     * 格式化统计键名
     */
    formatStatKey(key) {
        return key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }

    /**
     * 格式化统计值
     */
    formatStatValue(value) {
        if (typeof value === 'number') {
            return value.toLocaleString();
        }
        return value;
    }

    /**
     * 填充分析类型选项
     */
    populateAnalysisTypes() {
        const analysisType = document.getElementById('analysisType');
        if (!analysisType) return;

        const types = [
            { value: 'fund_flow', text: '资金流向分析' },
            { value: 'transaction_pattern', text: '交易模式分析' },
            { value: 'risk_assessment', text: '风险评估' },
            { value: 'account_correlation', text: '账户关联分析' },
            { value: 'anomaly_detection', text: '异常检测' }
        ];

        types.forEach(type => {
            const option = document.createElement('option');
            option.value = type.value;
            option.textContent = type.text;
            analysisType.appendChild(option);
        });
    }

    /**
     * 更新分析选项
     */
    updateAnalysisOptions(analysisType) {
        const optionsContainer = document.getElementById('analysisOptions');
        if (!optionsContainer) return;

        // 根据不同的分析类型显示不同的选项
        let optionsHTML = '';
        
        switch (analysisType) {
            case 'fund_flow':
                optionsHTML = `
                    <div class="space-y-4">
                        <div>
                            <label class="block text-sm font-medium text-gray-700 mb-2">时间范围</label>
                            <select class="w-full border border-gray-300 rounded-md px-3 py-2">
                                <option value="all">全部时间</option>
                                <option value="month">最近一个月</option>
                                <option value="quarter">最近三个月</option>
                                <option value="year">最近一年</option>
                            </select>
                        </div>
                        <div>
                            <label class="block text-sm font-medium text-gray-700 mb-2">最小金额阈值</label>
                            <input type="number" class="w-full border border-gray-300 rounded-md px-3 py-2" placeholder="1000" value="1000">
                        </div>
                    </div>
                `;
                break;
            case 'risk_assessment':
                optionsHTML = `
                    <div class="space-y-4">
                        <div>
                            <label class="block text-sm font-medium text-gray-700 mb-2">风险等级</label>
                            <select class="w-full border border-gray-300 rounded-md px-3 py-2">
                                <option value="high">高风险</option>
                                <option value="medium">中风险</option>
                                <option value="low">低风险</option>
                                <option value="all">全部</option>
                            </select>
                        </div>
                        <div>
                            <label class="flex items-center">
                                <input type="checkbox" class="mr-2">
                                <span class="text-sm text-gray-700">启用机器学习检测</span>
                            </label>
                        </div>
                    </div>
                `;
                break;
            default:
                optionsHTML = '<div class="text-gray-500">该分析类型暂无特殊配置选项</div>';
        }
        
        optionsContainer.innerHTML = optionsHTML;
    }

    /**
     * 显示通知
     */
    showNotification(message, type = 'info') {
        // 创建通知元素
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 ${
            type === 'success' ? 'bg-green-500 text-white' :
            type === 'error' ? 'bg-red-500 text-white' :
            type === 'warning' ? 'bg-yellow-500 text-white' :
            'bg-blue-500 text-white'
        }`;
        notification.textContent = message;

        document.body.appendChild(notification);

        // 3秒后自动移除
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 3000);

        // 点击移除
        notification.addEventListener('click', () => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        });
    }
}

// 全局初始化函数
function initializeUploadManager() {
    window.uploadManager = new UploadManager();
    window.uploadManager.init();
}

// 页面加载完成后初始化
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeUploadManager);
} else {
    initializeUploadManager();
}