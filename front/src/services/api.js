// API服务

import { API_BASE_URL, API_ENDPOINTS, API_TIMEOUT } from '../config/api.js';
import { getDeviceFingerprint } from './storage.js';

/**
 * 发送API请求
 * @param {string} url - 请求URL
 * @param {object} options - 请求选项
 * @returns {Promise} 请求结果
 */
async function fetchApi(url, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), API_TIMEOUT);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.message || `请求失败: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === 'AbortError') {
      throw new Error('请求超时');
    }
    throw error;
  }
}

/**
 * 获取认证头
 * @returns {object} 认证头
 */
function getAuthHeaders() {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

/**
 * 构建完整的API URL
 * @param {string} endpoint - API端点
 * @param {object} params - URL参数
 * @returns {string} 完整的API URL
 */
function buildUrl(endpoint, params = {}) {
  const url = new URL(`${API_BASE_URL}${endpoint}`);
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      url.searchParams.append(key, value);
    }
  });
  return url.toString();
}

// 证据相关API
export const evidenceApi = {
  /**
   * 上传证据
   * @param {FormData} formData - 表单数据
   * @returns {Promise} 上传结果
   */
  upload: async (formData) => {
    const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.evidence.upload}`, {
      method: 'POST',
      body: formData,
      headers: {
        ...getAuthHeaders(),
      },
    });
    return await response.json();
  },

  /**
   * 获取证据列表
   * @param {string} caseId - 案件ID
   * @returns {Promise} 证据列表
   */
  list: async (caseId) => {
    const deviceFingerprint = await getDeviceFingerprint();
    const params = deviceFingerprint ? { device_fingerprint: deviceFingerprint } : {};
    const url = buildUrl(`${API_ENDPOINTS.evidence.list}/${caseId}`, params);
    return await fetchApi(url, {
      headers: getAuthHeaders(),
    });
  },

  /**
   * 获取证据预览
   * @param {string} evidenceId - 证据ID
   * @returns {Promise} 证据预览
   */
  preview: async (evidenceId) => {
    const deviceFingerprint = await getDeviceFingerprint();
    const params = deviceFingerprint ? { device_fingerprint: deviceFingerprint } : {};
    const url = buildUrl(`${API_ENDPOINTS.evidence.preview}/${evidenceId}`, params);
    return await fetchApi(url, {
      headers: getAuthHeaders(),
    });
  },

  /**
   * 删除证据
   * @param {string} evidenceId - 证据ID
   * @returns {Promise} 删除结果
   */
  delete: async (evidenceId) => {
    const deviceFingerprint = await getDeviceFingerprint();
    const params = deviceFingerprint ? { device_fingerprint: deviceFingerprint } : {};
    const url = buildUrl(`${API_ENDPOINTS.evidence.delete}/${evidenceId}`, params);
    return await fetchApi(url, {
      method: 'DELETE',
      headers: getAuthHeaders(),
    });
  },

  /**
   * 分析证据
   * @param {string} evidenceId - 证据ID
   * @param {object} data - 分析数据
   * @returns {Promise} 分析结果
   */
  analyze: async (evidenceId, data = {}) => {
    const deviceFingerprint = await getDeviceFingerprint();
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidence.analyze}/${evidenceId}`, {
      method: 'POST',
      body: JSON.stringify({ ...data, device_fingerprint: deviceFingerprint }),
      headers: getAuthHeaders(),
    });
  },

  /**
   * 获取AI分析结果
   * @param {string} evidenceId - 证据ID
   * @returns {Promise} AI分析结果
   */
  aiAnalysis: async (evidenceId) => {
    const deviceFingerprint = await getDeviceFingerprint();
    const params = deviceFingerprint ? { device_fingerprint: deviceFingerprint } : {};
    const url = buildUrl(`${API_ENDPOINTS.evidence.aiAnalysis}/${evidenceId}`, params);
    return await fetchApi(url, {
      headers: getAuthHeaders(),
    });
  },

  /**
   * 更新证据时间
   * @param {string} evidenceId - 证据ID
   * @param {object} data - 更新数据
   * @returns {Promise} 更新结果
   */
  updateTime: async (evidenceId, data) => {
    const deviceFingerprint = await getDeviceFingerprint();
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidence.updateTime}/${evidenceId}`, {
      method: 'PUT',
      body: JSON.stringify({ ...data, device_fingerprint: deviceFingerprint }),
      headers: getAuthHeaders(),
    });
  },
};

// 证据链相关API
export const evidenceChainApi = {
  /**
   * 构建证据链
   * @param {string} caseId - 案件ID
   * @returns {Promise} 构建结果
   */
  build: async (caseId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidenceChain.build}/${caseId}`, {
      method: 'POST',
      headers: getAuthHeaders(),
    });
  },

  /**
   * 获取时序图
   * @param {string} caseId - 案件ID
   * @returns {Promise} 时序图数据
   */
  timeline: async (caseId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidenceChain.timeline}/${caseId}`, {
      headers: getAuthHeaders(),
    });
  },

  /**
   * 获取关系图谱
   * @param {string} caseId - 案件ID
   * @returns {Promise} 关系图谱数据
   */
  graph: async (caseId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidenceChain.graph}/${caseId}`, {
      headers: getAuthHeaders(),
    });
  },

  /**
   * 评估证据链完整性
   * @param {string} caseId - 案件ID
   * @returns {Promise} 评估结果
   */
  evaluate: async (caseId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidenceChain.evaluate}/${caseId}`, {
      method: 'POST',
      headers: getAuthHeaders(),
    });
  },
};

// 证据效力相关API
export const evidenceValidityApi = {
  /**
   * 评估单个证据效力
   * @param {string} evidenceId - 证据ID
   * @returns {Promise} 评估结果
   */
  assess: async (evidenceId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidenceValidity.assess}/${evidenceId}`, {
      method: 'POST',
      headers: getAuthHeaders(),
    });
  },

  /**
   * 批量评估证据效力
   * @param {string} caseId - 案件ID
   * @returns {Promise} 评估结果
   */
  assessBatch: async (caseId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.evidenceValidity.assessBatch}/${caseId}`, {
      method: 'POST',
      headers: getAuthHeaders(),
    });
  },
};

// 胜诉概率相关API
export const winProbabilityApi = {
  /**
   * 评估胜诉概率
   * @param {string} caseId - 案件ID
   * @param {object} data - 评估数据
   * @returns {Promise} 评估结果
   */
  assess: async (caseId, data = {}) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.winProbability.assess}/${caseId}`, {
      method: 'POST',
      body: JSON.stringify(data),
      headers: getAuthHeaders(),
    });
  },

  /**
   * 获取胜诉概率雷达图
   * @param {string} caseId - 案件ID
   * @returns {Promise} 雷达图数据
   */
  radar: async (caseId) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.winProbability.radar}/${caseId}`, {
      headers: getAuthHeaders(),
    });
  },
};

// AI相关API
export const aiApi = {
  /**
   * 语音转文字
   * @param {FormData} formData - 表单数据
   * @returns {Promise} 转换结果
   */
  asr: async (formData) => {
    const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.ai.asr}`, {
      method: 'POST',
      body: formData,
      headers: {
        ...getAuthHeaders(),
      },
    });
    return await response.json();
  },

  /**
   * 分析证据图片
   * @param {FormData} formData - 表单数据
   * @returns {Promise} 分析结果
   */
  analyzeEvidenceImage: async (formData) => {
    const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.ai.analyzeEvidenceImage}`, {
      method: 'POST',
      body: formData,
      headers: {
        ...getAuthHeaders(),
      },
    });
    return await response.json();
  },

  /**
   * 从图片提取文本
   * @param {FormData} formData - 表单数据
   * @returns {Promise} 提取结果
   */
  extractTextFromImage: async (formData) => {
    const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.ai.extractTextFromImage}`, {
      method: 'POST',
      body: formData,
      headers: {
        ...getAuthHeaders(),
      },
    });
    return await response.json();
  },

  /**
   * 评估证据效力
   * @param {object} data - 评估数据
   * @returns {Promise} 评估结果
   */
  evaluateEffectiveness: async (data) => {
    return await fetchApi(`${API_BASE_URL}${API_ENDPOINTS.ai.evaluateEffectiveness}`, {
      method: 'POST',
      body: JSON.stringify(data),
      headers: getAuthHeaders(),
    });
  },
};

// 导出所有API服务
export default {
  evidence: evidenceApi,
  evidenceChain: evidenceChainApi,
  evidenceValidity: evidenceValidityApi,
  winProbability: winProbabilityApi,
  ai: aiApi,
};