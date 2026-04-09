// 证据链管理功能
// API_BASE_URL 从 config.js 中获取

// 获取Token
function getToken() {
    return localStorage.getItem('token') || localStorage.getItem('access_token');
}

// 处理401错误（登录过期）
function handle401Error() {
    alert('登录已过期，请重新登录');
    // 清除过期token
    localStorage.removeItem('token');
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_info');
    // 跳转到登录页面
    window.location.href = 'professional.html';
}

// 加载证据列表
async function loadEvidenceList() {
    const token = getToken();
    if (!token) {
        alert('请先登录');
        window.location.href = 'professional.html';
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/evidence/list`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (response.ok) {
            const data = await response.json();
            displayEvidenceList(data);
        } else {
            console.error('加载证据列表失败');
        }
    } catch (error) {
        console.error('加载证据列表失败:', error);
    }
}

// 显示证据列表
function displayEvidenceList(data) {
    const container = document.getElementById('evidence-list');
    if (!container) return;

    const evidenceList = data.evidence_list || data || [];

    if (evidenceList.length === 0) {
        container.innerHTML = '<div class="empty-state">暂无证据</div>';
        return;
    }

    container.innerHTML = evidenceList.map(item => `
        <div class="evidence-item" data-id="${item.id || ''}">
            <div class="evidence-info">
                <div class="evidence-name">${item.file_name || item.name || '未命名证据'}</div>
                <div class="evidence-status">${item.status || '待识别'}</div>
            </div>
            <div class="evidence-actions">
                <button onclick="viewEvidence('${item.id}')">查看</button>
                <button onclick="deleteEvidence('${item.id}')">删除</button>
            </div>
        </div>
    `).join('');
}

// 上传证据
async function uploadEvidence(file) {
    const token = getToken();
    if (!token) {
        alert('请先登录');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch(`${API_BASE_URL}/evidence/upload`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });

        if (response.ok) {
            const result = await response.json();
            showMessage('证据上传成功', 'success');
            loadEvidenceList();
            return result;
        } else {
            showMessage('证据上传失败', 'error');
            return null;
        }
    } catch (error) {
        console.error('上传证据失败:', error);
        showMessage('上传证据失败: ' + error.message, 'error');
        return null;
    }
}

// 查看证据详细报告
async function viewEvidence(id) {
    console.log('查看证据:', id);
    
    const token = getToken();
    if (!token) {
        alert('请先登录');
        return;
    }
    
    try {
        // 显示加载状态
        const loadingOverlay = document.getElementById('loadingOverlay');
        const loadingText = document.getElementById('loadingText');
        if (loadingOverlay) {
            if (loadingText) loadingText.textContent = '正在生成评估报告...';
            loadingOverlay.style.display = 'flex';
        }
        
        // 首先获取证据的详细信息
        const evidenceResponse = await fetch(`${API_BASE_URL}/evidence/${id}`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (!evidenceResponse.ok) {
            throw new Error('获取证据信息失败');
        }
        
        const evidenceData = await evidenceResponse.json();
        
        // 然后调用详细报告API
        const reportResponse = await fetch(`${API_BASE_URL}/api/v1/evidence/effectiveness/report`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                evidence_id: id,
                case_type: evidenceData.case_type || '其他',
                evidence_type: evidenceData.evidence_type || '书证',
                description: evidenceData.description || evidenceData.file_name || ''
            })
        });
        
        if (!reportResponse.ok) {
            throw new Error('生成评估报告失败');
        }
        
        const reportData = await reportResponse.json();
        
        // 隐藏加载状态
        if (loadingOverlay) {
            loadingOverlay.style.display = 'none';
        }
        
        // 显示报告在侧边栏
        const sidebar = document.getElementById('evidenceSidebar');
        const sidebarContent = document.getElementById('sidebarContent');
        
        if (sidebar && sidebarContent) {
            sidebarContent.innerHTML = `
                <div class="report-header">
                    <h4>证据评估报告</h4>
                    <p class="evidence-name">${evidenceData.file_name || '未命名证据'}</p>
                </div>
                
                <div class="report-summary">
                    <div class="summary-item">
                        <span class="summary-label">综合评分:</span>
                        <span class="summary-value">${reportData.data.overall.score}</span>
                    </div>
                    <div class="summary-item">
                        <span class="summary-label">等级评定:</span>
                        <span class="summary-value">${reportData.data.overall.grade}</span>
                    </div>
                </div>
                
                <div class="report-content">
                    <h5>详细评估报告</h5>
                    <div class="report-text">${reportData.report.replace(/\n/g, '<br>')}</div>
                </div>
            `;
            
            sidebar.style.display = 'block';
        }
        
    } catch (error) {
        console.error('查看证据失败:', error);
        
        // 隐藏加载状态
        const loadingOverlay = document.getElementById('loadingOverlay');
        if (loadingOverlay) {
            loadingOverlay.style.display = 'none';
        }
        
        alert('查看证据失败: ' + error.message);
    }
}

// 删除证据
async function deleteEvidence(id) {
    if (!confirm('确定要删除这个证据吗？')) {
        return;
    }

    const token = getToken();
    if (!token) {
        alert('请先登录');
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/evidence/${id}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (response.ok) {
            showMessage('证据删除成功', 'success');
            loadEvidenceList();
        } else {
            showMessage('证据删除失败', 'error');
        }
    } catch (error) {
        console.error('删除证据失败:', error);
        showMessage('删除证据失败: ' + error.message, 'error');
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function () {
    loadEvidenceList();
});
