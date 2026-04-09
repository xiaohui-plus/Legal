// 个人中心 - 主脚本
// 使用 personal-center-api.js 中的 API 客户端

// 获取Token
function getToken() {
    return localStorage.getItem('token') || localStorage.getItem('access_token');
}

// 处理401错误（登录过期）
function handle401Error() {
    alert('登录已过期，请重新登录');
    localStorage.removeItem('token');
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_info');
    window.location.href = 'professional.html';
}

// ==================== 加载模块数据 ====================

// 加载咨询历史
async function loadConsultations() {
    console.log('[loadConsultations] Starting...');
    const container = document.getElementById('contentBody');
    if (!container) {
        console.error('[loadConsultations] Container not found!');
        return;
    }

    container.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>加载中...</p></div>';

    try {
        console.log('[loadConsultations] Calling API...');
        const result = await window.personalCenterAPI.getConsultations(1, 20);
        console.log('[loadConsultations] API result:', result);

        if (result.code === 200 && result.data && result.data.items && result.data.items.length > 0) {
            console.log('[loadConsultations] Displaying', result.data.items.length, 'items');
            displayConsultations(result.data.items);
        } else {
            console.log('[loadConsultations] No data, showing empty state');
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📋</div>
                    <div class="empty-state-text">暂无咨询历史</div>
                    <div class="empty-state-hint">您还没有进行过法律咨询</div>
                </div>
            `;
        }
    } catch (error) {
        console.error('[loadConsultations] Error:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">❌</div>
                <div class="empty-state-text">加载失败</div>
                <div class="empty-state-hint">请确保后端服务器正在运行 (http://localhost:8001)</div>
                <div style="margin-top: 12px; font-size: 12px; color: #ef4444;">${error.message}</div>
            </div>
        `;
    }
}

// 加载文书库
async function loadDocuments() {
    const container = document.getElementById('contentBody');
    if (!container) return;

    container.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>加载中...</p></div>';

    try {
        const result = await window.personalCenterAPI.getDocuments(1, 20);

        if (result.code === 200 && result.data && result.data.items && result.data.items.length > 0) {
            displayDocuments(result.data.items);
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📄</div>
                    <div class="empty-state-text">暂无文书</div>
                    <div class="empty-state-hint">您还没有生成过法律文书</div>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载文书失败:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">❌</div>
                <div class="empty-state-text">加载失败</div>
                <div class="empty-state-hint">请稍后重试</div>
            </div>
        `;
    }
}

// 加载证据清单
async function loadEvidence() {
    const container = document.getElementById('contentBody');
    if (!container) return;

    container.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>加载中...</p></div>';

    try {
        const result = await window.personalCenterAPI.getEvidenceList(1, 20);

        if (result.code === 200 && result.data && result.data.items && result.data.items.length > 0) {
            displayEvidence(result.data.items);
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📎</div>
                    <div class="empty-state-text">暂无证据</div>
                    <div class="empty-state-hint">您还没有上传过证据材料</div>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载证据失败:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">❌</div>
                <div class="empty-state-text">加载失败</div>
                <div class="empty-state-hint">请稍后重试</div>
            </div>
        `;
    }
}

// 加载收藏夹
async function loadFavorites() {
    const container = document.getElementById('contentBody');
    if (!container) return;

    container.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>加载中...</p></div>';

    try {
        const result = await window.personalCenterAPI.getFavorites(1, 20);

        if (result.code === 200 && result.data && result.data.items && result.data.items.length > 0) {
            displayFavorites(result.data.items);
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">⭐</div>
                    <div class="empty-state-text">暂无收藏</div>
                    <div class="empty-state-hint">您还没有收藏任何内容</div>
                </div>
            `;
        }
    } catch (error) {
        console.error('加载收藏失败:', error);
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">❌</div>
                <div class="empty-state-text">加载失败</div>
                <div class="empty-state-hint">请稍后重试</div>
            </div>
        `;
    }
}

// 加载法律工具
async function loadTools() {
    const container = document.getElementById('contentBody');
    if (!container) return;

    container.innerHTML = `
        <div style="padding: 20px;">
            <h3 style="margin-bottom: 20px; color: #1f2937; font-size: 20px; font-weight: 600;">法律工具箱</h3>
            <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 16px;">
                <div class="tool-card" onclick="showLitigationFeeCalculator()">
                    <div style="margin-bottom: 12px;"><img src="../images/logo.png" style="width: 32px; height: 32px; border-radius: 6px;"></div>
                    <div style="font-size: 16px; font-weight: 600; margin-bottom: 8px;">诉讼费计算器</div>
                    <div style="font-size: 14px; color: #6b7280;">计算案件诉讼费用</div>
                </div>
                <div class="tool-card" onclick="showInjuryCompensationCalculator()">
                    <div style="font-size: 32px; margin-bottom: 12px;">🏥</div>
                    <div style="font-size: 16px; font-weight: 600; margin-bottom: 8px;">工伤赔偿计算器</div>
                    <div style="font-size: 14px; color: #6b7280;">计算工伤赔偿金额</div>
                </div>
                <div class="tool-card" onclick="showTaxCalculator()">
                    <div style="font-size: 32px; margin-bottom: 12px;">💰</div>
                    <div style="font-size: 16px; font-weight: 600; margin-bottom: 8px;">个税计算器</div>
                    <div style="font-size: 14px; color: #6b7280;">计算个人所得税</div>
                </div>
                <div class="tool-card" onclick="showCompensationCalculator()">
                    <div style="font-size: 32px; margin-bottom: 12px;">💼</div>
                    <div style="font-size: 16px; font-weight: 600; margin-bottom: 8px;">经济补偿金计算器</div>
                    <div style="font-size: 14px; color: #6b7280;">计算离职补偿金</div>
                </div>
            </div>
        </div>
        <style>
            .tool-card {
                background: white;
                padding: 24px;
                border-radius: 8px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                cursor: pointer;
                transition: all 0.2s;
                text-align: center;
            }
            .tool-card:hover {
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                transform: translateY(-2px);
            }
        </style>
    `;
}

// 加载安全设置
async function loadSecurity() {
    const container = document.getElementById('contentBody');
    if (!container) return;

    container.innerHTML = `
        <div style="padding: 20px;">
            <h3 style="margin-bottom: 20px; color: #1f2937; font-size: 20px; font-weight: 600;">安全设置</h3>
            <div style="display: grid; gap: 16px;">
                <div class="security-card" onclick="showChangePasswordDialog()">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <div style="font-size: 24px;">🔒</div>
                        <div>
                            <div style="font-size: 16px; font-weight: 600; margin-bottom: 4px;">修改密码</div>
                            <div style="font-size: 14px; color: #6b7280;">定期修改密码，保护账号安全</div>
                        </div>
                    </div>
                </div>
                <div class="security-card" onclick="showLoginDevices()">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <div style="font-size: 24px;">📱</div>
                        <div>
                            <div style="font-size: 16px; font-weight: 600; margin-bottom: 4px;">登录设备管理</div>
                            <div style="font-size: 14px; color: #6b7280;">查看和管理登录设备</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        <style>
            .security-card {
                background: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                cursor: pointer;
                transition: all 0.2s;
            }
            .security-card:hover {
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                transform: translateX(4px);
            }
        </style>
    `;
}

// ==================== 显示数据 ====================

// 显示咨询历史
function displayConsultations(data) {
    const container = document.getElementById('contentBody');
    container.innerHTML = `
        <div style="display: grid; gap: 16px; padding: 20px;">
            ${data.map(item => `
                <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); cursor: pointer;" onclick="viewConsultation('${item.id}')">
                    <div style="font-size: 16px; font-weight: 600; color: #1f2937; margin-bottom: 8px;">
                        ${item.title || '未命名咨询'}
                    </div>
                    <div style="font-size: 14px; color: #6b7280;">
                        ${item.created_at || ''}
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

// 显示文书
function displayDocuments(data) {
    const container = document.getElementById('contentBody');
    container.innerHTML = `
        <div style="display: grid; gap: 16px; padding: 20px;">
            ${data.map(item => `
                <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="flex: 1;">
                            <div style="font-size: 16px; font-weight: 600; color: #1f2937; margin-bottom: 8px;">
                                ${item.title || '未命名文书'}
                            </div>
                            <div style="font-size: 14px; color: #6b7280;">
                                ${item.created_at || ''}
                            </div>
                        </div>
                        <button onclick="downloadDocument('${item.id}')" style="padding: 8px 16px; background: #1e40af; color: white; border: none; border-radius: 6px; cursor: pointer;">
                            下载
                        </button>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

// 显示证据
function displayEvidence(data) {
    const container = document.getElementById('contentBody');
    container.innerHTML = `
        <div style="display: grid; gap: 16px; padding: 20px;">
            ${data.map(item => `
                <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="flex: 1;">
                            <div style="font-size: 16px; font-weight: 600; color: #1f2937; margin-bottom: 8px;">
                                ${item.file_name || '未命名证据'}
                            </div>
                            <div style="font-size: 14px; color: #6b7280;">
                                案件: ${item.case_name || '未分类'} | ${item.created_at || ''}
                            </div>
                        </div>
                        <button onclick="deleteEvidence('${item.id}')" style="padding: 8px 16px; background: #dc2626; color: white; border: none; border-radius: 6px; cursor: pointer;">
                            删除
                        </button>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

// 显示收藏
function displayFavorites(data) {
    const container = document.getElementById('contentBody');
    container.innerHTML = `
        <div style="display: grid; gap: 16px; padding: 20px;">
            ${data.map(item => `
                <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="flex: 1;">
                            <div style="font-size: 16px; font-weight: 600; color: #1f2937; margin-bottom: 8px;">
                                ${item.item_title || '未命名收藏'}
                            </div>
                            <div style="font-size: 14px; color: #6b7280;">
                                类型: ${item.item_type || ''} | ${item.created_at || ''}
                            </div>
                        </div>
                        <button onclick="deleteFavorite('${item.id}')" style="padding: 8px 16px; background: #dc2626; color: white; border: none; border-radius: 6px; cursor: pointer;">
                            取消收藏
                        </button>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

// ==================== 交互功能 ====================

// 查看咨询详情
function viewConsultation(id) {
    alert('查看咨询详情功能开发中...');
}

// 下载文书
async function downloadDocument(id) {
    try {
        await window.personalCenterAPI.downloadDocument(id);
    } catch (error) {
        alert('下载失败: ' + error.message);
    }
}

// 删除证据
async function deleteEvidence(id) {
    if (!confirm('确定要删除这个证据吗？')) return;

    try {
        await window.personalCenterAPI.deleteEvidence(id);
        alert('删除成功');
        loadEvidence();
    } catch (error) {
        alert('删除失败: ' + error.message);
    }
}

// 删除收藏
async function deleteFavorite(id) {
    if (!confirm('确定要取消收藏吗？')) return;

    try {
        await window.personalCenterAPI.deleteFavorite(id);
        alert('取消收藏成功');
        loadFavorites();
    } catch (error) {
        alert('操作失败: ' + error.message);
    }
}

// 显示诉讼费计算器
function showLitigationFeeCalculator() {
    alert('诉讼费计算器功能开发中...');
}

// 显示工伤赔偿计算器
function showInjuryCompensationCalculator() {
    alert('工伤赔偿计算器功能开发中...');
}

// 显示个税计算器
function showTaxCalculator() {
    alert('个税计算器功能开发中...');
}

// 显示经济补偿金计算器
function showCompensationCalculator() {
    alert('经济补偿金计算器功能开发中...');
}

// 显示修改密码对话框
function showChangePasswordDialog() {
    alert('修改密码功能开发中...');
}

// 显示登录设备列表
function showLoginDevices() {
    alert('登录设备管理功能开发中...');
}
