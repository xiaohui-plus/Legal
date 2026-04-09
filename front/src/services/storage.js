// 存储服务

/**
 * 获取本地存储中的数据
 * @param {string} key - 存储键
 * @param {any} defaultValue - 默认值
 * @returns {any} 存储的数据
 */
export function getStorage(key, defaultValue = null) {
  try {
    if (typeof localStorage === 'undefined') {
      console.warn('⚠️ localStorage不可用');
      return defaultValue;
    }
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : defaultValue;
  } catch (error) {
    console.error('❌ 获取本地存储失败:', error);
    return defaultValue;
  }
}

/**
 * 设置本地存储中的数据
 * @param {string} key - 存储键
 * @param {any} value - 存储值
 * @returns {boolean} 是否设置成功
 */
export function setStorage(key, value) {
  try {
    if (typeof localStorage === 'undefined') {
      console.warn('⚠️ localStorage不可用');
      return false;
    }
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch (error) {
    console.error('❌ 设置本地存储失败:', error);
    return false;
  }
}

/**
 * 删除本地存储中的数据
 * @param {string} key - 存储键
 * @returns {boolean} 是否删除成功
 */
export function removeStorage(key) {
  try {
    if (typeof localStorage === 'undefined') {
      console.warn('⚠️ localStorage不可用');
      return false;
    }
    localStorage.removeItem(key);
    return true;
  } catch (error) {
    console.error('❌ 删除本地存储失败:', error);
    return false;
  }
}

/**
 * 清除所有本地存储
 * @returns {boolean} 是否清除成功
 */
export function clearStorage() {
  try {
    if (typeof localStorage === 'undefined') {
      console.warn('⚠️ localStorage不可用');
      return false;
    }
    localStorage.clear();
    return true;
  } catch (error) {
    console.error('❌ 清除本地存储失败:', error);
    return false;
  }
}

/**
 * 获取当前案件ID
 * @returns {string} 案件ID
 */
export function getCurrentCaseId() {
  let caseId = getStorage('current_case_id');
  if (!caseId) {
    caseId = 'case_' + Date.now();
    setStorage('current_case_id', caseId);
    console.log('🆕 创建新案件ID:', caseId);
  } else {
    console.log('📂 使用现有案件ID:', caseId);
  }
  return caseId;
}

/**
 * 获取设备指纹
 * @returns {string} 设备指纹
 */
export async function getDeviceFingerprint() {
  return getStorage('device_fingerprint');
}

/**
 * 设置设备指纹
 * @param {string} fingerprint - 设备指纹
 * @returns {boolean} 是否设置成功
 */
export function setDeviceFingerprint(fingerprint) {
  return setStorage('device_fingerprint', fingerprint);
}

/**
 * 从本地存储获取证据内容
 * @param {string} evidenceId - 证据ID
 * @returns {object|null} 证据内容
 */
export function getEvidenceContentFromCache(evidenceId) {
  try {
    const cacheKey = `evidence_content_${evidenceId}`;
    return getStorage(cacheKey);
  } catch (error) {
    console.error('❌ 从本地存储获取证据内容失败:', error);
    return null;
  }
}

/**
 * 缓存证据内容到本地存储
 * @param {string} evidenceId - 证据ID
 * @param {object} content - 证据内容
 * @returns {boolean} 是否缓存成功
 */
export function cacheEvidenceContent(evidenceId, content) {
  try {
    const cacheKey = `evidence_content_${evidenceId}`;
    return setStorage(cacheKey, content);
  } catch (error) {
    console.error('❌ 缓存证据内容失败:', error);
    return false;
  }
}

/**
 * 从本地存储删除证据
 * @param {string} evidenceId - 证据ID
 */
export function removeEvidenceFromLocalStorage(evidenceId) {
  try {
    const deviceFingerprint = getDeviceFingerprint();
    const currentCaseId = getCurrentCaseId();
    const localStorageKey = `guest_evidence_${deviceFingerprint}_${currentCaseId}`;
    
    // 清理证据列表
    const savedData = getStorage(localStorageKey);
    if (savedData) {
      const evidenceList = savedData;
      const updatedList = evidenceList.filter(item => 
          item.id != evidenceId && item.evidence_id != evidenceId
      );
      setStorage(localStorageKey, updatedList);
    }
    
    // 清理其他相关缓存
    const contentCacheKey = `evidence_content_${evidenceId}`;
    removeStorage(contentCacheKey);
    
    const evalCache = getStorage('evidence_evaluations_v2', {});
    delete evalCache[evidenceId];
    setStorage('evidence_evaluations_v2', evalCache);
    
    const aiCache = getStorage('ai_analysis_cache', {});
    delete aiCache[evidenceId];
    setStorage('ai_analysis_cache', aiCache);
    
  } catch (error) {
    console.error('❌ 从本地存储删除证据失败:', error);
  }
}