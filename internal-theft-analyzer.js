/**
 * 内盗分析器 - 专门分析可疑的内部盗窃交易
 */
class InternalTheftAnalyzer {
    constructor() {
        this.suspiciousIncomes = [];
        this.securityPersonnel = ['保安A', '保安B', '保安C']; // 假设的保安姓名
        this.analysisResults = {};
    }

    /**
     * 分析可疑收入交易
     */
    analyzeSuspiciousIncomes(transactions) {
        console.log('开始内盗分析，重点检查可疑收入...');
        
        // 筛选所有收入交易
        const incomeTransactions = transactions.filter(t => 
            t.paymentType === 'income' && t.amount > 0
        );
        
        console.log(`发现${incomeTransactions.length}笔收入交易`);
        
        // 分析各类可疑收入
        this.analysisResults = {
            largeIncomes: this.findLargeIncomes(incomeTransactions),
            unusualSources: this.findUnusualSources(incomeTransactions),
            timingAnomalies: this.findTimingAnomalies(incomeTransactions),
            roundAmounts: this.findRoundAmounts(incomeTransactions),
            frequentSmallIncomes: this.findFrequentSmallIncomes(incomeTransactions),
            suspiciousCounterparties: this.findSuspiciousCounterparties(incomeTransactions)
        };
        
        // 综合风险评估
        this.analysisResults.riskAssessment = this.assessTheftRisk();
        
        return this.analysisResults;
    }

    /**
     * 查找大额收入交易
     */
    findLargeIncomes(incomeTransactions) {
        const avgIncome = incomeTransactions.reduce((sum, t) => sum + t.amount, 0) / incomeTransactions.length;
        const threshold = avgIncome * 3; // 超过平均值3倍视为大额
        
        const largeIncomes = incomeTransactions.filter(t => t.amount > threshold);
        
        return largeIncomes.map(transaction => ({
            transaction: transaction,
            reason: `金额超过平均收入3倍 (平均值: ${avgIncome.toFixed(2)}元)`,
            riskLevel: 'high',
            suspicionScore: 8
        }));
    }

    /**
     * 查找异常来源的收入
     */
    findUnusualSources(incomeTransactions) {
        const normalSources = [
            '工资', '退款', '红包', '转账', '收款', 
            '驴充充', '手机充值', '现代杭萧科技'
        ];
        
        const unusualSources = incomeTransactions.filter(t => {
            const counterparty = t.counterparty || '';
            const transactionType = t.transactionType || '';
            
            // 检查是否包含正常来源关键词
            const isNormalSource = normalSources.some(source => 
                counterparty.includes(source) || transactionType.includes(source)
            );
            
            return !isNormalSource && counterparty.length > 0;
        });
        
        return unusualSources.map(transaction => ({
            transaction: transaction,
            reason: `收入来源异常: ${transaction.counterparty}`,
            riskLevel: 'medium',
            suspicionScore: 6
        }));
    }

    /**
     * 查找时间异常的交易
     */
    findTimingAnomalies(incomeTransactions) {
        const anomalies = [];
        
        incomeTransactions.forEach(transaction => {
            const dateTime = new Date(transaction.transactionTime);
            const hour = dateTime.getHours();
            
            // 深夜或凌晨的收入交易（23:00-05:00）较为可疑
            if (hour >= 23 || hour <= 5) {
                anomalies.push({
                    transaction: transaction,
                    reason: `异常交易时间: ${hour}:00，深夜收入交易`,
                    riskLevel: 'medium',
                    suspicionScore: 5
                });
            }
        });
        
        return anomalies;
    }

    /**
     * 查找整数金额交易（可能为人为制造）
     */
    findRoundAmounts(incomeTransactions) {
        const roundAmounts = incomeTransactions.filter(t => {
            const amount = t.amount;
            // 检查是否为整数或常见整数倍数
            return Number.isInteger(amount) || 
                   amount % 100 === 0 || 
                   amount % 50 === 0 ||
                   [500, 1000, 1500, 2000].includes(amount);
        });
        
        return roundAmounts.map(transaction => ({
            transaction: transaction,
            reason: `整数金额收入: ${transaction.amount}元，可能为人为制造`,
            riskLevel: 'medium',
            suspicionScore: 6
        }));
    }

    /**
     * 查找频繁的小额收入
     */
    findFrequentSmallIncomes(incomeTransactions) {
        const dailyIncomes = {};
        
        // 按日期分组
        incomeTransactions.forEach(transaction => {
            const date = transaction.transactionTime;
            if (!dailyIncomes[date]) {
                dailyIncomes[date] = [];
            }
            dailyIncomes[date].push(transaction);
        });
        
        const frequentSmallIncomes = [];
        
        Object.keys(dailyIncomes).forEach(date => {
            const dayTransactions = dailyIncomes[date];
            const smallIncomes = dayTransactions.filter(t => t.amount <= 100); // 100元以下视为小额
            
            if (smallIncomes.length >= 3) { // 同一天内3笔以上小额收入
                smallIncomes.forEach(transaction => {
                    frequentSmallIncomes.push({
                        transaction: transaction,
                        reason: `频繁小额收入: 同日${smallIncomes.length}笔小额收入`,
                        riskLevel: 'low',
                        suspicionScore: 4
                    }));
                });
            }
        });
        
        return frequentSmallIncomes;
    }

    /**
     * 查找可疑交易对方
     */
    findSuspiciousCounterparties(incomeTransactions) {
        const suspiciousKeywords = [
            '保安', '安保', '物业', '值班', '夜班', '同事',
            '现金', '红包', '转账', '借款', '还款'
        ];
        
        const suspiciousTransactions = incomeTransactions.filter(t => {
            const counterparty = t.counterparty || '';
            const transactionType = t.transactionType || '';
            
            return suspiciousKeywords.some(keyword => 
                counterparty.includes(keyword) || transactionType.includes(keyword)
            );
        });
        
        return suspiciousTransactions.map(transaction => {
            const counterparty = transaction.counterparty || '';
            const matchedKeyword = suspiciousKeywords.find(keyword => 
                counterparty.includes(keyword)
            );
            
            return {
                transaction: transaction,
                reason: `可疑交易对方: 包含"${matchedKeyword}"关键词`,
                riskLevel: 'high',
                suspicionScore: 7
            };
        });
    }

    /**
     * 综合风险评估
     */
    assessTheftRisk() {
        let totalRiskScore = 0;
        let highRiskCount = 0;
        let mediumRiskCount = 0;
        let lowRiskCount = 0;
        
        // 统计各类风险
        Object.keys(this.analysisResults).forEach(category => {
            if (category === 'riskAssessment') return;
            
            const items = this.analysisResults[category];
            items.forEach(item => {
                totalRiskScore += item.suspicionScore;
                
                if (item.riskLevel === 'high') highRiskCount++;
                else if (item.riskLevel === 'medium') mediumRiskCount++;
                else if (item.riskLevel === 'low') lowRiskCount++;
            });
        });
        
        // 计算总体风险等级
        let overallRiskLevel = 'low';
        if (highRiskCount >= 2 || totalRiskScore >= 20) {
            overallRiskLevel = 'high';
        } else if (mediumRiskCount >= 3 || totalRiskScore >= 10) {
            overallRiskLevel = 'medium';
        }
        
        return {
            totalRiskScore,
            highRiskCount,
            mediumRiskCount,
            lowRiskCount,
            overallRiskLevel,
            recommendation: this.generateRecommendation(overallRiskLevel, highRiskCount)
        };
    }

    /**
     * 生成建议
     */
    generateRecommendation(riskLevel, highRiskCount) {
        if (riskLevel === 'high') {
            return {
                priority: 'urgent',
                title: '高风险警告',
                description: `发现${highRiskCount}项高风险交易，强烈建议立即进行详细调查，重点关注大额收入和异常来源的交易。`,
                actions: [
                    '立即审查所有可疑收入交易',
                    '核实交易对方的真实身份',
                    '检查是否存在内盗行为',
                    '加强内部监控和管理'
                ]
            };
        } else if (riskLevel === 'medium') {
            return {
                priority: 'important',
                title: '中等风险提醒',
                description: '发现一些可疑交易模式，建议加强监控并进行进一步调查。',
                actions: [
                    '监控可疑交易模式',
                    '定期检查收入交易',
                    '加强员工教育和培训',
                    '完善内部控制流程'
                ]
            };
        } else {
            return {
                priority: 'normal',
                title: '风险可控',
                description: '当前交易模式基本正常，建议保持常规监控。',
                actions: [
                    '保持常规监控',
                    '定期数据分析',
                    '建立预警机制',
                    '持续改进管理'
                ]
            };
        }
    }

    /**
     * 生成详细的可疑交易报告
     */
    generateSuspiciousReport() {
        const report = {
            summary: {
                totalIncomesAnalyzed: this.analysisResults.largeIncomes.length + 
                                    this.analysisResults.unusualSources.length + 
                                    this.analysisResults.timingAnomalies.length,
                highestRiskScore: Math.max(...Object.values(this.analysisResults)
                    .flat()
                    .map(item => item.suspicionScore || 0)),
                mostSuspiciousTransaction: this.findMostSuspiciousTransaction(),
                riskLevel: this.analysisResults.riskAssessment.overallRiskLevel,
                investigationRecommended: this.analysisResults.riskAssessment.overallRiskLevel !== 'low'
            },
            detailedFindings: this.analysisResults,
            recommendations: this.analysisResults.riskAssessment.recommendation,
            nextSteps: this.generateNextSteps()
        };
        
        return report;
    }

    /**
     * 查找最可疑的交易
     */
    findMostSuspiciousTransaction() {
        let maxScore = 0;
        let mostSuspicious = null;
        
        Object.keys(this.analysisResults).forEach(category => {
            if (category === 'riskAssessment') return;
            
            const items = this.analysisResults[category];
            items.forEach(item => {
                if (item.suspicionScore > maxScore) {
                    maxScore = item.suspicionScore;
                    mostSuspicious = item;
                }
            });
        });
        
        return mostSuspicious;
    }

    /**
     * 生成后续行动建议
     */
    generateNextSteps() {
        return {
            immediate: [
                '调查最可疑的交易记录',
                '核实相关人员的身份和关系',
                '检查是否存在资金转移行为'
            ],
            shortTerm: [
                '建立交易监控机制',
                '加强内部审计',
                '完善员工行为准则'
            ],
            longTerm: [
                '建立预防内盗的制度',
                '定期员工培训',
                '持续改进监控技术'
            ]
        };
    }
}

// 创建全局分析器实例
window.internalTheftAnalyzer = new InternalTheftAnalyzer();

console.log('内盗分析器已加载');