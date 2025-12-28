// 添加到浏览器控制台的测试脚本
// 在项目页面打开浏览器控制台，粘贴并运行此脚本来测试模态框元素

console.log("=== 模态框元素检查 ===");

// 检查模态框元素是否存在
const changeManagerModal = document.getElementById('changeManagerModal');
const deleteProjectModal = document.getElementById('deleteProjectModal');

console.log("changeManagerModal:", changeManagerModal ? "存在" : "不存在");
console.log("deleteProjectModal:", deleteProjectModal ? "存在" : "不存在");

// 检查全局函数是否存在
console.log("showChangeManagerModal:", typeof window.showChangeManagerModal);
console.log("showDeleteProjectModal:", typeof window.showDeleteProjectModal);

// 检查Bootstrap是否加载
console.log("Bootstrap:", typeof bootstrap !== 'undefined' ? "已加载" : "未加载");

// 检查jQuery是否加载
console.log("jQuery:", typeof $ !== 'undefined' ? "已加载" : "未加载");

// 测试按钮元素
const testButtons = document.querySelectorAll('button[onclick*="showChangeManagerModal"], button[onclick*="showDeleteProjectModal"]');
console.log("找到的测试按钮数量:", testButtons.length);

// 如果找到测试按钮，尝试点击第一个
if (testButtons.length > 0) {
    console.log("尝试点击第一个测试按钮...");
    testButtons[0].click();
} else {
    console.log("未找到测试按钮");
}