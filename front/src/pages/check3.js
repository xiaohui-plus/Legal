// 检查语法错误的脚本
const fs = require('fs');
const path = require('path');

// 读取HTML文件
const htmlPath = path.join(__dirname, 'evidence-analysis.html');
const htmlContent = fs.readFileSync(htmlPath, 'utf8');

// 提取所有脚本块
const scriptRegex = /<script>([\s\S]*?)<\/script>/g;
let match;
let scriptBlocks = [];

while ((match = scriptRegex.exec(htmlContent)) !== null) {
    scriptBlocks.push(match[1]);
}

console.log(`找到 ${scriptBlocks.length} 个脚本块`);

// 检查第二个脚本块的语法
const block = scriptBlocks[1];
console.log('\n检查第二个脚本块:');

// 尝试分段检查语法
const lines = block.split('\n');
const chunkSize = 1000;

for (let i = 0; i < lines.length; i += chunkSize) {
    const chunk = lines.slice(i, i + chunkSize).join('\n');
    console.log(`\n检查第 ${i + 1} 到 ${i + chunkSize} 行:`);
    try {
        new Function(chunk);
        console.log('  ✓ 语法正确');
    } catch (error) {
        console.log(`  ✗ 语法错误: ${error.message}`);
        console.log(`  错误位置: 第 ${error.lineNumber + i} 行`);
        
        // 打印错误位置附近的代码
        const errorLine = error.lineNumber || 0;
        const startLine = Math.max(0, errorLine - 10);
        const endLine = Math.min(chunkSize, errorLine + 10);
        
        console.log('  错误位置附近的代码:');
        for (let j = startLine; j < endLine; j++) {
            if (j === errorLine - 1) {
                console.log(`  ${i + j + 1}: >>> ${lines[i + j]}`);
            } else {
                console.log(`  ${i + j + 1}: ${lines[i + j]}`);
            }
        }
        break;
    }
}
