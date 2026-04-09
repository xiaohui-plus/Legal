// 个人中心 - 模块功能

// 返回主页
function backToHome() {
    window.location.href = 'professional.html';
}

// 退出登录
function logout() {
    if (confirm('确定要退出登录吗？')) {
        localStorage.removeItem('token');
        localStorage.removeItem('access_token');
        localStorage.removeItem('user_info');
        window.location.href = 'professional.html';
    }
}

// 编辑个人信息
function editProfile() {
    alert('编辑个人信息功能开发中...');
}

// 查看咨询详情
function viewConsultation(id) {
    console.log('查看咨询:', id);
    alert('查看咨询详情功能开发中...');
}

// 查看文书详情
function viewDocument(id) {
    console.log('查看文书:', id);
    alert('查看文书详情功能开发中...');
}

// 查看证据详情
function viewEvidence(id) {
    console.log('查看证据:', id);
    alert('查看证据详情功能开发中...');
}

// 删除收藏
function removeFavorite(id) {
    if (confirm('确定要删除这个收藏吗？')) {
        console.log('删除收藏:', id);
        alert('删除收藏功能开发中...');
    }
}

// 修改密码
function changePassword() {
    alert('修改密码功能开发中...');
}

// 绑定手机
function bindPhone() {
    alert('绑定手机功能开发中...');
}

// 绑定邮箱
function bindEmail() {
    alert('绑定邮箱功能开发中...');
}

// 实名认证
function realNameAuth() {
    alert('实名认证功能开发中...');
}

// ==================== 法律工具箱模块 ====================

// 法律工具箱数据
const legalTools = [
    {
        id: 'litigation-fee',
        name: '诉讼费计算器',
        icon: '<img src="../images/logo.png" style="width: 24px; height: 24px; border-radius: 4px;">',
        desc: '计算民事、行政案件诉讼费用',
        category: '诉讼类'
    },
    {
        id: 'interest-calculator',
        name: '利息计算器',
        icon: '💰',
        desc: '计算借款利息、逾期利息',
        category: '金融类'
    },
    {
        id: 'work-injury',
        name: '工伤赔偿计算器',
        icon: '🏥',
        desc: '计算工伤赔偿金额',
        category: '劳动类'
    },
    {
        id: 'traffic-accident',
        name: '交通事故赔偿',
        icon: '🚗',
        desc: '计算交通事故赔偿金额',
        category: '侵权类'
    },
    {
        id: 'labor-compensation',
        name: '劳动补偿金',
        icon: '💼',
        desc: '计算经济补偿金、赔偿金',
        category: '劳动类'
    },
    {
        id: 'penalty-calculator',
        name: '违约金计算器',
        icon: '📋',
        desc: '计算合同违约金',
        category: '合同类'
    },
    {
        id: 'alimony-calculator',
        name: '抚养费计算器',
        icon: '👶',
        desc: '计算子女抚养费',
        category: '婚姻类'
    },
    {
        id: 'inheritance-calculator',
        name: '遗产继承计算',
        icon: '🏛️',
        desc: '计算遗产分配比例',
        category: '继承类'
    }
];

// 渲染法律工具箱
function renderToolsModule() {
    const categories = [...new Set(legalTools.map(tool => tool.category))];

    let html = '<div class="tools-container">';

    categories.forEach(category => {
        const categoryTools = legalTools.filter(tool => tool.category === category);

        html += `
            <div class="tools-category">
                <h3 class="tools-category-title">${category}</h3>
                <div class="tools-grid">
        `;

        categoryTools.forEach(tool => {
            html += `
                <div class="tool-card" onclick="openToolCalculator('${tool.id}')">
                    <div class="tool-icon">${tool.icon}</div>
                    <div class="tool-name">${tool.name}</div>
                    <div class="tool-desc">${tool.desc}</div>
                </div>
            `;
        });

        html += `
                </div>
            </div>
        `;
    });

    html += '</div>';

    return html;
}


// 打开工具计算器
function openToolCalculator(toolId) {
    const tool = legalTools.find(t => t.id === toolId);
    if (!tool) return;

    // 创建模态框
    const modal = document.createElement('div');
    modal.className = 'tool-modal';
    modal.innerHTML = `
        <div class="tool-modal-overlay" onclick="closeToolModal()"></div>
        <div class="tool-modal-content">
            <div class="tool-modal-header">
                <div class="tool-modal-title">
                    <span class="tool-modal-icon">${tool.icon}</span>
                    <span>${tool.name}</span>
                </div>
                <button class="tool-modal-close" onclick="closeToolModal()">×</button>
            </div>
            <div class="tool-modal-body" id="toolModalBody">
                ${getToolForm(toolId)}
            </div>
        </div>
    `;

    document.body.appendChild(modal);

    // 添加动画
    setTimeout(() => modal.classList.add('show'), 10);
}

// 关闭工具模态框
function closeToolModal() {
    const modal = document.querySelector('.tool-modal');
    if (modal) {
        modal.classList.remove('show');
        setTimeout(() => modal.remove(), 300);
    }
}


// 获取工具表单
function getToolForm(toolId) {
    switch (toolId) {
        case 'litigation-fee':
            return getLitigationFeeForm();
        case 'interest-calculator':
            return getInterestCalculatorForm();
        case 'work-injury':
            return getWorkInjuryForm();
        case 'traffic-accident':
            return getTrafficAccidentForm();
        case 'labor-compensation':
            return getLaborCompensationForm();
        case 'penalty-calculator':
            return getPenaltyCalculatorForm();
        case 'alimony-calculator':
            return getAlimonyCalculatorForm();
        case 'inheritance-calculator':
            return getInheritanceCalculatorForm();
        default:
            return '<p>工具开发中...</p>';
    }
}

// 诉讼费计算器表单
function getLitigationFeeForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>案件类型</label>
                <select id="caseType" class="form-control">
                    <option value="property">财产案件</option>
                    <option value="non-property">非财产案件</option>
                    <option value="divorce">离婚案件</option>
                    <option value="labor">劳动争议</option>
                </select>
            </div>
            <div class="form-group">
                <label>诉讼标的额（元）</label>
                <input type="number" id="amount" class="form-control" placeholder="请输入金额" min="0">
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateLitigationFee()">计算</button>
        </div>
    `;
}

// 利息计算器表单
function getInterestCalculatorForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>本金（元）</label>
                <input type="number" id="principal" class="form-control" placeholder="请输入本金" min="0">
            </div>
            <div class="form-group">
                <label>年利率（%）</label>
                <input type="number" id="rate" class="form-control" placeholder="请输入年利率" min="0" max="100" step="0.01">
            </div>
            <div class="form-group">
                <label>借款天数</label>
                <input type="number" id="days" class="form-control" placeholder="请输入天数" min="1">
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateInterest()">计算</button>
        </div>
    `;
}

// 工伤赔偿计算器表单
function getWorkInjuryForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>伤残等级</label>
                <select id="disabilityLevel" class="form-control">
                    <option value="1">一级伤残</option>
                    <option value="2">二级伤残</option>
                    <option value="3">三级伤残</option>
                    <option value="4">四级伤残</option>
                    <option value="5">五级伤残</option>
                    <option value="6">六级伤残</option>
                    <option value="7">七级伤残</option>
                    <option value="8">八级伤残</option>
                    <option value="9">九级伤残</option>
                    <option value="10">十级伤残</option>
                </select>
            </div>
            <div class="form-group">
                <label>月工资（元）</label>
                <input type="number" id="salary" class="form-control" placeholder="请输入月工资" min="0">
            </div>
            <div class="form-group">
                <label>统筹地区上年度职工月平均工资（元）</label>
                <input type="number" id="avgSalary" class="form-control" placeholder="请输入平均工资" min="0">
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateWorkInjury()">计算</button>
        </div>
    `;
}

// 交通事故赔偿表单
function getTrafficAccidentForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>事故类型</label>
                <select id="accidentType" class="form-control">
                    <option value="death">死亡</option>
                    <option value="disability">伤残</option>
                    <option value="injury">一般受伤</option>
                </select>
            </div>
            <div class="form-group">
                <label>医疗费用（元）</label>
                <input type="number" id="medicalFee" class="form-control" placeholder="请输入医疗费用" min="0">
            </div>
            <div class="form-group">
                <label>误工天数</label>
                <input type="number" id="lostWorkDays" class="form-control" placeholder="请输入误工天数" min="0">
            </div>
            <div class="form-group">
                <label>日工资（元）</label>
                <input type="number" id="dailyWage" class="form-control" placeholder="请输入日工资" min="0">
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateTrafficAccident()">计算</button>
        </div>
    `;
}


// 劳动补偿金表单
function getLaborCompensationForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>工作年限</label>
                <input type="number" id="workYears" class="form-control" placeholder="请输入工作年限" min="0" step="0.5">
            </div>
            <div class="form-group">
                <label>月工资（元）</label>
                <input type="number" id="monthlySalary" class="form-control" placeholder="请输入月工资" min="0">
            </div>
            <div class="form-group">
                <label>补偿类型</label>
                <select id="compensationType" class="form-control">
                    <option value="economic">经济补偿金（N）</option>
                    <option value="double">违法解除赔偿金（2N）</option>
                </select>
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateLaborCompensation()">计算</button>
        </div>
    `;
}

// 违约金计算器表单
function getPenaltyCalculatorForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>合同金额（元）</label>
                <input type="number" id="contractAmount" class="form-control" placeholder="请输入合同金额" min="0">
            </div>
            <div class="form-group">
                <label>违约金比例（%）</label>
                <input type="number" id="penaltyRate" class="form-control" placeholder="请输入违约金比例" min="0" max="100" step="0.1">
            </div>
            <div class="form-group">
                <label>实际损失（元，可选）</label>
                <input type="number" id="actualLoss" class="form-control" placeholder="请输入实际损失" min="0">
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculatePenalty()">计算</button>
        </div>
    `;
}

// 抚养费计算器表单
function getAlimonyCalculatorForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>支付方月收入（元）</label>
                <input type="number" id="payerIncome" class="form-control" placeholder="请输入月收入" min="0">
            </div>
            <div class="form-group">
                <label>子女人数</label>
                <input type="number" id="childrenCount" class="form-control" placeholder="请输入子女人数" min="1" value="1">
            </div>
            <div class="form-group">
                <label>支付比例</label>
                <select id="alimonyRatio" class="form-control">
                    <option value="0.2">20%（一个子女）</option>
                    <option value="0.3">30%（两个子女）</option>
                    <option value="0.5">50%（三个及以上）</option>
                </select>
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateAlimony()">计算</button>
        </div>
    `;
}

// 遗产继承计算表单
function getInheritanceCalculatorForm() {
    return `
        <div class="tool-form">
            <div class="form-group">
                <label>遗产总额（元）</label>
                <input type="number" id="totalEstate" class="form-control" placeholder="请输入遗产总额" min="0">
            </div>
            <div class="form-group">
                <label>第一顺序继承人数量</label>
                <input type="number" id="firstOrderHeirs" class="form-control" placeholder="配偶、子女、父母" min="0" value="0">
            </div>
            <div class="form-group">
                <label>第二顺序继承人数量</label>
                <input type="number" id="secondOrderHeirs" class="form-control" placeholder="兄弟姐妹、祖父母、外祖父母" min="0" value="0">
            </div>
            <div class="form-result" id="toolResult"></div>
            <button class="btn-calculate" onclick="calculateInheritance()">计算</button>
        </div>
    `;
}


// ==================== 计算函数 ====================

// 计算诉讼费
function calculateLitigationFee() {
    const caseType = document.getElementById('caseType').value;
    const amount = parseFloat(document.getElementById('amount').value);

    if (!amount || amount <= 0) {
        showToolResult('请输入有效的诉讼标的额', 'error');
        return;
    }

    let fee = 0;

    if (caseType === 'property') {
        // 财产案件诉讼费计算（分段累进）
        if (amount <= 10000) {
            fee = 50;
        } else if (amount <= 100000) {
            fee = 50 + (amount - 10000) * 0.025;
        } else if (amount <= 200000) {
            fee = 2300 + (amount - 100000) * 0.02;
        } else if (amount <= 500000) {
            fee = 4300 + (amount - 200000) * 0.015;
        } else if (amount <= 1000000) {
            fee = 8800 + (amount - 500000) * 0.01;
        } else if (amount <= 2000000) {
            fee = 13800 + (amount - 1000000) * 0.009;
        } else if (amount <= 5000000) {
            fee = 22800 + (amount - 2000000) * 0.008;
        } else if (amount <= 10000000) {
            fee = 46800 + (amount - 5000000) * 0.007;
        } else if (amount <= 20000000) {
            fee = 81800 + (amount - 10000000) * 0.006;
        } else {
            fee = 141800 + (amount - 20000000) * 0.005;
        }
    } else if (caseType === 'non-property') {
        fee = 100; // 非财产案件固定费用
    } else if (caseType === 'divorce') {
        fee = 300; // 离婚案件固定费用
    } else if (caseType === 'labor') {
        fee = 10; // 劳动争议案件
    }

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>案件类型：</span>
                <span>${getCaseTypeName(caseType)}</span>
            </div>
            <div class="result-item">
                <span>诉讼标的额：</span>
                <span>¥${amount.toLocaleString()}</span>
            </div>
            <div class="result-item highlight">
                <span>应缴诉讼费：</span>
                <span>¥${fee.toFixed(2)}</span>
            </div>
            <div class="result-note">
                注：实际费用以法院收费为准，此计算仅供参考
            </div>
        </div>
    `;

    showToolResult(result);
}

function getCaseTypeName(type) {
    const names = {
        'property': '财产案件',
        'non-property': '非财产案件',
        'divorce': '离婚案件',
        'labor': '劳动争议案件'
    };
    return names[type] || type;
}

// 计算利息
function calculateInterest() {
    const principal = parseFloat(document.getElementById('principal').value);
    const rate = parseFloat(document.getElementById('rate').value);
    const days = parseInt(document.getElementById('days').value);

    if (!principal || !rate || !days) {
        showToolResult('请填写完整信息', 'error');
        return;
    }

    const interest = principal * (rate / 100) * (days / 365);
    const total = principal + interest;

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>本金：</span>
                <span>¥${principal.toLocaleString()}</span>
            </div>
            <div class="result-item">
                <span>年利率：</span>
                <span>${rate}%</span>
            </div>
            <div class="result-item">
                <span>借款天数：</span>
                <span>${days}天</span>
            </div>
            <div class="result-item highlight">
                <span>利息：</span>
                <span>¥${interest.toFixed(2)}</span>
            </div>
            <div class="result-item">
                <span>本息合计：</span>
                <span>¥${total.toFixed(2)}</span>
            </div>
        </div>
    `;

    showToolResult(result);
}

// 计算工伤赔偿
function calculateWorkInjury() {
    const level = parseInt(document.getElementById('disabilityLevel').value);
    const salary = parseFloat(document.getElementById('salary').value);
    const avgSalary = parseFloat(document.getElementById('avgSalary').value);

    if (!salary || !avgSalary) {
        showToolResult('请填写完整信息', 'error');
        return;
    }

    // 一次性伤残补助金月数
    const subsidyMonths = { 1: 27, 2: 25, 3: 23, 4: 21, 5: 18, 6: 16, 7: 13, 8: 11, 9: 9, 10: 7 };
    const subsidy = salary * subsidyMonths[level];

    // 一次性工伤医疗补助金和就业补助金（以平均工资计算）
    let medicalSubsidy = 0;
    let employmentSubsidy = 0;

    if (level >= 5 && level <= 10) {
        const medicalMonths = { 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1 };
        const employmentMonths = { 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1 };
        medicalSubsidy = avgSalary * medicalMonths[level];
        employmentSubsidy = avgSalary * employmentMonths[level];
    }

    const total = subsidy + medicalSubsidy + employmentSubsidy;

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>伤残等级：</span>
                <span>${level}级伤残</span>
            </div>
            <div class="result-item">
                <span>一次性伤残补助金：</span>
                <span>¥${subsidy.toFixed(2)} (${subsidyMonths[level]}个月工资)</span>
            </div>
            ${medicalSubsidy > 0 ? `
            <div class="result-item">
                <span>一次性工伤医疗补助金：</span>
                <span>¥${medicalSubsidy.toFixed(2)}</span>
            </div>
            ` : ''}
            ${employmentSubsidy > 0 ? `
            <div class="result-item">
                <span>一次性伤残就业补助金：</span>
                <span>¥${employmentSubsidy.toFixed(2)}</span>
            </div>
            ` : ''}
            <div class="result-item highlight">
                <span>合计：</span>
                <span>¥${total.toFixed(2)}</span>
            </div>
            <div class="result-note">
                注：实际赔偿以当地标准为准，此计算仅供参考
            </div>
        </div>
    `;

    showToolResult(result);
}


// 计算交通事故赔偿
function calculateTrafficAccident() {
    const medicalFee = parseFloat(document.getElementById('medicalFee').value) || 0;
    const lostWorkDays = parseInt(document.getElementById('lostWorkDays').value) || 0;
    const dailyWage = parseFloat(document.getElementById('dailyWage').value) || 0;

    const lostWorkFee = lostWorkDays * dailyWage;
    const nursingFee = lostWorkDays * 100; // 假设护理费每天100元
    const total = medicalFee + lostWorkFee + nursingFee;

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>医疗费：</span>
                <span>¥${medicalFee.toFixed(2)}</span>
            </div>
            <div class="result-item">
                <span>误工费：</span>
                <span>¥${lostWorkFee.toFixed(2)} (${lostWorkDays}天 × ¥${dailyWage}/天)</span>
            </div>
            <div class="result-item">
                <span>护理费（估算）：</span>
                <span>¥${nursingFee.toFixed(2)}</span>
            </div>
            <div class="result-item highlight">
                <span>合计：</span>
                <span>¥${total.toFixed(2)}</span>
            </div>
            <div class="result-note">
                注：实际赔偿还需考虑交通费、住院伙食补助费、营养费、残疾赔偿金等，此计算仅供参考
            </div>
        </div>
    `;

    showToolResult(result);
}

// 计算劳动补偿金
function calculateLaborCompensation() {
    const workYears = parseFloat(document.getElementById('workYears').value);
    const monthlySalary = parseFloat(document.getElementById('monthlySalary').value);
    const compensationType = document.getElementById('compensationType').value;

    if (!workYears || !monthlySalary) {
        showToolResult('请填写完整信息', 'error');
        return;
    }

    let months = Math.ceil(workYears);
    if (workYears > 0 && workYears < 0.5) {
        months = 0.5;
    }

    let compensation = monthlySalary * months;

    if (compensationType === 'double') {
        compensation = compensation * 2;
    }

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>工作年限：</span>
                <span>${workYears}年</span>
            </div>
            <div class="result-item">
                <span>月工资：</span>
                <span>¥${monthlySalary.toLocaleString()}</span>
            </div>
            <div class="result-item">
                <span>补偿类型：</span>
                <span>${compensationType === 'economic' ? '经济补偿金（N）' : '违法解除赔偿金（2N）'}</span>
            </div>
            <div class="result-item">
                <span>计算月数：</span>
                <span>${compensationType === 'economic' ? months : months * 2}个月</span>
            </div>
            <div class="result-item highlight">
                <span>应得补偿：</span>
                <span>¥${compensation.toFixed(2)}</span>
            </div>
            <div class="result-note">
                注：工作满6个月不满1年按1年计算，不满6个月按0.5个月计算
            </div>
        </div>
    `;

    showToolResult(result);
}

// 计算违约金
function calculatePenalty() {
    const contractAmount = parseFloat(document.getElementById('contractAmount').value);
    const penaltyRate = parseFloat(document.getElementById('penaltyRate').value);
    const actualLoss = parseFloat(document.getElementById('actualLoss').value) || 0;

    if (!contractAmount || !penaltyRate) {
        showToolResult('请填写完整信息', 'error');
        return;
    }

    const penalty = contractAmount * (penaltyRate / 100);
    const maxPenalty = contractAmount * 0.3; // 违约金上限通常为合同金额的30%

    let finalPenalty = penalty;
    let note = '';

    if (penalty > maxPenalty) {
        finalPenalty = maxPenalty;
        note = '违约金过高，已调整为合同金额的30%（法定上限）';
    }

    if (actualLoss > 0 && actualLoss < finalPenalty) {
        note += (note ? '；' : '') + '实际损失低于违约金，对方可能申请调低';
    }

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>合同金额：</span>
                <span>¥${contractAmount.toLocaleString()}</span>
            </div>
            <div class="result-item">
                <span>违约金比例：</span>
                <span>${penaltyRate}%</span>
            </div>
            <div class="result-item">
                <span>计算违约金：</span>
                <span>¥${penalty.toFixed(2)}</span>
            </div>
            ${actualLoss > 0 ? `
            <div class="result-item">
                <span>实际损失：</span>
                <span>¥${actualLoss.toFixed(2)}</span>
            </div>
            ` : ''}
            <div class="result-item highlight">
                <span>应付违约金：</span>
                <span>¥${finalPenalty.toFixed(2)}</span>
            </div>
            ${note ? `<div class="result-note">${note}</div>` : ''}
        </div>
    `;

    showToolResult(result);
}

// 计算抚养费
function calculateAlimony() {
    const payerIncome = parseFloat(document.getElementById('payerIncome').value);
    const childrenCount = parseInt(document.getElementById('childrenCount').value);
    const alimonyRatio = parseFloat(document.getElementById('alimonyRatio').value);

    if (!payerIncome || !childrenCount) {
        showToolResult('请填写完整信息', 'error');
        return;
    }

    const monthlyAlimony = payerIncome * alimonyRatio;
    const yearlyAlimony = monthlyAlimony * 12;

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>支付方月收入：</span>
                <span>¥${payerIncome.toLocaleString()}</span>
            </div>
            <div class="result-item">
                <span>子女人数：</span>
                <span>${childrenCount}人</span>
            </div>
            <div class="result-item">
                <span>支付比例：</span>
                <span>${(alimonyRatio * 100).toFixed(0)}%</span>
            </div>
            <div class="result-item highlight">
                <span>每月抚养费：</span>
                <span>¥${monthlyAlimony.toFixed(2)}</span>
            </div>
            <div class="result-item">
                <span>每年抚养费：</span>
                <span>¥${yearlyAlimony.toFixed(2)}</span>
            </div>
            <div class="result-note">
                注：抚养费标准可根据实际情况调整，一般支付至子女18周岁
            </div>
        </div>
    `;

    showToolResult(result);
}

// 计算遗产继承
function calculateInheritance() {
    const totalEstate = parseFloat(document.getElementById('totalEstate').value);
    const firstOrderHeirs = parseInt(document.getElementById('firstOrderHeirs').value);
    const secondOrderHeirs = parseInt(document.getElementById('secondOrderHeirs').value);

    if (!totalEstate) {
        showToolResult('请填写遗产总额', 'error');
        return;
    }

    let perPersonShare = 0;
    let heirsCount = 0;
    let orderUsed = '';

    if (firstOrderHeirs > 0) {
        heirsCount = firstOrderHeirs;
        perPersonShare = totalEstate / firstOrderHeirs;
        orderUsed = '第一顺序继承人（配偶、子女、父母）';
    } else if (secondOrderHeirs > 0) {
        heirsCount = secondOrderHeirs;
        perPersonShare = totalEstate / secondOrderHeirs;
        orderUsed = '第二顺序继承人（兄弟姐妹、祖父母、外祖父母）';
    } else {
        showToolResult('请至少填写一个继承人数量', 'error');
        return;
    }

    const result = `
        <div class="result-success">
            <h4>计算结果</h4>
            <div class="result-item">
                <span>遗产总额：</span>
                <span>¥${totalEstate.toLocaleString()}</span>
            </div>
            <div class="result-item">
                <span>继承人：</span>
                <span>${orderUsed}</span>
            </div>
            <div class="result-item">
                <span>继承人数：</span>
                <span>${heirsCount}人</span>
            </div>
            <div class="result-item highlight">
                <span>每人继承：</span>
                <span>¥${perPersonShare.toFixed(2)}</span>
            </div>
            <div class="result-note">
                注：实际继承需考虑遗嘱、特殊情况等因素，此计算按法定继承平均分配
            </div>
        </div>
    `;

    showToolResult(result);
}

// 显示计算结果
function showToolResult(html, type = 'success') {
    const resultDiv = document.getElementById('toolResult');
    if (type === 'error') {
        resultDiv.innerHTML = `<div class="result-error">${html}</div>`;
    } else {
        resultDiv.innerHTML = html;
    }
}


// 加载法律工具模块
function loadTools() {
    const contentBody = document.getElementById('contentBody');
    contentBody.innerHTML = renderToolsModule();
}
