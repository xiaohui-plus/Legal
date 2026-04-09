/**
 * 法律条文详情页 - 数据获取和渲染脚本
 * 修复版本：解决 API_BASE_URL 未定义的问题
 */

// ==================== 配置 ====================
// 根据环境设置 API 基础 URL
const API_BASE_URL = window.location.hostname === 'localhost'
    ? 'http://localhost:8001'
    : 'http://your-production-domain.com';  // 修改为你的生产域名

console.log('API_BASE_URL:', API_BASE_URL);

// ==================== URL 参数获取 ====================
function getUrlParams() {
    const params = new URLSearchParams(window.location.search);
    return {
        articleId: params.get('article_id'),
        lawName: params.get('law_name'),
        lawType: params.get('law_type') || 'original'
    };
}

// ==================== 数据获取 ====================
async function fetchLawDetail() {
    try {
        const { articleId, lawName } = getUrlParams();

        if (!articleId) {
            console.error('缺少 article_id 参数');
            showError('缺少必要参数');
            return;
        }

        // 构建 API URL
        let apiUrl = `${API_BASE_URL}/api/law-detail/${encodeURIComponent(articleId)}`;
        if (lawName) {
            apiUrl += `?law_name=${encodeURIComponent(lawName)}`;
        }

        console.log('获取详情数据:', apiUrl);

        // 显示加载状态
        showLoading(true);

        const response = await fetch(apiUrl, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const result = await response.json();
        console.log('详情数据:', result);

        showLoading(false);

        if (result.code === 200 && result.data) {
            renderLawDetail(result.data);
        } else {
            showError(result.message || '获取数据失败');
        }
    } catch (error) {
        console.error('获取详情失败:', error);
        showLoading(false);
        showError('无法连接到服务器，请检查网络连接');
    }
}

// ==================== 页面渲染 ====================
function renderLawDetail(data) {
    const { law, ai_analysis, usage_stats } = data;

    // 1. 更新页面标题
    if (law) {
        document.title = `${law.law_name} ${law.article_id}`;
        updatePageTitle(law);
        updateLawContent(law);
    }

    // 2. 更新 AI 分析面板
    if (ai_analysis) {
        updateAIAnalysis(ai_analysis);
    }

    // 3. 初始化使用热度图表
    if (usage_stats && usage_stats.usage_trend) {
        initUsageChart(usage_stats.usage_trend);
    }
}

// 更新页面标题
function updatePageTitle(law) {
    const navTitle = document.querySelector('nav .font-bold');
    if (navTitle) {
        navTitle.innerHTML = `
      <span class="px-2 py-0.5 bg-blue-600 text-white text-[10px] rounded">法规详情</span>
      <span class="font-bold text-slate-800">《${law.law_name}》 ${law.article_id}</span>
    `;
    }
}

// 更新法律条文内容
function updateLawContent(law) {
    const mainContent = document.querySelector('main .max-w-2xl');
    if (mainContent) {
        mainContent.innerHTML = `
      <div class="text-center mb-12">
        <h1 class="text-3xl font-bold text-slate-900 mb-4">${law.law_name}</h1>
        <div class="flex flex-wrap justify-center gap-4 text-sm text-slate-400">
          <span>[${law.effective_date}生效]</span>
          <span class="text-emerald-500 font-medium">${law.status}</span>
        </div>
      </div>
      <div class="space-y-12">
        <section class="relative">
          <div class="mb-4 flex items-center justify-between">
            <span class="text-blue-600 font-bold">${law.article_id}</span>
            <div class="flex gap-2">
              <button class="text-slate-400 hover:text-blue-600" onclick="copyToClipboard('${law.content}')">
                <span class="iconify" data-icon="solar:copy-linear"></span>
              </button>
            </div>
          </div>
          <div class="text-xl text-slate-800 leading-[1.8] bg-blue-50/30 p-8 rounded-2xl border border-blue-100">
            ${law.content}
          </div>
        </section>
      </div>
    `;
    }
}

// 更新 AI 分析
function updateAIAnalysis(aiAnalysis) {
    const aiPanel = document.querySelector('.ai-active');
    if (!aiPanel || !aiAnalysis.ai_summary) return;

    const summary = aiAnalysis.ai_summary;
    aiPanel.innerHTML = `
    <div class="absolute top-0 right-0 p-2">
      <span class="iconify text-blue-200" data-icon="solar:magic-stick-bold" data-width="48"></span>
    </div>
    <h3 class="font-bold text-blue-600 mb-4 flex items-center gap-2">
      <span class="iconify" data-icon="solar:stars-bold-duotone"></span> AI 智慧概括
    </h3>
    <div class="space-y-3 text-sm text-slate-600 leading-relaxed">
      <p><strong class="text-slate-900">核心原则：</strong> ${summary.core_principle}</p>
      <p><strong class="text-slate-900">关键要点：</strong> ${summary.key_points.join('、')}</p>
      <p><strong class="text-slate-900">风险分析：</strong> ${summary.risk_analysis}</p>
    </div>
    <button class="mt-4 w-full py-2 bg-blue-600 text-white rounded-lg text-xs font-bold">生成案情比对报告</button>
  `;
}

// ==================== 图表初始化 ====================
function initUsageChart(trendData) {
    const chartDom = document.getElementById('usageChart');
    if (!chartDom) {
        console.warn('图表容器不存在');
        return;
    }

    if (typeof echarts === 'undefined') {
        console.warn('ECharts 库未加载');
        return;
    }

    const myChart = echarts.init(chartDom);

    const years = trendData.map(item => item.year.toString());
    const counts = trendData.map(item => item.count);

    const option = {
        grid: { top: 10, bottom: 30, left: 30, right: 10 },
        xAxis: {
            type: 'category',
            data: years,
            axisTick: { show: false },
            axisLine: { lineStyle: { color: '#e2e8f0' } },
            axisLabel: { color: '#94a3b8', fontSize: 10 }
        },
        yAxis: {
            type: 'value',
            splitLine: { lineStyle: { type: 'dashed', color: '#f1f5f9' } },
            axisLabel: { color: '#94a3b8', fontSize: 10 }
        },
        series: [{
            data: counts,
            type: 'line',
            smooth: true,
            symbol: 'none',
            lineStyle: { color: '#3b82f6', width: 3 },
            areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: 'rgba(59, 130, 246, 0.2)' },
                    { offset: 1, color: 'rgba(59, 130, 246, 0)' }
                ])
            }
        }]
    };

    myChart.setOption(option);

    window.addEventListener('resize', () => myChart.resize());
}

// ==================== 辅助函数 ====================
function showLoading(show) {
    const loader = document.getElementById('loader');
    if (loader) {
        loader.style.display = show ? 'block' : 'none';
    }
}

function showError(message) {
    const errorDiv = document.getElementById('error-message');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
    } else {
        alert(message);
    }
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        alert('已复制到剪贴板');
    }).catch(err => {
        console.error('复制失败:', err);
    });
}

// ==================== 页面初始化 ====================
document.addEventListener('DOMContentLoaded', () => {
    console.log('页面加载完成，开始获取数据...');
    fetchLawDetail();
});
