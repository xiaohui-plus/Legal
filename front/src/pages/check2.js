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
        console.log(`  错误位置: 第 ${error.lineNumber} 行`);
        
        // 打印整个脚本块的前100行，以便找到错误
        const lines = block.split('\n');
        console.log('\n脚本块的前100行:');
        for (let i = 0; i < Math.min(100, lines.length); i++) {
            if (i === error.lineNumber - 1) {
                console.log(`  ${i + 1}: >>> ${lines[i]}`);
            } else {
                console.log(`  ${i + 1}: ${lines[i]}`);
            }
        }
    }
});
