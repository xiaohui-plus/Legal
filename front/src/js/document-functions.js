// 文书生成功能
// API_BASE_URL 从 config.js 中获取

// 生成文书（使用新的API端点）
async function generateDocument(type, data) {
    console.log('[generateDocument] 生成文书:', type, data);

    const token = localStorage.getItem('token') || localStorage.getItem('access_token');

    try {
        // 使用新的API端点: /api/v1/doc-gen/generate
        const response = await fetch(`${API_BASE_URL}/api/v1/doc-gen/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...(token && { 'Authorization': `Bearer ${token}` })
            },
            body: JSON.stringify({
                document_type: type,
                data: data
            })
        });

        const result = await response.json();
        console.log('[generateDocument] API响应:', result);

        if (response.ok && result.code === 200) {
            return result.data;
        } else {
            throw new Error(result.message || '文书生成失败');
        }
    } catch (error) {
        console.error('[generateDocument] 生成文书失败:', error);
        throw error;
    }
}

// 预览文书（不保存）
async function previewDocument(type, data) {
    console.log('[previewDocument] 预览文书:', type, data);

    const token = localStorage.getItem('token') || localStorage.getItem('access_token');

    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/document/preview`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...(token && { 'Authorization': `Bearer ${token}` })
            },
            body: JSON.stringify({
                document_type: type,
                data: data
            })
        });

        const result = await response.json();
        console.log('[previewDocument] API响应:', result);

        if (response.ok && result.code === 200) {
            return result.data;
        } else {
            throw new Error(result.message || '预览失败');
        }
    } catch (error) {
        console.error('[previewDocument] 预览失败:', error);
        throw error;
    }
}

// 转换表单数据为API格式
function convertToApiFormat(type, data) {
    // 根据文书类型转换字段名称
    const fieldMapping = {
        'rental_contract': {
            'lessor_name': 'lessor_name',
            'lessor_id': 'lessor_id',
            'lessor_address': 'lessor_address',
            'lessor_phone': 'lessor_phone',
            'lessee_name': 'lessee_name',
            'lessee_id': 'lessee_id',
            'lessee_address': 'lessee_address',
            'lessee_phone': 'lessee_phone',
            'property_address': 'property_address',
            'property_area': 'property_area',
            'property_type': 'property_type',
            'rent_amount': 'rent_amount',
            'rent_payment_method': 'rent_payment_method',
            'rent_payment_date': 'rent_payment_date',
            'deposit_amount': 'deposit_amount',
            'lease_start_date': 'lease_start_date',
            'lease_end_date': 'lease_end_date',
            'lease_duration': 'lease_duration',
            'utilities_responsibility': 'utilities_responsibility',
            'property_tax_responsibility': 'property_tax_responsibility',
            'sublease_allowed': 'sublease_allowed',
            'contract_date': 'contract_date',
            'property_structure': 'property_structure',
            'property_facilities': 'property_facilities',
            'maintenance_responsibility': 'maintenance_responsibility',
            'breach_penalty': 'breach_penalty',
            'special_agreement': 'special_agreement',
            'signing_location': 'signing_location'
        },
        'labor_contract': {
            'employer_name': 'employer_name',
            'employer_legal_representative': 'employer_legal_representative',
            'employer_address': 'employer_address',
            'employer_contact': 'employer_contact',
            'employee_name': 'employee_name',
            'employee_id': 'employee_id',
            'employee_address': 'employee_address',
            'employee_phone': 'employee_phone',
            'contract_type': 'contract_type',
            'contract_start_date': 'contract_start_date',
            'contract_end_date': 'contract_end_date',
            'job_position': 'job_position',
            'job_location': 'job_location',
            'job_description': 'job_description',
            'working_hours_type': 'working_hours_type',
            'working_hours_detail': 'working_hours_detail',
            'salary_amount': 'salary_amount',
            'salary_structure': 'salary_structure',
            'salary_payment_date': 'salary_payment_date',
            'social_insurance': 'social_insurance',
            'housing_fund': 'housing_fund',
            'probation_period': 'probation_period',
            'probation_salary': 'probation_salary',
            'labor_protection': 'labor_protection',
            'contract_date': 'contract_date'
        },
        'divorce_agreement': {
            'husband_name': 'husband_name',
            'husband_id': 'husband_id',
            'husband_birthdate': 'husband_birthdate',
            'husband_nationality': 'husband_nationality',
            'husband_address': 'husband_address',
            'husband_phone': 'husband_phone',
            'wife_name': 'wife_name',
            'wife_id': 'wife_id',
            'wife_birthdate': 'wife_birthdate',
            'wife_nationality': 'wife_nationality',
            'wife_address': 'wife_address',
            'wife_phone': 'wife_phone',
            'marriage_date': 'marriage_date',
            'marriage_registration_office': 'marriage_registration_office',
            'has_children': 'has_children',
            'children_info': 'children_info',
            'child_custody': 'child_custody',
            'child_support_amount': 'child_support_amount',
            'has_common_property': 'has_common_property',
            'real_estate_division': 'real_estate_division',
            'deposit_division': 'deposit_division',
            'has_common_debt': 'has_common_debt',
            'debt_division': 'debt_division',
            'agreement_date': 'agreement_date'
        },
        'will': {
            'testator_name': 'testator_name',
            'testator_id': 'testator_id',
            'testator_birthdate': 'testator_birthdate',
            'testator_nationality': 'testator_nationality',
            'testator_address': 'testator_address',
            'testator_phone': 'testator_phone',
            'testator_mental_state': 'testator_mental_state',
            'heirs_count': 'heirs_count',
            'heir_1_name': 'heir_1_name',
            'heir_1_id': 'heir_1_id',
            'heir_1_relationship': 'heir_1_relationship',
            'heir_1_address': 'heir_1_address',
            'heir_1_phone': 'heir_1_phone',
            'estate_description': 'estate_description',
            'witness_required': 'witness_required',
            'will_date': 'will_date',
            'signing_location': 'signing_location'
        }
    };

    const mapping = fieldMapping[type] || {};
    const apiData = {};

    // 转换字段名称并处理数据类型
    for (const [formField, value] of Object.entries(data)) {
        const apiField = mapping[formField] || formField;
        if (value !== null && value !== undefined && value !== '') {
            // 数字字段需要转换为number类型
            if (['property_area', 'rent_amount', 'deposit_amount', 'salary_amount', 'heirs_count', 'child_support_amount'].includes(apiField)) {
                apiData[apiField] = parseFloat(value);
            } else {
                apiData[apiField] = value;
            }
        }
    }

    return apiData;
}

// 直接生成文书（一步到位）
async function generateDocumentDirect(type, data) {
    console.log('[generateDocumentDirect] 直接生成文书:', type, data);

    const token = localStorage.getItem('token') || localStorage.getItem('access_token');

    // 转换字段名称以匹配后端API
    const apiData = convertToApiFormat(type, data);
    console.log('[generateDocumentDirect] 转换后的数据:', apiData);

    try {
        // 调用真实API
        const response = await fetch(`${API_BASE_URL}/api/v1/document/generate/direct`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...(token && { 'Authorization': `Bearer ${token}` })
            },
            body: JSON.stringify({
                document_type: type,
                data: apiData
            })
        });

        const result = await response.json();
        console.log('[generateDocumentDirect] API响应:', result);

        if (response.ok && result.code === 200) {
            return result.data;
        } else {
            // API调用失败，使用Mock数据
            console.warn('[generateDocumentDirect] API返回错误，使用Mock数据');
            return generateMockDocument(type, data);
        }
    } catch (error) {
        console.error('[generateDocumentDirect] API调用失败:', error);
        console.warn('[generateDocumentDirect] 使用Mock数据');
        // 返回Mock数据
        return generateMockDocument(type, data);
    }
}

// Mock文书生成（用于演示）
function generateMockDocument(type, data) {
    console.log('[generateMockDocument] 生成Mock文书:', type);

    const typeNames = {
        'rental_contract': '租赁合同',
        'labor_contract': '劳动合同',
        'divorce_agreement': '离婚协议',
        'will': '遗嘱'
    };

    const typeName = typeNames[type] || '文书';

    // 生成Mock内容
    let content = `${typeName}\n\n`;
    content += `生成时间：${new Date().toLocaleString('zh-CN')}\n\n`;
    content += `【注意】这是演示数据，实际使用时将调用后端API生成正式文书。\n\n`;
    content += `填写的信息：\n`;

    for (const [key, value] of Object.entries(data)) {
        if (value) {
            content += `- ${key}: ${value}\n`;
        }
    }

    content += `\n\n本文书由法智AI智能生成系统生成。`;

    // 返回Mock结果
    return {
        file_id: 'mock_' + Date.now(),
        content: content,
        document_type: type,
        created_at: new Date().toISOString(),
        download_urls: {
            txt: '#',
            docx: '#',
            pdf: '#'
        }
    };
}

// 下载文书
function downloadDocument(fileId, format = 'docx') {
    console.log('[downloadDocument] 下载文书:', fileId, format);

    // 检查是否是Mock数据
    if (fileId.startsWith('mock_')) {
        console.warn('[downloadDocument] Mock模式：无法下载演示数据');
        alert('演示模式：实际使用时将从服务器下载文书文件\n\n当前显示的是演示数据，需要后端API支持才能下载真实文件。');
        return;
    }

    const url = `${API_BASE_URL}/api/v1/doc-gen/download/${fileId}?format=${format}`;
    console.log('[downloadDocument] 下载URL:', url);
    window.open(url, '_blank');
}

// 预览文书
async function previewDocument(documentId) {
    const token = localStorage.getItem('token') || localStorage.getItem('access_token');
    if (!token) {
        // 游客模式：允许预览，不需要登录
        console.log('[previewDocument] 游客模式：允许预览');
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/documents/${documentId}`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (response.ok) {
            const document = await response.json();
            showDocumentPreview(document);
        } else {
            showMessage('获取文书失败', 'error');
        }
    } catch (error) {
        console.error('预览文书失败:', error);
        showMessage('预览文书失败: ' + error.message, 'error');
    }
}

// 显示文书预览
function showDocumentPreview(document) {
    const modal = showModal('文书预览', `
        <div class="document-preview">
            <h3>${document.title || '未命名文书'}</h3>
            <div class="document-content">${document.content || ''}</div>
        </div>
    `);
}

// 显示文书生成器界面
function showDocumentGenerator() {
    console.log('[showDocumentGenerator] 打开文书生成器');

    // 跳转到独立的文书生成页面
    window.location.href = 'legal-document-generator.html';
}

// 关闭文书生成器
function closeDocGenModal() {
    const modal = document.getElementById('docGenModal');
    if (modal) {
        modal.remove();
    }
}

// 选择文书类型
function selectDocType(type) {
    console.log('[selectDocType] ========== 开始 ==========');
    console.log('[selectDocType] 选择文书类型:', type);

    // 更新选中状态
    const allCards = document.querySelectorAll('.doc-type-card');
    console.log('[selectDocType] 找到卡片数量:', allCards.length);

    allCards.forEach(card => {
        card.classList.remove('selected');
    });

    const selectedCard = document.querySelector(`[data-type="${type}"]`);
    if (selectedCard) {
        selectedCard.classList.add('selected');
        console.log('[selectDocType] ✅ 已选中卡片');
    } else {
        console.error('[selectDocType] ❌ 未找到对应的卡片');
    }

    // 显示对应的表单
    const formContainer = document.getElementById('docFormContainer');
    if (!formContainer) {
        console.error('[selectDocType] ❌ 找不到表单容器 #docFormContainer');
        alert('错误：找不到表单容器，请刷新页面重试');
        return;
    }

    console.log('[selectDocType] ✅ 找到表单容器');
    console.log('[selectDocType] 当前display状态:', formContainer.style.display);
    console.log('[selectDocType] 当前innerHTML长度:', formContainer.innerHTML.length);

    // 根据类型生成不同的表单
    let formHTML = '';

    switch (type) {
        case 'rental_contract':
            formHTML = generateRentalContractForm();
            break;
        case 'labor_contract':
            formHTML = generateLaborContractForm();
            break;
        case 'divorce_agreement':
            formHTML = generateDivorceAgreementForm();
            break;
        case 'will':
            formHTML = generateWillForm();
            break;
        default:
            formHTML = '<p style="text-align: center; color: #6b7280; padding: 20px;">暂不支持该文书类型</p>';
    }

    if (!formHTML || formHTML.length === 0) {
        console.error('[selectDocType] ❌ 表单HTML为空');
        alert('错误：无法生成表单，请刷新页面重试');
        return;
    }

    console.log('[selectDocType] ✅ 获取到表单HTML，长度:', formHTML.length);

    // 先清空容器
    formContainer.innerHTML = '';
    console.log('[selectDocType] ✅ 已清空表单容器');

    // 插入新的表单HTML
    formContainer.innerHTML = formHTML;
    console.log('[selectDocType] ✅ 表单HTML已插入，新长度:', formContainer.innerHTML.length);

    // 显示表单容器 - 使用强制样式
    formContainer.style.cssText = `
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
        position: relative !important;
        min-height: 200px !important;
        margin-top: 20px !important;
        padding: 0 !important;
    `;
    console.log('[selectDocType] ✅ 设置display为block (强制)');
    console.log('[selectDocType] 新的display状态:', formContainer.style.display);

    // 滚动到表单位置
    setTimeout(() => {
        formContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }, 100);

    // 添加表单提交事件监听器
    setTimeout(() => {
        const form = document.getElementById('docGenForm');
        if (form) {
            console.log('[selectDocType] ✅ 找到表单元素，添加提交监听器');
            form.addEventListener('submit', function (event) {
                event.preventDefault();
                console.log('[selectDocType] 表单提交事件触发');
                handleDocGenSubmitNew(event, type);
            });
        } else {
            console.error('[selectDocType] ❌ 找不到表单元素 #docGenForm');
            console.error('[selectDocType] formContainer.innerHTML:', formContainer.innerHTML.substring(0, 200));
        }
        console.log('[selectDocType] ========== 结束 ==========');
    }, 150);
}


// 生成租赁合同表单
function generateRentalContractForm() {
    return `
        <h3 style="font-size: 18px; font-weight: 600; color: #1f2937; margin-bottom: 20px;">填写租赁合同信息</h3>
        <form id="docGenForm">
            <!-- 出租方信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">出租方信息</h4>
                <div class="form-group">
                    <label class="form-label">出租方姓名/名称 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lessor_name" class="form-input" required placeholder="张三">
                </div>
                <div class="form-group">
                    <label class="form-label">身份证号/统一社会信用代码 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lessor_id" class="form-input" required placeholder="110101199001011234">
                </div>
                <div class="form-group">
                    <label class="form-label">联系地址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lessor_address" class="form-input" required placeholder="北京市朝阳区XX路XX号">
                </div>
                <div class="form-group">
                    <label class="form-label">联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="lessor_phone" class="form-input" required placeholder="13800138000">
                </div>
            </div>

            <!-- 承租方信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">承租方信息</h4>
                <div class="form-group">
                    <label class="form-label">承租方姓名/名称 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lessee_name" class="form-input" required placeholder="李四">
                </div>
                <div class="form-group">
                    <label class="form-label">身份证号/统一社会信用代码 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lessee_id" class="form-input" required placeholder="110101199002021234">
                </div>
                <div class="form-group">
                    <label class="form-label">联系地址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lessee_address" class="form-input" required placeholder="北京市海淀区XX路XX号">
                </div>
                <div class="form-group">
                    <label class="form-label">联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="lessee_phone" class="form-input" required placeholder="13900139000">
                </div>
            </div>

            <!-- 房屋信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">房屋信息</h4>
                <div class="form-group">
                    <label class="form-label">房屋地址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="property_address" class="form-input" required placeholder="北京市朝阳区XX小区X号楼X单元XXX室">
                </div>
                <div class="form-group">
                    <label class="form-label">房屋面积（平方米） <span style="color: #ef4444;">*</span></label>
                    <input type="number" step="0.1" name="property_area" class="form-input" required placeholder="80.5">
                </div>
                <div class="form-group">
                    <label class="form-label">房屋用途 <span style="color: #ef4444;">*</span></label>
                    <select name="property_type" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="住宅">住宅</option>
                        <option value="商业">商业</option>
                        <option value="办公">办公</option>
                        <option value="其他">其他</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">房屋结构</label>
                    <input type="text" name="property_structure" class="form-input" placeholder="三室两厅一卫（选填）">
                </div>
            </div>

            <!-- 租赁条款 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">租赁条款</h4>
                <div class="form-group">
                    <label class="form-label">月租金（元） <span style="color: #ef4444;">*</span></label>
                    <input type="number" name="rent_amount" class="form-input" required placeholder="5000">
                </div>
                <div class="form-group">
                    <label class="form-label">租金支付方式 <span style="color: #ef4444;">*</span></label>
                    <select name="rent_payment_method" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="月付">月付</option>
                        <option value="季付">季付</option>
                        <option value="半年付">半年付</option>
                        <option value="年付">年付</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">租金支付日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="rent_payment_date" class="form-input" required placeholder="每月5日前">
                </div>
                <div class="form-group">
                    <label class="form-label">押金金额（元） <span style="color: #ef4444;">*</span></label>
                    <input type="number" name="deposit_amount" class="form-input" required placeholder="5000">
                </div>
                <div class="form-group">
                    <label class="form-label">租赁开始日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lease_start_date" class="form-input" required placeholder="2026年3月1日">
                </div>
                <div class="form-group">
                    <label class="form-label">租赁结束日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lease_end_date" class="form-input" required placeholder="2027年2月28日">
                </div>
                <div class="form-group">
                    <label class="form-label">租赁期限 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="lease_duration" class="form-input" required placeholder="一年">
                </div>
            </div>

            <!-- 其他条款 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">其他条款</h4>
                <div class="form-group">
                    <label class="form-label">水电费承担方 <span style="color: #ef4444;">*</span></label>
                    <select name="utilities_responsibility" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="承租方承担">承租方承担</option>
                        <option value="出租方承担">出租方承担</option>
                        <option value="双方协商">双方协商</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">物业费承担方 <span style="color: #ef4444;">*</span></label>
                    <select name="property_tax_responsibility" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="承租方承担">承租方承担</option>
                        <option value="出租方承担">出租方承担</option>
                        <option value="双方协商">双方协商</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">是否允许转租 <span style="color: #ef4444;">*</span></label>
                    <select name="sublease_allowed" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="不允许">不允许</option>
                        <option value="经出租方同意后可以">经出租方同意后可以</option>
                        <option value="允许">允许</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">合同签订日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="contract_date" class="form-input" required placeholder="2026年2月1日">
                </div>
                <div class="form-group">
                    <label class="form-label">特殊约定</label>
                    <textarea name="special_agreement" class="form-input form-textarea" placeholder="请输入特殊约定事项（选填）"></textarea>
                </div>
            </div>

            <button type="submit" class="login-btn">
                🚀 生成租赁合同
            </button>
        </form>
    `;
}

// 生成劳动合同表单
function generateLaborContractForm() {
    return `
        <h3 style="font-size: 18px; font-weight: 600; color: #1f2937; margin-bottom: 20px;">填写劳动合同信息</h3>
        <form id="docGenForm">
            <!-- 用人单位信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">用人单位信息</h4>
                <div class="form-group">
                    <label class="form-label">用人单位名称 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="employer_name" class="form-input" required placeholder="北京XX科技有限公司">
                </div>
                <div class="form-group">
                    <label class="form-label">法定代表人 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="employer_legal_representative" class="form-input" required placeholder="张三">
                </div>
                <div class="form-group">
                    <label class="form-label">用人单位地址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="employer_address" class="form-input" required placeholder="北京市朝阳区XX路XX号">
                </div>
                <div class="form-group">
                    <label class="form-label">联系方式 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="employer_contact" class="form-input" required placeholder="010-12345678">
                </div>
            </div>

            <!-- 劳动者信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">劳动者信息</h4>
                <div class="form-group">
                    <label class="form-label">劳动者姓名 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="employee_name" class="form-input" required placeholder="李四">
                </div>
                <div class="form-group">
                    <label class="form-label">身份证号 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="employee_id" class="form-input" required placeholder="110101199001011234">
                </div>
                <div class="form-group">
                    <label class="form-label">住址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="employee_address" class="form-input" required placeholder="北京市海淀区XX路XX号XX室">
                </div>
                <div class="form-group">
                    <label class="form-label">联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="employee_phone" class="form-input" required placeholder="13800138000">
                </div>
            </div>

            <!-- 合同期限 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">合同期限</h4>
                <div class="form-group">
                    <label class="form-label">合同类型 <span style="color: #ef4444;">*</span></label>
                    <select name="contract_type" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="固定期限">固定期限</option>
                        <option value="无固定期限">无固定期限</option>
                        <option value="以完成一定工作任务为期限">以完成一定工作任务为期限</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">合同开始日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="contract_start_date" class="form-input" required placeholder="2026年3月1日">
                </div>
            </div>

            <!-- 工作内容 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">工作内容</h4>
                <div class="form-group">
                    <label class="form-label">工作岗位 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="job_position" class="form-input" required placeholder="软件工程师">
                </div>
                <div class="form-group">
                    <label class="form-label">工作地点 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="job_location" class="form-input" required placeholder="北京市朝阳区XX路XX号">
                </div>
                <div class="form-group">
                    <label class="form-label">工作内容 <span style="color: #ef4444;">*</span></label>
                    <textarea name="job_description" class="form-input form-textarea" required placeholder="负责公司软件产品的开发、测试和维护工作"></textarea>
                </div>
            </div>

            <!-- 工作时间 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">工作时间</h4>
                <div class="form-group">
                    <label class="form-label">工作时间制度 <span style="color: #ef4444;">*</span></label>
                    <select name="working_hours_type" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="标准工时制">标准工时制</option>
                        <option value="综合计算工时制">综合计算工时制</option>
                        <option value="不定时工作制">不定时工作制</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">工作时间详情 <span style="color: #ef4444;">*</span></label>
                    <textarea name="working_hours_detail" class="form-input form-textarea" required placeholder="每周工作5天，每天工作8小时"></textarea>
                </div>
            </div>

            <!-- 劳动报酬 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">劳动报酬</h4>
                <div class="form-group">
                    <label class="form-label">月工资金额（元） <span style="color: #ef4444;">*</span></label>
                    <input type="number" name="salary_amount" class="form-input" required placeholder="15000">
                </div>
                <div class="form-group">
                    <label class="form-label">工资构成 <span style="color: #ef4444;">*</span></label>
                    <textarea name="salary_structure" class="form-input form-textarea" required placeholder="基本工资10000元，绩效工资3000元"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">工资发放日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="salary_payment_date" class="form-input" required placeholder="每月15日">
                </div>
            </div>

            <!-- 社会保险 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">社会保险</h4>
                <div class="form-group">
                    <label class="form-label">社会保险约定 <span style="color: #ef4444;">*</span></label>
                    <textarea name="social_insurance" class="form-input form-textarea" required placeholder="用人单位和劳动者依法参加社会保险"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">住房公积金约定 <span style="color: #ef4444;">*</span></label>
                    <textarea name="housing_fund" class="form-input form-textarea" required placeholder="用人单位和劳动者依法缴纳住房公积金"></textarea>
                </div>
            </div>

            <!-- 试用期 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">试用期</h4>
                <div class="form-group">
                    <label class="form-label">试用期期限 <span style="color: #ef4444;">*</span></label>
                    <select name="probation_period" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="无试用期">无试用期</option>
                        <option value="1个月">1个月</option>
                        <option value="2个月">2个月</option>
                        <option value="3个月">3个月</option>
                        <option value="6个月">6个月</option>
                    </select>
                </div>
            </div>

            <!-- 其他 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">其他</h4>
                <div class="form-group">
                    <label class="form-label">劳动保护和条件 <span style="color: #ef4444;">*</span></label>
                    <textarea name="labor_protection" class="form-input form-textarea" required placeholder="用人单位为劳动者提供符合国家规定的劳动安全卫生条件"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">合同签订日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="contract_date" class="form-input" required placeholder="2026年2月1日">
                </div>
            </div>

            <button type="submit" class="login-btn">
                🚀 生成劳动合同
            </button>
        </form>
    `;
}

// 生成离婚协议表单
function generateDivorceAgreementForm() {
    return `
        <h3 style="font-size: 18px; font-weight: 600; color: #1f2937; margin-bottom: 20px;">填写离婚协议信息</h3>
        <form id="docGenForm">
            <!-- 男方信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">男方信息</h4>
                <div class="form-group">
                    <label class="form-label">姓名 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="husband_name" class="form-input" required placeholder="张三">
                </div>
                <div class="form-group">
                    <label class="form-label">身份证号 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="husband_id" class="form-input" required placeholder="110101198001011234">
                </div>
                <div class="form-group">
                    <label class="form-label">出生日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="husband_birthdate" class="form-input" required placeholder="1980年1月1日">
                </div>
                <div class="form-group">
                    <label class="form-label">民族 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="husband_nationality" class="form-input" required placeholder="汉族">
                </div>
                <div class="form-group">
                    <label class="form-label">住址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="husband_address" class="form-input" required placeholder="北京市朝阳区XX路XX号XX室">
                </div>
                <div class="form-group">
                    <label class="form-label">联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="husband_phone" class="form-input" required placeholder="13800138000">
                </div>
            </div>

            <!-- 女方信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">女方信息</h4>
                <div class="form-group">
                    <label class="form-label">姓名 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="wife_name" class="form-input" required placeholder="李四">
                </div>
                <div class="form-group">
                    <label class="form-label">身份证号 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="wife_id" class="form-input" required placeholder="110101198002021234">
                </div>
                <div class="form-group">
                    <label class="form-label">出生日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="wife_birthdate" class="form-input" required placeholder="1980年2月2日">
                </div>
                <div class="form-group">
                    <label class="form-label">民族 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="wife_nationality" class="form-input" required placeholder="汉族">
                </div>
                <div class="form-group">
                    <label class="form-label">住址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="wife_address" class="form-input" required placeholder="北京市海淀区XX路XX号XX室">
                </div>
                <div class="form-group">
                    <label class="form-label">联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="wife_phone" class="form-input" required placeholder="13900139000">
                </div>
            </div>

            <!-- 婚姻信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">婚姻信息</h4>
                <div class="form-group">
                    <label class="form-label">结婚日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="marriage_date" class="form-input" required placeholder="2010年5月20日">
                </div>
                <div class="form-group">
                    <label class="form-label">结婚登记机关 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="marriage_registration_office" class="form-input" required placeholder="北京市朝阳区民政局">
                </div>
            </div>

            <!-- 子女抚养 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">子女抚养</h4>
                <div class="form-group">
                    <label class="form-label">是否有子女 <span style="color: #ef4444;">*</span></label>
                    <select name="has_children" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="有">有</option>
                        <option value="无">无</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">子女信息</label>
                    <textarea name="children_info" class="form-input form-textarea" placeholder="如有子女，请填写子女姓名、出生日期等信息（选填）"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">抚养权归属</label>
                    <textarea name="child_custody" class="form-input form-textarea" placeholder="如有子女，请说明抚养权归属（选填）"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">抚养费金额（元/月）</label>
                    <input type="number" name="child_support_amount" class="form-input" placeholder="如有子女，请填写抚养费金额（选填）">
                </div>
            </div>

            <!-- 财产分割 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">财产分割</h4>
                <div class="form-group">
                    <label class="form-label">是否有共同财产 <span style="color: #ef4444;">*</span></label>
                    <select name="has_common_property" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="有">有</option>
                        <option value="无">无</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">不动产分割</label>
                    <textarea name="real_estate_division" class="form-input form-textarea" placeholder="如有共同财产，请说明不动产分割方案（选填）"></textarea>
                </div>
                <div class="form-group">
                    <label class="form-label">存款分割</label>
                    <textarea name="deposit_division" class="form-input form-textarea" placeholder="如有共同财产，请说明存款分割方案（选填）"></textarea>
                </div>
            </div>

            <!-- 债务处理 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">债务处理</h4>
                <div class="form-group">
                    <label class="form-label">是否有共同债务 <span style="color: #ef4444;">*</span></label>
                    <select name="has_common_debt" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="有">有</option>
                        <option value="无">无</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">债务处理方案</label>
                    <textarea name="debt_division" class="form-input form-textarea" placeholder="如有共同债务，请说明债务处理方案（选填）"></textarea>
                </div>
            </div>

            <!-- 签署信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">签署信息</h4>
                <div class="form-group">
                    <label class="form-label">协议签订日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="agreement_date" class="form-input" required placeholder="2026年2月1日">
                </div>
            </div>

            <button type="submit" class="login-btn">
                🚀 生成离婚协议
            </button>
        </form>
    `;
}

// 生成遗嘱表单
function generateWillForm() {
    return `
        <h3 style="font-size: 18px; font-weight: 600; color: #1f2937; margin-bottom: 20px;">填写遗嘱信息</h3>
        <form id="docGenForm">
            <!-- 立遗嘱人信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">立遗嘱人信息</h4>
                <div class="form-group">
                    <label class="form-label">姓名 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="testator_name" class="form-input" required placeholder="张三">
                </div>
                <div class="form-group">
                    <label class="form-label">身份证号 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="testator_id" class="form-input" required placeholder="110101195001011234">
                </div>
                <div class="form-group">
                    <label class="form-label">出生日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="testator_birthdate" class="form-input" required placeholder="1950年1月1日">
                </div>
                <div class="form-group">
                    <label class="form-label">民族 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="testator_nationality" class="form-input" required placeholder="汉族">
                </div>
                <div class="form-group">
                    <label class="form-label">住址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="testator_address" class="form-input" required placeholder="北京市朝阳区XX路XX号XX室">
                </div>
                <div class="form-group">
                    <label class="form-label">联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="testator_phone" class="form-input" required placeholder="13800138000">
                </div>
                <div class="form-group">
                    <label class="form-label">精神状态声明 <span style="color: #ef4444;">*</span></label>
                    <textarea name="testator_mental_state" class="form-input form-textarea" required placeholder="本人神智清醒，具有完全民事行为能力"></textarea>
                </div>
            </div>

            <!-- 继承人信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">继承人信息</h4>
                <div class="form-group">
                    <label class="form-label">继承人数量 <span style="color: #ef4444;">*</span></label>
                    <input type="number" name="heirs_count" class="form-input" required placeholder="2" min="1">
                </div>
                <div class="form-group">
                    <label class="form-label">第一继承人姓名 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="heir_1_name" class="form-input" required placeholder="张小明">
                </div>
                <div class="form-group">
                    <label class="form-label">第一继承人身份证号 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="heir_1_id" class="form-input" required placeholder="110101198001011234">
                </div>
                <div class="form-group">
                    <label class="form-label">第一继承人与立遗嘱人关系 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="heir_1_relationship" class="form-input" required placeholder="儿子">
                </div>
                <div class="form-group">
                    <label class="form-label">第一继承人住址 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="heir_1_address" class="form-input" required placeholder="北京市海淀区XX路XX号XX室">
                </div>
                <div class="form-group">
                    <label class="form-label">第一继承人联系电话 <span style="color: #ef4444;">*</span></label>
                    <input type="tel" name="heir_1_phone" class="form-input" required placeholder="13900139000">
                </div>
            </div>

            <!-- 遗产分配 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">遗产分配</h4>
                <div class="form-group">
                    <label class="form-label">遗产概述 <span style="color: #ef4444;">*</span></label>
                    <textarea name="estate_description" class="form-input form-textarea" required placeholder="本人名下所有财产，包括但不限于房产、存款、股票、车辆等"></textarea>
                </div>
            </div>

            <!-- 见证人 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">见证人</h4>
                <div class="form-group">
                    <label class="form-label">是否有见证人 <span style="color: #ef4444;">*</span></label>
                    <select name="witness_required" class="form-input" required>
                        <option value="">请选择</option>
                        <option value="是">是</option>
                        <option value="否">否</option>
                    </select>
                </div>
            </div>

            <!-- 签署信息 -->
            <div style="background: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 20px;">
                <h4 style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">签署信息</h4>
                <div class="form-group">
                    <label class="form-label">遗嘱订立日期 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="will_date" class="form-input" required placeholder="2026年2月1日">
                </div>
                <div class="form-group">
                    <label class="form-label">订立地点 <span style="color: #ef4444;">*</span></label>
                    <input type="text" name="signing_location" class="form-input" required placeholder="北京市朝阳区XX路XX号">
                </div>
            </div>

            <button type="submit" class="login-btn">
                🚀 生成遗嘱
            </button>
        </form>
    `;
}

// 处理文书生成提交
// 处理文书生成提交
async function handleDocGenSubmit(event, type) {
    event.preventDefault();

    console.log('[handleDocGenSubmit] 提交文书生成:', type);

    const form = event.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());

    console.log('[handleDocGenSubmit] 表单数据:', data);

    // 显示加载状态
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span style="display: inline-block; width: 16px; height: 16px; border: 2px solid rgba(255,255,255,0.3); border-top-color: white; border-radius: 50%; animation: spin 0.8s linear infinite;"></span> 生成中...';

    try {
        // 使用直接生成API（一步到位）
        const result = await generateDocumentDirect(type, data);

        console.log('[handleDocGenSubmit] 生成结果:', result);

        // 显示成功消息和下载选项
        showDocGenSuccess(result);

        // 恢复按钮状态
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;

    } catch (error) {
        console.error('[handleDocGenSubmit] 错误:', error);
        showDocGenMessage('生成失败: ' + error.message, 'error');
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
    }
}

// 显示生成成功界面（带下载选项）
function showDocGenSuccess(result) {
    const messageDiv = document.getElementById('docGenMessage');
    if (!messageDiv) return;

    const { file_id, content, download_urls } = result;
    const isMock = file_id && file_id.startsWith('mock_');

    messageDiv.innerHTML = `
        <div style="background: #d1fae5; border: 2px solid #6ee7b7; border-radius: 12px; padding: 20px; margin-top: 20px;">
            ${isMock ? `
            <div style="background: #fef3c7; border: 1px solid #fbbf24; border-radius: 8px; padding: 12px; margin-bottom: 16px;">
                <div style="display: flex; align-items: center; gap: 8px; color: #92400e; font-size: 13px;">
                    <span style="font-size: 18px;">ℹ️</span>
                    <div>
                        <strong>演示模式</strong><br>
                        当前显示的是演示数据。实际使用时将调用后端API生成正式文书。
                    </div>
                </div>
            </div>
            ` : ''}
            
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
                <span style="font-size: 32px;">✅</span>
                <div>
                    <div style="font-size: 18px; font-weight: 700; color: #065f46; margin-bottom: 4px;">
                        文书生成成功！
                    </div>
                    <div style="font-size: 14px; color: #047857;">
                        文件ID: ${file_id}
                    </div>
                </div>
            </div>

            <!-- 预览内容 -->
            <div style="background: white; border: 1px solid #d1fae5; border-radius: 8px; padding: 16px; margin-bottom: 16px; max-height: 200px; overflow-y: auto;">
                <div style="font-size: 13px; color: #374151; white-space: pre-wrap; font-family: monospace;">
                    ${content ? content.substring(0, 500) + (content.length > 500 ? '...' : '') : '预览不可用'}
                </div>
            </div>

            <!-- 下载按钮 -->
            <div style="display: flex; gap: 12px; flex-wrap: wrap;">
                <button onclick="downloadDocument('${file_id}', 'txt')" style="flex: 1; min-width: 120px; padding: 12px 20px; background: #3b82f6; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.2s;">
                    📄 下载TXT
                </button>
                <button onclick="downloadDocument('${file_id}', 'docx')" style="flex: 1; min-width: 120px; padding: 12px 20px; background: #2563eb; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.2s;">
                    📘 下载DOCX
                </button>
                <button onclick="downloadDocument('${file_id}', 'pdf')" style="flex: 1; min-width: 120px; padding: 12px 20px; background: #1e40af; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.2s;">
                    📕 下载PDF
                </button>
            </div>

            <!-- 关闭按钮 -->
            <button onclick="closeDocGenModal()" style="width: 100%; margin-top: 12px; padding: 10px; background: #f3f4f6; color: #374151; border: 1px solid #e5e7eb; border-radius: 8px; font-size: 14px; font-weight: 500; cursor: pointer;">
                关闭
            </button>
        </div>
    `;
}


// 显示文书生成消息
function showDocGenMessage(message, type) {
    const messageDiv = document.getElementById('docGenMessage');
    if (!messageDiv) return;

    const colors = {
        success: { bg: '#d1fae5', border: '#6ee7b7', text: '#065f46', icon: '✅' },
        error: { bg: '#fee2e2', border: '#fca5a5', text: '#991b1b', icon: '❌' },
        info: { bg: '#dbeafe', border: '#93c5fd', text: '#1e40af', icon: 'ℹ️' }
    };
    const color = colors[type] || colors.info;

    messageDiv.innerHTML = `
        <div style="background: ${color.bg}; border: 2px solid ${color.border}; border-radius: 10px; padding: 15px; display: flex; align-items: center; gap: 12px;">
            <span style="font-size: 24px;">${color.icon}</span>
            <div style="font-size: 14px; font-weight: 600; color: ${color.text};">
                ${message}
            </div>
        </div>
    `;
}


// 显示生成成功界面（带下载选项）
function showDocGenSuccess(result) {
    const messageDiv = document.getElementById('docGenMessage');
    if (!messageDiv) return;

    const { file_id, content, download_urls } = result;

    messageDiv.innerHTML = `
        <div style="background: #d1fae5; border: 2px solid #6ee7b7; border-radius: 12px; padding: 20px; margin-top: 20px;">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
                <span style="font-size: 32px;">✅</span>
                <div>
                    <div style="font-size: 18px; font-weight: 700; color: #065f46; margin-bottom: 4px;">
                        文书生成成功！
                    </div>
                    <div style="font-size: 14px; color: #047857;">
                        文件ID: ${file_id}
                    </div>
                </div>
            </div>
            
            <!-- 预览内容 -->
            <div style="background: white; border: 1px solid #d1fae5; border-radius: 8px; padding: 16px; margin-bottom: 16px; max-height: 200px; overflow-y: auto;">
                <div style="font-size: 13px; color: #374151; white-space: pre-wrap; font-family: monospace;">
                    ${content ? content.substring(0, 500) + (content.length > 500 ? '...' : '') : '预览不可用'}
                </div>
            </div>
            
            <!-- 下载按钮 -->
            <div style="display: flex; gap: 12px; flex-wrap: wrap;">
                <button onclick="downloadDocument('${file_id}', 'txt')" style="flex: 1; min-width: 120px; padding: 12px 20px; background: #3b82f6; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.2s;">
                    📄 下载TXT
                </button>
                <button onclick="downloadDocument('${file_id}', 'docx')" style="flex: 1; min-width: 120px; padding: 12px 20px; background: #2563eb; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.2s;">
                    📘 下载DOCX
                </button>
                <button onclick="downloadDocument('${file_id}', 'pdf')" style="flex: 1; min-width: 120px; padding: 12px 20px; background: #1e40af; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; transition: all 0.2s;">
                    📕 下载PDF
                </button>
            </div>
            
            <!-- 关闭按钮 -->
            <button onclick="closeDocGenModal()" style="width: 100%; margin-top: 12px; padding: 10px; background: #f3f4f6; color: #374151; border: 1px solid #e5e7eb; border-radius: 8px; font-size: 14px; font-weight: 500; cursor: pointer;">
                关闭
            </button>
        </div>
    `;
}

// 重写handleDocGenSubmit以使用新API
async function handleDocGenSubmitNew(event, type) {
    event.preventDefault();

    console.log('[handleDocGenSubmit] 提交文书生成:', type);

    const form = event.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());

    console.log('[handleDocGenSubmit] 表单数据:', data);

    // 显示加载状态
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span style="display: inline-block; width: 16px; height: 16px; border: 2px solid rgba(255,255,255,0.3); border-top-color: white; border-radius: 50%; animation: spin 0.8s linear infinite;"></span> 生成中...';

    try {
        // 使用直接生成API（一步到位）
        const result = await generateDocumentDirect(type, data);

        console.log('[handleDocGenSubmit] 生成结果:', result);

        // 显示成功消息和下载选项
        showDocGenSuccess(result);

        // 恢复按钮状态
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;

    } catch (error) {
        console.error('[handleDocGenSubmit] 错误:', error);
        showDocGenMessage('生成失败: ' + error.message, 'error');
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
    }
}
