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

// 检查每个脚本块的语法
scriptBlocks.forEach((block, index) => {
    console.log(`\n检查脚本块 ${index + 1}:`);
    try {
        // 尝试编译代码
        new Function(block);
        console.log('  ✓ 语法正确');
    } catch (error) {
        console.log(`  ✗ 语法错误: ${error.message}`);
        // 打印错误位置附近的代码
        const errorLine = error.lineNumber || 0;
        const lines = block.split('\n');
        const startLine = Math.max(0, errorLine - 5);
        const endLine = Math.min(lines.length, errorLine + 5);
        
        console.log('  错误位置附近的代码:');
        for (let i = startLine; i < endLine; i++) {
            if (i === errorLine - 1) {
                console.log(`  ${i + 1}: >>> ${lines[i]}`);
            } else {
                console.log(`  ${i + 1}: ${lines[i]}`);
            }
        }
    }
});
