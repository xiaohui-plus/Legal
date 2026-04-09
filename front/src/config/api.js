// API配置文件

// 从全局配置获取所有参数
const environment = window.environment || process.env.NODE_ENV || 'development';
const API_BASE_URL = window.API_BASE_URL || 'http://localhost:8001';
const DEV_MODE = window.DEV_MODE || false; // 生产模式：使用真实后端API
const API_TIMEOUT = window.API_TIMEOUT || 30000; // 30秒
const API_ENDPOINTS = window.API_ENDPOINTS || {
  // 证据相关
  evidence: {
    upload: '/api/v1/evidence/upload',
    list: '/api/v1/evidence/list',
    preview: '/api/v1/evidence/preview',
    delete: '/api/v1/evidence',
    analyze: '/api/v1/evidence/analyze',
    aiAnalysis: '/api/v1/evidence/ai-analysis',
    updateTime: '/api/v1/evidence/update-time'
  },
  // 案件相关
  case: {
    list: '/api/v1/evidence/cases'
  },
  // 证据链相关
  evidenceChain: {
    build: '/api/v1/evidence/chain/build',
    timeline: '/api/v1/evidence/chain/timeline',
    graph: '/api/v1/evidence/chain/graph',
    evaluate: '/api/v1/evidence/chain/evaluate'
  },
  // 证据效力相关
  evidenceValidity: {
    assess: '/api/v1/evidence/validity/assess',
    assessBatch: '/api/v1/evidence/validity/assess-batch'
  },
  // 胜诉概率相关
  winProbability: {
    assess: '/api/v1/evidence/win-probability/assess',
    radar: '/api/v1/evidence/win-probability/radar'
  },
  // AI相关
  ai: {
    asr: '/api/ai/asr',
    analyzeEvidenceImage: '/api/ai/analyze-evidence-image',
    extractTextFromImage: '/api/ai/extract-text-from-image',
    evaluateEffectiveness: '/api/ai/evaluate-effectiveness'
  }
};

// 导出配置
export {
  API_BASE_URL,
  DEV_MODE,
  API_TIMEOUT,
  API_ENDPOINTS,
  environment
};