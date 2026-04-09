// 日期工具函数

/**
 * 格式化日期
 * @param {string|Date} dateString - 日期字符串或Date对象
 * @returns {string} 格式化后的日期字符串
 */
export function formatDate(dateString) {
  if (!dateString) return '未知';
  try {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  } catch (e) {
    return dateString;
  }
}

/**
 * 格式化时间（仅时间部分）
 * @param {string|Date} dateString - 日期字符串或Date对象
 * @returns {string} 格式化后的时间字符串
 */
export function formatTime(dateString) {
  if (!dateString) return '未知';
  try {
    const date = new Date(dateString);
    return date.toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  } catch (e) {
    return dateString;
  }
}

/**
 * 格式化日期（仅日期部分）
 * @param {string|Date} dateString - 日期字符串或Date对象
 * @returns {string} 格式化后的日期字符串
 */
export function formatDateOnly(dateString) {
  if (!dateString) return '未知';
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    });
  } catch (e) {
    return dateString;
  }
}

/**
 * 计算时间差
 * @param {string|Date} startDate - 开始日期
 * @param {string|Date} endDate - 结束日期
 * @returns {object} 时间差对象
 */
export function calculateTimeDiff(startDate, endDate) {
  try {
    const start = new Date(startDate).getTime();
    const end = new Date(endDate).getTime();
    const diff = Math.abs(end - start);
    
    const days = Math.floor(diff / (24 * 60 * 60 * 1000));
    const hours = Math.floor((diff % (24 * 60 * 60 * 1000)) / (60 * 60 * 1000));
    const minutes = Math.floor((diff % (60 * 60 * 1000)) / (60 * 1000));
    const seconds = Math.floor((diff % (60 * 1000)) / 1000);
    
    return {
      days,
      hours,
      minutes,
      seconds,
      totalMilliseconds: diff
    };
  } catch (e) {
    console.error('计算时间差失败:', e);
    return {
      days: 0,
      hours: 0,
      minutes: 0,
      seconds: 0,
      totalMilliseconds: 0
    };
  }
}

/**
 * 格式化时间跨度
 * @param {number} milliseconds - 时间跨度（毫秒）
 * @returns {string} 格式化后的时间跨度字符串
 */
export function formatTimeSpan(milliseconds) {
  const days = Math.floor(milliseconds / (24 * 60 * 60 * 1000));
  if (days > 365) {
    const years = Math.floor(days / 365);
    const remainDays = days % 365;
    return `${years}年${remainDays}天`;
  } else if (days > 30) {
    const months = Math.floor(days / 30);
    const remainDays = days % 30;
    return `${months}个月${remainDays}天`;
  } else if (days > 0) {
    return `${days}天`;
  } else {
    const hours = Math.floor(milliseconds / (60 * 60 * 1000));
    if (hours > 0) {
      return `${hours}小时`;
    } else {
      const minutes = Math.floor(milliseconds / (60 * 1000));
      if (minutes > 0) {
        return `${minutes}分钟`;
      } else {
        return `${Math.floor(milliseconds / 1000)}秒`;
      }
    }
  }
}