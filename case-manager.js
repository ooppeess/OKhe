/**
 * CaseManager - 完整的案件管理系统
 * 提供案件的CRUD操作和文件管理功能
 */
class CaseManager {
    constructor() {
        this.cases = new Map();
        this.currentCaseId = null;
        this.loadSampleCases();
    }

    /**
     * 加载示例案件数据
     */
    loadSampleCases() {
        const sampleCases = [
            {
                id: 'CASE001',
                name: '资金异常流动调查',
                description: '针对某公司账户异常资金流动进行全面调查分析',
                status: 'active',
                priority: 'high',
                createDate: new Date('2024-01-15'),
                updateDate: new Date('2024-01-20'),
                assignedTo: '张探员',
                category: '资金调查',
                tags: ['异常交易', '大额资金', '企业账户'],
                files: [
                    { name: '银行流水.xlsx', type: 'excel', size: '2.3MB', uploadDate: '2024-01-15' },
                    { name: '交易明细.pdf', type: 'pdf', size: '1.5MB', uploadDate: '2024-01-16' },
                    { name: '调查报告.docx', type: 'word', size: '856KB', uploadDate: '2024-01-18' }
                ],
                analysisResults: {
                    totalTransactions: 1247,
                    suspiciousTransactions: 23,
                    totalAmount: 15800000,
                    riskLevel: 'high'
                }
            },
            {
                id: 'CASE002',
                name: '个人账户洗钱嫌疑',
                description: '个人银行账户涉嫌洗钱活动的调查案件',
                status: 'pending',
                priority: 'medium',
                createDate: new Date('2024-02-01'),
                updateDate: new Date('2024-02-03'),
                assignedTo: '李探员',
                category: '洗钱调查',
                tags: ['个人账户', '洗钱嫌疑', '多笔小额'],
                files: [
                    { name: '账户明细.csv', type: 'csv', size: '3.1MB', uploadDate: '2024-02-01' },
                    { name: '身份验证.pdf', type: 'pdf', size: '2.2MB', uploadDate: '2024-02-02' }
                ],
                analysisResults: {
                    totalTransactions: 892,
                    suspiciousTransactions: 15,
                    totalAmount: 680000,
                    riskLevel: 'medium'
                }
            },
            {
                id: 'CASE003',
                name: '跨境资金监管',
                description: '跨境资金流动监管和合规性检查',
                status: 'completed',
                priority: 'low',
                createDate: new Date('2024-03-10'),
                updateDate: new Date('2024-03-25'),
                assignedTo: '王探员',
                category: '跨境监管',
                tags: ['跨境资金', '合规检查', '监管报告'],
                files: [
                    { name: '跨境交易记录.xlsx', type: 'excel', size: '5.2MB', uploadDate: '2024-03-10' },
                    { name: '合规报告.pdf', type: 'pdf', size: '1.8MB', uploadDate: '2024-03-20' }
                ],
                analysisResults: {
                    totalTransactions: 567,
                    suspiciousTransactions: 3,
                    totalAmount: 25000000,
                    riskLevel: 'low'
                }
            }
        ];

        sampleCases.forEach(caseItem => {
            this.cases.set(caseItem.id, caseItem);
        });
    }

    /**
     * 创建新案件
     */
    createCase(caseData) {
        const newCase = {
            id: this.generateCaseId(),
            name: caseData.name || '新建案件',
            description: caseData.description || '',
            status: caseData.status || 'pending',
            priority: caseData.priority || 'medium',
            createDate: new Date(),
            updateDate: new Date(),
            assignedTo: caseData.assignedTo || '未分配',
            category: caseData.category || '其他',
            tags: caseData.tags || [],
            files: [],
            analysisResults: {
                totalTransactions: 0,
                suspiciousTransactions: 0,
                totalAmount: 0,
                riskLevel: 'unknown'
            }
        };

        this.cases.set(newCase.id, newCase);
        return newCase;
    }

    /**
     * 更新案件信息
     */
    updateCase(caseId, updateData) {
        const caseItem = this.cases.get(caseId);
        if (!caseItem) {
            throw new Error(`案件 ${caseId} 不存在`);
        }

        // 更新案件信息
        Object.assign(caseItem, updateData);
        caseItem.updateDate = new Date();

        this.cases.set(caseId, caseItem);
        return caseItem;
    }

    /**
     * 删除案件
     */
    deleteCase(caseId) {
        if (!this.cases.has(caseId)) {
            throw new Error(`案件 ${caseId} 不存在`);
        }

        this.cases.delete(caseId);
        return true;
    }

    /**
     * 获取案件信息
     */
    getCase(caseId) {
        return this.cases.get(caseId);
    }

    /**
     * 获取所有案件
     */
    getAllCases() {
        return Array.from(this.cases.values());
    }

    /**
     * 搜索案件
     */
    searchCases(query, filters = {}) {
        let results = Array.from(this.cases.values());

        // 文本搜索
        if (query) {
            const searchTerm = query.toLowerCase();
            results = results.filter(caseItem => 
                caseItem.name.toLowerCase().includes(searchTerm) ||
                caseItem.description.toLowerCase().includes(searchTerm) ||
                caseItem.tags.some(tag => tag.toLowerCase().includes(searchTerm))
            );
        }

        // 状态筛选
        if (filters.status) {
            results = results.filter(caseItem => caseItem.status === filters.status);
        }

        // 优先级筛选
        if (filters.priority) {
            results = results.filter(caseItem => caseItem.priority === filters.priority);
        }

        // 分类筛选
        if (filters.category) {
            results = results.filter(caseItem => caseItem.category === filters.category);
        }

        // 负责人筛选
        if (filters.assignedTo) {
            results = results.filter(caseItem => caseItem.assignedTo === filters.assignedTo);
        }

        return results;
    }

    /**
     * 添加文件到案件
     */
    addFileToCase(caseId, fileData) {
        const caseItem = this.cases.get(caseId);
        if (!caseItem) {
            throw new Error(`案件 ${caseId} 不存在`);
        }

        const newFile = {
            name: fileData.name,
            type: fileData.type,
            size: fileData.size,
            uploadDate: new Date().toISOString().split('T')[0]
        };

        caseItem.files.push(newFile);
        caseItem.updateDate = new Date();
        
        this.cases.set(caseId, caseItem);
        return newFile;
    }

    /**
     * 从案件中删除文件
     */
    removeFileFromCase(caseId, fileName) {
        const caseItem = this.cases.get(caseId);
        if (!caseItem) {
            throw new Error(`案件 ${caseId} 不存在`);
        }

        const fileIndex = caseItem.files.findIndex(file => file.name === fileName);
        if (fileIndex === -1) {
            throw new Error(`文件 ${fileName} 不存在`);
        }

        caseItem.files.splice(fileIndex, 1);
        caseItem.updateDate = new Date();
        
        this.cases.set(caseId, caseItem);
        return true;
    }

    /**
     * 更新分析结果
     */
    updateAnalysisResults(caseId, results) {
        const caseItem = this.cases.get(caseId);
        if (!caseItem) {
            throw new Error(`案件 ${caseId} 不存在`);
        }

        caseItem.analysisResults = { ...caseItem.analysisResults, ...results };
        caseItem.updateDate = new Date();
        
        this.cases.set(caseId, caseItem);
        return caseItem.analysisResults;
    }

    /**
     * 生成案件ID
     */
    generateCaseId() {
        const timestamp = Date.now();
        const randomNum = Math.floor(Math.random() * 1000);
        return `CASE${timestamp.toString().slice(-6)}${randomNum.toString().padStart(3, '0')}`;
    }

    /**
     * 获取统计数据
     */
    getStatistics() {
        const cases = Array.from(this.cases.values());
        
        return {
            total: cases.length,
            active: cases.filter(c => c.status === 'active').length,
            pending: cases.filter(c => c.status === 'pending').length,
            completed: cases.filter(c => c.status === 'completed').length,
            archived: cases.filter(c => c.status === 'archived').length,
            totalFiles: cases.reduce((sum, c) => sum + c.files.length, 0),
            highPriority: cases.filter(c => c.priority === 'high').length
        };
    }

    /**
     * 导出案件数据
     */
    exportCase(caseId, format = 'json') {
        const caseItem = this.cases.get(caseId);
        if (!caseItem) {
            throw new Error(`案件 ${caseId} 不存在`);
        }

        if (format === 'json') {
            return JSON.stringify(caseItem, null, 2);
        } else if (format === 'csv') {
            return this.caseToCSV(caseItem);
        }

        throw new Error(`不支持的导出格式: ${format}`);
    }

    /**
     * 将案件转换为CSV格式
     */
    caseToCSV(caseItem) {
        const headers = ['ID', '名称', '描述', '状态', '优先级', '创建日期', '更新日期', '负责人', '分类'];
        const values = [
            caseItem.id,
            caseItem.name,
            caseItem.description,
            caseItem.status,
            caseItem.priority,
            caseItem.createDate.toISOString(),
            caseItem.updateDate.toISOString(),
            caseItem.assignedTo,
            caseItem.category
        ];

        return [headers.join(','), values.join(',')].join('\n');
    }
}

// 创建全局实例
window.caseManager = new CaseManager();

console.log('CaseManager initialized successfully!');