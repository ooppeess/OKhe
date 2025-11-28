/**
 * Mock API - 用于演示的模拟API接口
 * 在实际部署时，这些接口应该连接到真实的后端服务
 */

class MockAPI {
    constructor() {
        this.tasks = new Map();
        this.taskCounter = 0;
        this.mockData = this.generateMockData();
    }

    /**
     * 生成模拟数据
     */
    generateMockData() {
        const transactions = [];
        const names = ['张三', '李四', '王五', '赵六', '钱七', '孙八', '周九', '吴十'];
        const types = ['收入', '支出', '转账'];
        const categories = ['工资', '购物', '餐饮', '交通', '娱乐', '医疗', '教育', '投资'];

        for (let i = 0; i < 50; i++) {
            transactions.push({
                id: i + 1,
                date: this.randomDate(new Date(2024, 0, 1), new Date()),
                name: names[Math.floor(Math.random() * names.length)],
                type: types[Math.floor(Math.random() * types.length)],
                category: categories[Math.floor(Math.random() * categories.length)],
                amount: Math.floor(Math.random() * 10000) + 100,
                balance: Math.floor(Math.random() * 50000) + 10000,
                description: `交易描述 ${i + 1}`,
                account: `账户${Math.floor(Math.random() * 5) + 1}`,
                counterparty: `对方${Math.floor(Math.random() * 10) + 1}`
            });
        }

        return transactions;
    }

    /**
     * 生成随机日期
     */
    randomDate(start, end) {
        const date = new Date(start.getTime() + Math.random() * (end.getTime() - start.getTime()));
        return date.toISOString().split('T')[0];
    }

    /**
     * 模拟文件上传
     */
    async uploadFiles(files) {
        console.log('Mock upload files:', files);
        
        // 模拟上传延迟
        await this.delay(1000);
        
        const fileIds = Array.from(files).map((file, index) => `file_${Date.now()}_${index}`);
        
        return {
            success: true,
            file_ids: fileIds,
            message: '文件上传成功'
        };
    }

    /**
     * 模拟数据清洗
     */
    async cleanData(fileIds, analysisType) {
        console.log('Mock clean data:', { fileIds, analysisType });
        
        const taskId = `task_${++this.taskCounter}`;
        
        // 启动异步任务
        this.startCleaningTask(taskId);
        
        return {
            success: true,
            task_id: taskId,
            message: '数据清洗任务已启动'
        };
    }

    /**
     * 模拟数据分析
     */
    async analyzeData(cleanedDataId, analysisType) {
        console.log('Mock analyze data:', { cleanedDataId, analysisType });
        
        const taskId = `task_${++this.taskCounter}`;
        
        // 启动异步任务
        this.startAnalysisTask(taskId, analysisType);
        
        return {
            success: true,
            task_id: taskId,
            message: '数据分析任务已启动'
        };
    }

    /**
     * 获取任务进度
     */
    async getTaskProgress(taskId) {
        const task = this.tasks.get(taskId);
        
        if (!task) {
            return {
                status: 'not_found',
                message: '任务不存在'
            };
        }

        return task;
    }

    /**
     * 启动清洗任务
     */
    startCleaningTask(taskId) {
        this.tasks.set(taskId, {
            status: 'processing',
            progress: 0,
            message: '正在清洗数据...'
        });

        // 模拟任务进度
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 20;
            
            if (progress >= 100) {
                progress = 100;
                this.tasks.set(taskId, {
                    status: 'completed',
                    progress: 100,
                    message: '数据清洗完成',
                    result: {
                        cleaned_data_id: `cleaned_${Date.now()}`,
                        total_records: this.mockData.length,
                        cleaned_records: this.mockData.length,
                        removed_duplicates: 0,
                        message: '数据清洗成功'
                    }
                });
                clearInterval(interval);
            } else {
                this.tasks.set(taskId, {
                    status: 'processing',
                    progress: Math.floor(progress),
                    message: `正在清洗数据... ${Math.floor(progress)}%`
                });
            }
        }, 500);
    }

    /**
     * 启动分析任务
     */
    startAnalysisTask(taskId, analysisType) {
        this.tasks.set(taskId, {
            status: 'processing',
            progress: 0,
            message: '正在分析数据...'
        });

        // 模拟任务进度
        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 15;
            
            if (progress >= 100) {
                progress = 100;
                this.tasks.set(taskId, {
                    status: 'completed',
                    progress: 100,
                    message: '数据分析完成',
                    result: this.generateAnalysisResult(analysisType)
                });
                clearInterval(interval);
            } else {
                this.tasks.set(taskId, {
                    status: 'processing',
                    progress: Math.floor(progress),
                    message: `正在分析数据... ${Math.floor(progress)}%`
                });
            }
        }, 800);
    }

    /**
     * 生成分析结果
     */
    generateAnalysisResult(analysisType) {
        const baseResult = {
            success: true,
            total_records: this.mockData.length,
            processed_records: this.mockData.length,
            analysis_type: analysisType,
            data: this.mockData.slice(0, 20), // 返回前20条数据
            statistics: this.generateStatistics(),
            visualizations: this.generateVisualizations(analysisType)
        };

        return baseResult;
    }

    /**
     * 生成统计信息
     */
    generateStatistics() {
        const totalAmount = this.mockData.reduce((sum, item) => sum + item.amount, 0);
        const avgAmount = totalAmount / this.mockData.length;
        const maxAmount = Math.max(...this.mockData.map(item => item.amount));
        const minAmount = Math.min(...this.mockData.map(item => item.amount));

        return {
            total_transactions: this.mockData.length,
            total_amount: totalAmount,
            average_amount: Math.round(avgAmount),
            max_amount: maxAmount,
            min_amount: minAmount,
            income_count: this.mockData.filter(item => item.type === '收入').length,
            expense_count: this.mockData.filter(item => item.type === '支出').length,
            transfer_count: this.mockData.filter(item => item.type === '转账').length
        };
    }

    /**
     * 生成可视化图表数据
     */
    generateVisualizations(analysisType) {
        const charts = [];

        // 交易类型分布饼图
        const typeData = this.mockData.reduce((acc, item) => {
            acc[item.type] = (acc[item.type] || 0) + 1;
            return acc;
        }, {});

        charts.push({
            title: '交易类型分布',
            type: 'pie',
            data: {
                tooltip: {
                    trigger: 'item'
                },
                series: [{
                    type: 'pie',
                    radius: '50%',
                    data: Object.entries(typeData).map(([name, value]) => ({ name, value }))
                }]
            }
        });

        // 每日交易金额趋势图
        const dailyData = this.mockData.reduce((acc, item) => {
            const date = item.date;
            acc[date] = (acc[date] || 0) + item.amount;
            return acc;
        }, {});

        const sortedDates = Object.keys(dailyData).sort();
        
        charts.push({
            title: '每日交易金额趋势',
            type: 'line',
            data: {
                tooltip: {
                    trigger: 'axis'
                },
                xAxis: {
                    type: 'category',
                    data: sortedDates
                },
                yAxis: {
                    type: 'value'
                },
                series: [{
                    type: 'line',
                    data: sortedDates.map(date => dailyData[date]),
                    smooth: true
                }]
            }
        });

        // 分类柱状图
        const categoryData = this.mockData.reduce((acc, item) => {
            acc[item.category] = (acc[item.category] || 0) + item.amount;
            return acc;
        }, {});

        charts.push({
            title: '分类交易金额',
            type: 'bar',
            data: {
                tooltip: {
                    trigger: 'axis'
                },
                xAxis: {
                    type: 'category',
                    data: Object.keys(categoryData)
                },
                yAxis: {
                    type: 'value'
                },
                series: [{
                    type: 'bar',
                    data: Object.values(categoryData)
                }]
            }
        });

        return charts;
    }

    /**
     * 延迟函数
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// 创建全局实例
window.mockAPI = new MockAPI();

// 重写原生的fetch函数以拦截API调用
const originalFetch = window.fetch;
window.fetch = async function(url, options) {
    console.log('Mock API intercept:', url, options);
    
    // 处理文件上传
    if (url.includes('/api/upload') && options.method === 'POST') {
        const files = Array.from(options.body.entries()).map(entry => entry[1]);
        return {
            json: () => window.mockAPI.uploadFiles(files),
            ok: true
        };
    }
    
    // 处理数据清洗
    if (url.includes('/api/clean') && options.method === 'POST') {
        const data = JSON.parse(options.body);
        return {
            json: () => window.mockAPI.cleanData(data.file_ids, data.analysis_type),
            ok: true
        };
    }
    
    // 处理数据分析
    if (url.includes('/api/analyze') && options.method === 'POST') {
        const data = JSON.parse(options.body);
        return {
            json: () => window.mockAPI.analyzeData(data.cleaned_data_id, data.analysis_type),
            ok: true
        };
    }
    
    // 处理进度查询
    if (url.includes('/api/progress')) {
        const urlParams = new URLSearchParams(url.split('?')[1]);
        const taskId = urlParams.get('task_id');
        return {
            json: () => window.mockAPI.getTaskProgress(taskId),
            ok: true
        };
    }
    
    // 其他请求使用原始fetch
    return originalFetch(url, options);
};

console.log('Mock API loaded successfully!');