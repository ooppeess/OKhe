/**
 * 真实数据分析器 - 分析微信支付交易记录
 */
class RealDataAnalyzer {
    constructor() {
        this.rawData = [];
        this.cleanedData = [];
        this.analysisResults = {};
    }

    /**
     * 加载和清洗数据
     */
    async loadAndCleanData(fileContent) {
        try {
            // 解析Excel文件内容
            const lines = fileContent.split('\n');
            
            // 跳过合并报告信息，从第16行开始是真实数据
            const dataStartIndex = 16;
            
            for (let i = dataStartIndex; i < lines.length; i++) {
                const line = lines[i].trim();
                if (!line || line.startsWith('Unnamed')) continue;
                
                const cells = line.split('\t');
                if (cells.length < 10) continue;
                
                // 解析交易记录
                const transaction = this.parseTransaction(cells);
                if (transaction) {
                    this.rawData.push(transaction);
                }
            }
            
            // 清洗数据
            this.cleanedData = this.cleanTransactions(this.rawData);
            
            console.log(`成功加载 ${this.cleanedData.length} 条交易记录`);
            return this.cleanedData;
            
        } catch (error) {
            console.error('数据加载失败:', error);
            throw error;
        }
    }

    /**
     * 解析单条交易记录
     */
    parseTransaction(cells) {
        try {
            // 根据实际数据结构解析
            const transaction = {
                name: cells[0] || '未知',
                idCard: cells[1] || '',
                wechatId: cells[2] || '',
                transactionId: cells[3] || '',
                transactionTime: cells[4] || '',
                transactionType: cells[5] || '',
                paymentType: cells[6] || '',
                paymentMethod: cells[7] || '',
                amount: this.parseAmount(cells[8]),
                counterparty: cells[9] || '',
                merchantId: cells[10] || '',
                rawData: cells
            };
            
            return transaction;
        } catch (error) {
            console.warn('解析交易记录失败:', error);
            return null;
        }
    }

    /**
     * 解析金额
     */
    parseAmount(amountStr) {
        if (!amountStr) return 0;
        
        // 清理金额字符串
        const cleanAmount = amountStr.toString().replace(/[^\d.-]/g, '');
        const amount = parseFloat(cleanAmount);
        
        return isNaN(amount) ? 0 : amount;
    }

    /**
     * 清洗交易数据
     */
    cleanTransactions(transactions) {
        return transactions.filter(transaction => {
            // 过滤无效记录
            if (!transaction.transactionId || transaction.amount === 0) {
                return false;
            }
            
            // 标准化数据
            transaction.transactionTime = this.normalizeDateTime(transaction.transactionTime);
            transaction.paymentType = this.normalizePaymentType(transaction.paymentType);
            transaction.transactionType = this.normalizeTransactionType(transaction.transactionType);
            
            return true;
        });
    }

    /**
     * 标准化日期时间
     */
    normalizeDateTime(dateTimeStr) {
        if (!dateTimeStr) return '';
        
        try {
            // 处理各种日期格式
            const date = new Date(dateTimeStr);
            return date.toISOString().split('T')[0];
        } catch (error) {
            return dateTimeStr;
        }
    }

    /**
     * 标准化支付类型
     */
    normalizePaymentType(paymentType) {
        const typeMap = {
            '支出': 'expense',
            '收入': 'income',
            '其他': 'other'
        };
        
        return typeMap[paymentType] || 'other';
    }

    /**
     * 标准化交易类型
     */
    normalizeTransactionType(transactionType) {
        if (!transactionType) return 'unknown';
        
        if (transactionType.includes('商户消费')) return 'merchant_payment';
        if (transactionType.includes('转账')) return 'transfer';
        if (transactionType.includes('红包')) return 'red_packet';
        if (transactionType.includes('二维码')) return 'qr_payment';
        if (transactionType.includes('充值')) return 'top_up';
        if (transactionType.includes('退款')) return 'refund';
        
        return 'other';
    }

    /**
     * 执行完整分析
     */
    async performAnalysis() {
        try {
            console.log('开始数据分析...');
            
            // 基础统计
            this.analysisResults.basicStats = this.calculateBasicStats();
            
            // 交易模式分析
            this.analysisResults.transactionPatterns = this.analyzeTransactionPatterns();
            
            // 资金流向分析
            this.analysisResults.fundFlow = this.analyzeFundFlow();
            
            // 异常检测
            this.analysisResults.anomalies = this.detectAnomalies();
            
            // 时间序列分析
            this.analysisResults.timeSeries = this.analyzeTimeSeries();
            
            console.log('数据分析完成');
            return this.analysisResults;
            
        } catch (error) {
            console.error('分析失败:', error);
            throw error;
        }
    }

    /**
     * 计算基础统计
     */
    calculateBasicStats() {
        const stats = {
            totalTransactions: this.cleanedData.length,
            totalAmount: 0,
            incomeAmount: 0,
            expenseAmount: 0,
            incomeCount: 0,
            expenseCount: 0,
            avgTransactionAmount: 0,
            maxTransaction: null,
            minTransaction: null
        };

        let maxAmount = 0;
        let minAmount = Infinity;

        this.cleanedData.forEach(transaction => {
            stats.totalAmount += transaction.amount;
            
            if (transaction.paymentType === 'income') {
                stats.incomeAmount += transaction.amount;
                stats.incomeCount++;
            } else if (transaction.paymentType === 'expense') {
                stats.expenseAmount += transaction.amount;
                stats.expenseCount++;
            }

            if (transaction.amount > maxAmount) {
                maxAmount = transaction.amount;
                stats.maxTransaction = transaction;
            }

            if (transaction.amount < minAmount && transaction.amount > 0) {
                minAmount = transaction.amount;
                stats.minTransaction = transaction;
            }
        });

        stats.avgTransactionAmount = stats.totalAmount / stats.totalTransactions;

        return stats;
    }

    /**
     * 分析交易模式
     */
    analyzeTransactionPatterns() {
        const patterns = {
            transactionTypes: {},
            paymentMethods: {},
            counterpartyStats: {},
            amountDistribution: {}
        };

        // 交易类型统计
        this.cleanedData.forEach(transaction => {
            const type = transaction.transactionType;
            patterns.transactionTypes[type] = (patterns.transactionTypes[type] || 0) + 1;
        });

        // 支付方式统计
        this.cleanedData.forEach(transaction => {
            const method = transaction.paymentMethod;
            patterns.paymentMethods[method] = (patterns.paymentMethods[method] || 0) + 1;
        });

        // 交易对方统计
        this.cleanedData.forEach(transaction => {
            const counterparty = transaction.counterparty || '未知';
            patterns.counterpartyStats[counterparty] = (patterns.counterpartyStats[counterparty] || 0) + 1;
        });

        // 金额分布统计
        const amountRanges = [
            { name: '0-10元', min: 0, max: 10 },
            { name: '10-50元', min: 10, max: 50 },
            { name: '50-100元', min: 50, max: 100 },
            { name: '100-500元', min: 100, max: 500 },
            { name: '500元以上', min: 500, max: Infinity }
        ];

        amountRanges.forEach(range => {
            patterns.amountDistribution[range.name] = this.cleanedData.filter(t => 
                t.amount >= range.min && t.amount < range.max
            ).length;
        });

        return patterns;
    }

    /**
     * 分析资金流向
     */
    analyzeFundFlow() {
        const flow = {
            dailyFlow: {},
            weeklyFlow: {},
            monthlyFlow: {},
            topRecipients: {},
            topPayers: {}
        };

        this.cleanedData.forEach(transaction => {
            const date = transaction.transactionTime;
            const amount = transaction.amount;
            const counterparty = transaction.counterparty || '未知';

            // 日流向
            if (!flow.dailyFlow[date]) {
                flow.dailyFlow[date] = { income: 0, expense: 0 };
            }

            if (transaction.paymentType === 'income') {
                flow.dailyFlow[date].income += amount;
                flow.topPayers[counterparty] = (flow.topPayers[counterparty] || 0) + amount;
            } else if (transaction.paymentType === 'expense') {
                flow.dailyFlow[date].expense += amount;
                flow.topRecipients[counterparty] = (flow.topRecipients[counterparty] || 0) + amount;
            }
        });

        // 计算周流向和月流向
        Object.keys(flow.dailyFlow).forEach(date => {
            const dateObj = new Date(date);
            const weekKey = `${dateObj.getFullYear()}-W${this.getWeekNumber(dateObj)}`;
            const monthKey = `${dateObj.getFullYear()}-${String(dateObj.getMonth() + 1).padStart(2, '0')}`;

            if (!flow.weeklyFlow[weekKey]) {
                flow.weeklyFlow[weekKey] = { income: 0, expense: 0 };
            }
            if (!flow.monthlyFlow[monthKey]) {
                flow.monthlyFlow[monthKey] = { income: 0, expense: 0 };
            }

            flow.weeklyFlow[weekKey].income += flow.dailyFlow[date].income;
            flow.weeklyFlow[weekKey].expense += flow.dailyFlow[date].expense;
            flow.monthlyFlow[monthKey].income += flow.dailyFlow[date].income;
            flow.monthlyFlow[monthKey].expense += flow.dailyFlow[date].expense;
        });

        return flow;
    }

    /**
     * 检测异常交易
     */
    detectAnomalies() {
        const anomalies = {
            largeAmounts: [],
            frequentTransactions: [],
            unusualTimes: [],
            suspiciousPatterns: []
        };

        const amountThreshold = this.analysisResults.basicStats.avgTransactionAmount * 5;

        // 检测大额交易
        this.cleanedData.forEach(transaction => {
            if (transaction.amount > amountThreshold) {
                anomalies.largeAmounts.push({
                    transaction: transaction,
                    reason: `金额超过平均值5倍 (${amountThreshold.toFixed(2)}元)`
                });
            }
        });

        // 检测频繁交易（同一天内同一对方多次交易）
        const dailyTransactions = {};
        this.cleanedData.forEach(transaction => {
            const date = transaction.transactionTime;
            const counterparty = transaction.counterparty || '未知';
            const key = `${date}_${counterparty}`;

            if (!dailyTransactions[key]) {
                dailyTransactions[key] = [];
            }
            dailyTransactions[key].push(transaction);
        });

        Object.keys(dailyTransactions).forEach(key => {
            const transactions = dailyTransactions[key];
            if (transactions.length > 5) {
                anomalies.frequentTransactions.push({
                    date: key.split('_')[0],
                    counterparty: key.split('_')[1],
                    count: transactions.length,
                    transactions: transactions
                });
            }
        });

        return anomalies;
    }

    /**
     * 时间序列分析
     */
    analyzeTimeSeries() {
        const timeSeries = {
            hourlyPattern: {},
            dailyPattern: {},
            weeklyPattern: {}
        };

        this.cleanedData.forEach(transaction => {
            const dateTime = new Date(transaction.transactionTime);
            
            // 小时模式
            const hour = dateTime.getHours();
            timeSeries.hourlyPattern[hour] = (timeSeries.hourlyPattern[hour] || 0) + 1;

            // 星期模式
            const weekday = dateTime.getDay();
            timeSeries.weeklyPattern[weekday] = (timeSeries.weeklyPattern[weekday] || 0) + 1;
        });

        return timeSeries;
    }

    /**
     * 获取周数
     */
    getWeekNumber(date) {
        const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
        const dayNum = d.getUTCDay() || 7;
        d.setUTCDate(d.getUTCDate() + 4 - dayNum);
        const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
        return Math.ceil((((d - yearStart) / 86400000) + 1) / 7);
    }

    /**
     * 生成分析报告
     */
    generateReport() {
        const report = {
            summary: this.generateSummary(),
            detailedAnalysis: this.analysisResults,
            recommendations: this.generateRecommendations(),
            rawDataInfo: {
                totalRecords: this.rawData.length,
                validRecords: this.cleanedData.length,
                dataQuality: (this.cleanedData.length / this.rawData.length * 100).toFixed(2) + '%'
            }
        };

        return report;
    }

    /**
     * 生成摘要
     */
    generateSummary() {
        const stats = this.analysisResults.basicStats;
        
        return {
            totalTransactions: stats.totalTransactions,
            totalAmount: stats.totalAmount.toFixed(2),
            netFlow: (stats.incomeAmount - stats.expenseAmount).toFixed(2),
            avgTransactionAmount: stats.avgTransactionAmount.toFixed(2),
            mostCommonTransactionType: this.getMostCommon(this.analysisResults.transactionPatterns.transactionTypes),
            riskLevel: this.assessRiskLevel(),
            analysisDate: new Date().toISOString()
        };
    }

    /**
     * 获取最常见的项
     */
    getMostCommon(object) {
        let maxCount = 0;
        let mostCommon = '';
        
        Object.keys(object).forEach(key => {
            if (object[key] > maxCount) {
                maxCount = object[key];
                mostCommon = key;
            }
        });
        
        return mostCommon;
    }

    /**
     * 评估风险等级
     */
    assessRiskLevel() {
        const anomalies = this.analysisResults.anomalies;
        let riskScore = 0;

        if (anomalies.largeAmounts.length > 0) riskScore += 2;
        if (anomalies.frequentTransactions.length > 0) riskScore += 1;

        if (riskScore >= 3) return 'high';
        if (riskScore >= 1) return 'medium';
        return 'low';
    }

    /**
     * 生成建议
     */
    generateRecommendations() {
        const recommendations = [];
        const anomalies = this.analysisResults.anomalies;

        if (anomalies.largeAmounts.length > 0) {
            recommendations.push({
                type: 'risk',
                title: '发现大额交易',
                description: `检测到${anomalies.largeAmounts.length}笔大额交易，建议重点关注`,
                severity: 'high'
            });
        }

        if (anomalies.frequentTransactions.length > 0) {
            recommendations.push({
                type: 'pattern',
                title: '发现频繁交易',
                description: `检测到${anomalies.frequentTransactions.length}组频繁交易模式`,
                severity: 'medium'
            });
        }

        recommendations.push({
            type: 'summary',
            title: '数据质量良好',
            description: `成功分析了${this.cleanedData.length}条有效交易记录`,
            severity: 'info'
        });

        return recommendations;
    }
}

// 创建全局分析器实例
window.realDataAnalyzer = new RealDataAnalyzer();

// 读取文件并分析的函数
async function analyzeUploadedFile(file) {
    try {
        console.log('开始分析文件:', file.name);
        
        // 读取文件内容
        const reader = new FileReader();
        reader.onload = async function(e) {
            try {
                const fileContent = e.target.result;
                
                // 加载和清洗数据
                await window.realDataAnalyzer.loadAndCleanData(fileContent);
                
                // 执行分析
                const analysisResults = await window.realDataAnalyzer.performAnalysis();
                
                // 生成报告
                const report = window.realDataAnalyzer.generateReport();
                
                console.log('分析完成:', report);
                
                // 显示结果
                displayRealAnalysisResults(report);
                
            } catch (error) {
                console.error('分析过程失败:', error);
                showNotification('文件分析失败: ' + error.message, 'error');
            }
        };
        
        reader.readAsText(file);
        
    } catch (error) {
        console.error('文件读取失败:', error);
        showNotification('文件读取失败: ' + error.message, 'error');
    }
}

/**
 * 显示真实数据分析结果
 */
function displayRealAnalysisResults(report) {
    const resultsArea = document.getElementById('resultsArea');
    if (!resultsArea) return;

    // 清空之前的结果
    resultsArea.innerHTML = '';

    // 创建结果展示
    const resultsHTML = `
        <div class="space-y-6">
            <!-- 分析摘要 -->
            <div class="glass-effect rounded-xl p-6">
                <h3 class="text-lg font-semibold text-white mb-4">分析摘要</h3>
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div class="bg-white/10 p-4 rounded-lg">
                        <div class="text-2xl font-bold text-cyan-400">${report.summary.totalTransactions}</div>
                        <div class="text-sm text-gray-300">总交易数</div>
                    </div>
                    <div class="bg-white/10 p-4 rounded-lg">
                        <div class="text-2xl font-bold text-green-400">${report.summary.totalAmount}</div>
                        <div class="text-sm text-gray-300">总金额(元)</div>
                    </div>
                    <div class="bg-white/10 p-4 rounded-lg">
                        <div class="text-2xl font-bold text-purple-400">${report.summary.netFlow}</div>
                        <div class="text-sm text-gray-300">净流向(元)</div>
                    </div>
                </div>
            </div>

            <!-- 数据表格 -->
            <div class="glass-effect rounded-xl p-6">
                <h3 class="text-lg font-semibold text-white mb-4">交易数据样本</h3>
                <div class="overflow-x-auto">
                    <table class="min-w-full divide-y divide-gray-700">
                        <thead class="bg-gray-800">
                            <tr>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">时间</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">类型</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">金额</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">对方</th>
                                <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">方式</th>
                            </tr>
                        </thead>
                        <tbody class="bg-gray-900 divide-y divide-gray-700">
                            ${report.detailedAnalysis.basicStats.maxTransaction ? `
                            <tr>
                                <td class="px-4 py-2 text-sm text-white">${report.detailedAnalysis.basicStats.maxTransaction.transactionTime}</td>
                                <td class="px-4 py-2 text-sm text-cyan-400">最大交易</td>
                                <td class="px-4 py-2 text-sm text-red-400">${report.detailedAnalysis.basicStats.maxTransaction.amount}</td>
                                <td class="px-4 py-2 text-sm text-gray-300">${report.detailedAnalysis.basicStats.maxTransaction.counterparty}</td>
                                <td class="px-4 py-2 text-sm text-gray-300">${report.detailedAnalysis.basicStats.maxTransaction.paymentMethod}</td>
                            </tr>
                            ` : ''}
                        </tbody>
                    </table>
                </div>
            </div>

            <!-- 统计信息 -->
            <div class="glass-effect rounded-xl p-6">
                <h3 class="text-lg font-semibold text-white mb-4">统计分析</h3>
                <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div class="text-center">
                        <div class="text-lg font-bold text-cyan-400">${report.detailedAnalysis.basicStats.incomeCount}</div>
                        <div class="text-xs text-gray-400">收入笔数</div>
                    </div>
                    <div class="text-center">
                        <div class="text-lg font-bold text-green-400">${report.detailedAnalysis.basicStats.expenseCount}</div>
                        <div class="text-xs text-gray-400">支出笔数</div>
                    </div>
                    <div class="text-center">
                        <div class="text-lg font-bold text-orange-400">${report.detailedAnalysis.basicStats.avgTransactionAmount.toFixed(2)}</div>
                        <div class="text-xs text-gray-400">平均金额</div>
                    </div>
                    <div class="text-center">
                        <div class="text-lg font-bold text-purple-400">${report.summary.riskLevel}</div>
                        <div class="text-xs text-gray-400">风险等级</div>
                    </div>
                </div>
            </div>

            <!-- 建议 -->
            <div class="glass-effect rounded-xl p-6">
                <h3 class="text-lg font-semibold text-white mb-4">分析建议</h3>
                <div class="space-y-3">
                    ${report.recommendations.map(rec => `
                        <div class="flex items-start space-x-3 p-3 bg-${rec.severity === 'high' ? 'red' : rec.severity === 'medium' ? 'yellow' : 'blue'}-600/20 rounded-lg">
                            <div class="flex-shrink-0 w-2 h-2 mt-2 rounded-full bg-${rec.severity === 'high' ? 'red' : rec.severity === 'medium' ? 'yellow' : 'blue'}-400"></div>
                            <div>
                                <h4 class="text-sm font-medium text-white">${rec.title}</h4>
                                <p class="text-xs text-gray-300">${rec.description}</p>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        </div>
    `;

    resultsArea.innerHTML = resultsHTML;
    resultsArea.style.display = 'block';
    
    // 滚动到结果区域
    resultsArea.scrollIntoView({ behavior: 'smooth' });
}

console.log('真实数据分析器已加载');