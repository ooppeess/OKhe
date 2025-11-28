/**
 * 上传管理器 - 处理文件上传、清洗和分析的完整流程
 */

class UploadManager {
    constructor() {
        this.uploadZone = document.getElementById('upload-zone');
        this.fileInput = document.getElementById('file-input');
        this.uploadProgress = document.getElementById('upload-progress');
        this.fileList = document.getElementById('file-list');
        this.progressService = new ProgressManager();
        
        this.initEventListeners();
        this.uploadedFiles = [];
    }
    
    initEventListeners() {
        // 拖拽事件
        this.uploadZone.addEventListener('dragover', this.handleDragOver.bind(this));
        this.uploadZone.addEventListener('dragleave', this.handleDragLeave.bind(this));
        this.uploadZone.addEventListener('drop', this.handleDrop.bind(this));
        
        // 文件选择事件
        this.fileInput.addEventListener('change', this.handleFileSelect.bind(this));
        
        // 选择文件按钮
        const selectFilesBtn = document.getElementById('select-files');
        if (selectFilesBtn) {
            selectFilesBtn.addEventListener('click', () => {
                this.fileInput.click();
            });
        }
    }
    
    handleDragOver(e) {
        e.preventDefault();
        this.uploadZone.classList.add('dragover');
    }
    
    handleDragLeave(e) {
        e.preventDefault();
        this.uploadZone.classList.remove('dragover');
    }
    
    handleDrop(e) {
        e.preventDefault();
        this.uploadZone.classList.remove('dragover');
        
        const files = Array.from(e.dataTransfer.files);
        this.processFiles(files);
    }
    
    handleFileSelect(e) {
        const files = Array.from(e.target.files);
        this.processFiles(files);
    }
    
    processFiles(files) {
        // 验证文件格式
        const validFiles = files.filter(file => {
            const ext = file.name.split('.').pop().toLowerCase();
            return ['xlsx', 'xls', 'pdf', 'txt'].includes(ext);
        });
        
        if (validFiles.length === 0) {
            this.showMessage('请选择有效的账单文件（Excel、PDF、TXT）', 'error');
            return;
        }
        
        if (validFiles.length !== files.length) {
            this.showMessage(`${files.length - validFiles.length} 个文件格式不支持，已过滤`, 'warning');
        }
        
        // 显示上传进度区域
        this.uploadProgress.classList.remove('hidden');
        
        // 处理每个文件
        validFiles.forEach((file, index) => {
            setTimeout(() => {
                this.uploadFile(file);
            }, index * 100); // 错开上传时间
        });
    }
    
    async uploadFile(file) {
        const fileId = this.generateFileId();
        const fileItem = this.createFileItem(file, fileId);
        this.fileList.appendChild(fileItem);
        
        try {
            // 创建FormData
            const formData = new FormData();
            formData.append('files', file);
            formData.append('case_id', 'test-case-001'); // 测试用例ID
            formData.append('source_type', this.detectSourceType(file));
            
            // 上传文件
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error(`上传失败: ${response.status}`);
            }
            
            const result = await response.json();
            
            if (result.status === 'success') {
                this.updateFileStatus(fileId, 'completed', '上传成功');
                this.uploadedFiles.push({
                    fileId: fileId,
                    fileInfo: result.files[0],
                    originalFile: file
                });
                
                // 自动开始清洗和分析
                await this.startCleaningAndAnalysis(result.files[0]);
            } else {
                throw new Error(result.message || '上传失败');
            }
            
        } catch (error) {
            this.updateFileStatus(fileId, 'error', error.message);
            console.error('文件上传失败:', error);
        }
    }
    
    async startCleaningAndAnalysis(fileInfo) {
        try {
            // 开始数据清洗
            this.updateFileStatus(fileInfo.id, 'cleaning', '正在清洗数据...');
            
            const cleanResponse = await fetch('/api/clean', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    file_id: fileInfo.id,
                    content_hash: fileInfo.content_hash,
                    filename: fileInfo.filename
                })
            });
            
            if (!cleanResponse.ok) {
                throw new Error(`清洗失败: ${cleanResponse.status}`);
            }
            
            const cleanResult = await cleanResponse.json();
            
            if (cleanResult.status === 'success') {
                this.updateFileStatus(fileInfo.id, 'analyzing', '正在分析数据...');
                
                // 开始资金交互分析
                await this.startFundAnalysis(cleanResult.data);
                
                this.updateFileStatus(fileInfo.id, 'completed', '分析完成');
            } else {
                throw new Error(cleanResult.message || '数据清洗失败');
            }
            
        } catch (error) {
            this.updateFileStatus(fileInfo.id, 'error', `清洗分析失败: ${error.message}`);
            console.error('清洗分析失败:', error);
        }
    }
    
    async startFundAnalysis(cleanedData) {
        try {
            // 提交资金交互分析任务
            const analysisResponse = await fetch('/api/fund-interaction/analyze', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    case_id: 'test-case-001',
                    person_ids: ['person-001', 'person-002'] // 测试人员
                })
            });
            
            if (!analysisResponse.ok) {
                throw new Error(`分析任务提交失败: ${analysisResponse.status}`);
            }
            
            const analysisResult = await analysisResponse.json();
            
            if (analysisResult.task_id) {
                // 开始轮询分析进度
                await this.pollAnalysisProgress(analysisResult.task_id);
            }
            
        } catch (error) {
            console.error('资金交互分析失败:', error);
            throw error;
        }
    }
    
    async pollAnalysisProgress(taskId) {
        const maxRetries = 60; // 最多轮询60次（5分钟）
        let retries = 0;
        
        while (retries < maxRetries) {
            try {
                const progressResponse = await fetch(`/api/fund-interaction/progress/${taskId}`);
                
                if (!progressResponse.ok) {
                    throw new Error(`获取进度失败: ${progressResponse.status}`);
                }
                
                const progress = await progressResponse.json();
                
                // 更新进度显示
                this.updateAnalysisProgress(progress);
                
                if (progress.status === 'completed') {
                    // 分析完成，显示结果
                    this.displayAnalysisResults(progress.result);
                    break;
                } else if (progress.status === 'failed') {
                    throw new Error('分析任务失败');
                }
                
                await new Promise(resolve => setTimeout(resolve, 5000)); // 5秒轮询一次
                retries++;
                
            } catch (error) {
                console.error('轮询进度失败:', error);
                break;
            }
        }
        
        if (retries >= maxRetries) {
            throw new Error('分析任务超时');
        }
    }
    
    createFileItem(file, fileId) {
        const fileItem = document.createElement('div');
        fileItem.className = 'flex items-center justify-between p-3 bg-gray-800 bg-opacity-50 rounded-lg mb-2';
        fileItem.id = `file-${fileId}`;
        
        const fileSize = this.formatFileSize(file.size);
        const fileIcon = this.getFileIcon(file.name);
        
        fileItem.innerHTML = `
            <div class="flex items-center space-x-3">
                <div class="w-8 h-8 bg-cyan-600 bg-opacity-30 rounded-lg flex items-center justify-center">
                    ${fileIcon}
                </div>
                <div>
                    <div class="text-sm font-medium text-white">${file.name}</div>
                    <div class="text-xs text-gray-400">${fileSize}</div>
                </div>
            </div>
            <div class="flex items-center space-x-2">
                <div class="w-24 bg-gray-700 rounded-full h-2">
                    <div class="progress-bar bg-cyan-400 h-2 rounded-full transition-all duration-300" style="width: 0%"></div>
                </div>
                <span class="status-text text-xs text-gray-400">等待上传</span>
                <button class="cancel-btn text-red-400 hover:text-red-300 text-xs" onclick="uploadManager.cancelUpload('${fileId}')">取消</button>
            </div>
        `;
        
        return fileItem;
    }
    
    updateFileStatus(fileId, status, message) {
        const fileItem = document.getElementById(`file-${fileId}`);
        if (!fileItem) return;
        
        const statusText = fileItem.querySelector('.status-text');
        const progressBar = fileItem.querySelector('.progress-bar');
        
        statusText.textContent = message;
        
        switch (status) {
            case 'uploading':
                progressBar.style.width = '50%';
                statusText.className = 'status-text text-xs text-blue-400';
                break;
            case 'cleaning':
                progressBar.style.width = '70%';
                statusText.className = 'status-text text-xs text-yellow-400';
                break;
            case 'analyzing':
                progressBar.style.width = '90%';
                statusText.className = 'status-text text-xs text-purple-400';
                break;
            case 'completed':
                progressBar.style.width = '100%';
                statusText.className = 'status-text text-xs text-green-400';
                fileItem.classList.add('bg-green-600', 'bg-opacity-20');
                break;
            case 'error':
                progressBar.style.width = '0%';
                statusText.className = 'status-text text-xs text-red-400';
                fileItem.classList.add('bg-red-600', 'bg-opacity-20');
                break;
        }
    }
    
    updateAnalysisProgress(progress) {
        // 更新分析进度显示
        const progressBar = document.getElementById('progress-bar');
        const progressText = document.getElementById('progress-text');
        const statusElement = document.getElementById('analysis-status');
        
        if (progressBar && progressText && statusElement) {
            progressBar.style.width = `${progress.progress || 0}%`;
            progressText.textContent = `${progress.progress || 0}%`;
            
            // 更新状态指示器
            const indicator = statusElement.querySelector('.status-indicator');
            indicator.className = `status-indicator status-${progress.status}`;
            statusElement.lastChild.textContent = progress.message || '分析中...';
        }
    }
    
    displayAnalysisResults(results) {
        // 显示分析结果
        console.log('分析结果:', results);
        
        // 更新统计数据
        if (results.total_transactions) {
            document.getElementById('total-transactions').textContent = results.total_transactions.toLocaleString();
        }
        if (results.total_amount) {
            document.getElementById('total-amount').textContent = `¥${(results.total_amount / 10000).toFixed(2)}万`;
        }
        if (results.interaction_pairs) {
            document.getElementById('interaction-pairs').textContent = results.interaction_pairs;
        }
        
        // 填充结果表格
        if (results.interactions) {
            this.populateResultsTable(results.interactions);
        }
        
        // 更新网络图
        if (results.interactions) {
            this.updateNetworkGraph(results.interactions);
        }
        
        this.showMessage('资金交互分析完成！', 'success');
    }
    
    populateResultsTable(interactions) {
        const tbody = document.getElementById('results-table-body');
        if (!tbody) return;
        
        tbody.innerHTML = '';
        
        interactions.forEach((interaction, index) => {
            const row = document.createElement('tr');
            row.className = index % 2 === 0 ? 'bg-gray-800 bg-opacity-30' : 'bg-gray-700 bg-opacity-30';
            
            row.innerHTML = `
                <td class="px-4 py-3">${interaction.from} ↔ ${interaction.to}</td>
                <td class="px-4 py-3">${interaction.transaction_count}</td>
                <td class="px-4 py-3">¥${interaction.total_amount.toLocaleString()}</td>
                <td class="px-4 py-3">
                    <span class="px-2 py-1 rounded text-xs ${this.getTypeColor(interaction.interaction_type)}">
                        ${interaction.interaction_type}
                    </span>
                </td>
                <td class="px-4 py-3">${interaction.first_date}</td>
                <td class="px-4 py-3">${interaction.last_date}</td>
                <td class="px-4 py-3">
                    <button onclick="showTransactionDetails('${interaction.from}', '${interaction.to}')" 
                            class="text-cyan-400 hover:text-cyan-300 text-xs">
                        查看详情
                    </button>
                </td>
            `;
            
            tbody.appendChild(row);
        });
    }
    
    updateNetworkGraph(interactions) {
        // 这里应该调用网络图更新函数
        console.log('更新网络图:', interactions);
    }
    
    // 工具函数
    generateFileId() {
        return 'file-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    getFileIcon(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        const icons = {
            'xlsx': '<svg class="w-4 h-4 text-green-400" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M3 4a1 1 0 011-1h12a1 1 0 011 1v2a1 1 0 01-1 1H4a1 1 0 01-1-1V4zm0 4a1 1 0 011-1h12a1 1 0 011 1v6a1 1 0 01-1 1H4a1 1 0 01-1-1V8zm8 2a1 1 0 100 2h2a1 1 0 100-2h-2z" clip-rule="evenodd"></path></svg>',
            'xls': '<svg class="w-4 h-4 text-green-400" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M3 4a1 1 0 011-1h12a1 1 0 011 1v2a1 1 0 01-1 1H4a1 1 0 01-1-1V4zm0 4a1 1 0 011-1h12a1 1 0 011 1v6a1 1 0 01-1 1H4a1 1 0 01-1-1V8zm8 2a1 1 0 100 2h2a1 1 0 100-2h-2z" clip-rule="evenodd"></path></svg>',
            'pdf': '<svg class="w-4 h-4 text-red-400" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clip-rule="evenodd"></path></svg>',
            'txt': '<svg class="w-4 h-4 text-gray-400" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clip-rule="evenodd"></path></svg>'
        };
        
        return icons[ext] || icons['txt'];
    }
    
    detectSourceType(file) {
        const filename = file.name.toLowerCase();
        
        if (filename.includes('wechat') || filename.includes('微信')) {
            return 'wechat';
        } else if (filename.includes('alipay') || filename.includes('支付宝')) {
            return 'alipay';
        } else if (filename.includes('bank') || filename.includes('银行')) {
            return 'bank';
        } else if (filename.includes('tenpay') || filename.includes('财付通')) {
            return 'tenpay';
        }
        
        return 'unknown';
    }
    
    getTypeColor(type) {
        switch (type) {
            case 'bidirectional': return 'bg-green-600 bg-opacity-30 text-green-400';
            case 'single-direction': return 'bg-blue-600 bg-opacity-30 text-blue-400';
            case 'suspicious': return 'bg-red-600 bg-opacity-30 text-red-400';
            default: return 'bg-gray-600 bg-opacity-30 text-gray-400';
        }
    }
    
    showMessage(message, type = 'info') {
        // 创建消息提示
        const messageEl = document.createElement('div');
        messageEl.className = `fixed top-20 right-4 z-50 p-4 rounded-lg shadow-lg transition-all duration-300 ${
            type === 'success' ? 'bg-green-600' :
            type === 'error' ? 'bg-red-600' :
            type === 'warning' ? 'bg-yellow-600' :
            'bg-blue-600'
        } text-white`;
        messageEl.textContent = message;
        
        document.body.appendChild(messageEl);
        
        // 3秒后自动消失
        setTimeout(() => {
            messageEl.style.opacity = '0';
            setTimeout(() => {
                document.body.removeChild(messageEl);
            }, 300);
        }, 3000);
    }
    
    cancelUpload(fileId) {
        const fileItem = document.getElementById(`file-${fileId}`);
        if (fileItem) {
            fileItem.remove();
            this.showMessage('上传已取消', 'warning');
        }
    }
}

// 全局实例
window.uploadManager = new UploadManager();