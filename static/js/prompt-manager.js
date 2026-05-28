// 提示词模板管理
let currentTemplates = [];
let currentTemplateId = null;

// 打开提示词管理面板
function openPromptManager() {
    let panel = document.getElementById('prompt-manager-panel');
    if (!panel) {
        createPromptManagerPanel();
        panel = document.getElementById('prompt-manager-panel');
    }
    panel.classList.remove('hidden');
    loadTemplates();
}

// 关闭提示词管理面板
function closePromptManager() {
    const panel = document.getElementById('prompt-manager-panel');
    if (panel) {
        panel.classList.add('hidden');
    }
}

// 创建提示词管理面板
function createPromptManagerPanel() {
    const panel = document.createElement('div');
    panel.id = 'prompt-manager-panel';
    panel.className = 'fixed inset-0 bg-black bg-opacity-50 hidden z-50 flex items-center justify-center';
    panel.innerHTML = `
        <div class="bg-white rounded-lg shadow-xl w-4/5 max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
            <div class="p-4 border-b border-gray-200 flex justify-between items-center">
                <h2 class="text-lg font-semibold">提示词模板管理</h2>
                <button onclick="closePromptManager()" class="text-gray-500 hover:text-gray-700">
                    <i class="fa fa-times"></i>
                </button>
            </div>
            
            <div class="flex-1 flex overflow-hidden">
                <!-- 左侧模板列表 -->
                <div class="w-1/3 border-r border-gray-200 overflow-y-auto">
                    <div class="p-4 border-b border-gray-200">
                        <button onclick="showCreateTemplateForm()" class="w-full bg-accent text-white py-2 px-4 rounded-lg hover:bg-blue-600">
                            <i class="fa fa-plus"></i> 新建模板
                        </button>
                    </div>
                    <div id="template-list" class="p-2 space-y-2">
                        <!-- 模板列表项 -->
                    </div>
                </div>
                
                <!-- 右侧模板详情 -->
                <div class="flex-1 overflow-y-auto">
                    <div id="template-detail" class="p-4">
                        <div class="text-center text-gray-500 py-8">
                            选择一个模板查看详情
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    document.body.appendChild(panel);
}

// 加载模板列表
async function loadTemplates() {
    try {
        const response = await fetch('/api/prompts');
        const data = await response.json();
        
        if (data.templates) {
            currentTemplates = data.templates;
            renderTemplateList(data.templates);
        }
    } catch (error) {
        console.error('加载模板列表失败:', error);
        alert('加载模板列表失败');
    }
}

// 渲染模板列表
function renderTemplateList(templates) {
    const listContainer = document.getElementById('template-list');
    if (!listContainer) return;
    
    listContainer.innerHTML = '';
    
    templates.forEach(template => {
        const item = document.createElement('div');
        item.className = `p-3 rounded-lg cursor-pointer hover:bg-gray-100 ${currentTemplateId === template.id ? 'bg-blue-50 border-2 border-blue-500' : 'border border-gray-200'}`;
        item.innerHTML = `
            <div class="font-medium text-gray-800">${template.name}</div>
            <div class="text-xs text-gray-500 mt-1">${template.category || '未分类'}</div>
            <div class="text-xs text-gray-400 mt-1">版本: ${template.version_count}</div>
        `;
        item.onclick = () => showTemplateDetail(template.id);
        listContainer.appendChild(item);
    });
}

// 显示模板详情
async function showTemplateDetail(templateId) {
    currentTemplateId = templateId;
    renderTemplateList(currentTemplates);
    
    try {
        const response = await fetch(`/api/prompts/${templateId}`);
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        const detailContainer = document.getElementById('template-detail');
        detailContainer.innerHTML = `
            <div class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">模板名称</label>
                    <input type="text" id="template-name" value="${data.name}" class="w-full border border-gray-300 rounded-lg px-3 py-2">
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">分类</label>
                    <input type="text" id="template-category" value="${data.category || ''}" class="w-full border border-gray-300 rounded-lg px-3 py-2">
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">描述</label>
                    <textarea id="template-description" class="w-full border border-gray-300 rounded-lg px-3 py-2" rows="2">${data.description || ''}</textarea>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">模板内容</label>
                    <textarea id="template-content" class="w-full border border-gray-300 rounded-lg px-3 py-2 font-mono text-sm" rows="10">${data.template_content}</textarea>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">变量</label>
                    <div class="flex flex-wrap gap-2">
                        ${(data.variables || []).map(v => `<span class="bg-blue-100 text-blue-800 px-2 py-1 rounded text-sm">{${v}}</span>`).join('')}
                    </div>
                </div>
                
                <div class="flex gap-2">
                    <button onclick="updateTemplate(${templateId})" class="bg-accent text-white py-2 px-4 rounded-lg hover:bg-blue-600">
                        <i class="fa fa-save"></i> 保存
                    </button>
                    <button onclick="deleteTemplate(${templateId})" class="bg-red-500 text-white py-2 px-4 rounded-lg hover:bg-red-600">
                        <i class="fa fa-trash"></i> 删除
                    </button>
                    <button onclick="showTemplateVersions(${templateId})" class="bg-gray-500 text-white py-2 px-4 rounded-lg hover:bg-gray-600">
                        <i class="fa fa-history"></i> 版本历史
                    </button>
                    <button onclick="exportTemplate(${templateId})" class="bg-green-500 text-white py-2 px-4 rounded-lg hover:bg-green-600">
                        <i class="fa fa-download"></i> 导出
                    </button>
                </div>
            </div>
        `;
    } catch (error) {
        console.error('加载模板详情失败:', error);
        alert('加载模板详情失败');
    }
}

// 显示创建模板表单
function showCreateTemplateForm() {
    const detailContainer = document.getElementById('template-detail');
    detailContainer.innerHTML = `
        <div class="space-y-4">
            <h3 class="text-lg font-semibold">创建新模板</h3>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">模板名称 *</label>
                <input type="text" id="new-template-name" class="w-full border border-gray-300 rounded-lg px-3 py-2" required>
            </div>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">分类</label>
                <input type="text" id="new-template-category" class="w-full border border-gray-300 rounded-lg px-3 py-2">
            </div>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">描述</label>
                <textarea id="new-template-description" class="w-full border border-gray-300 rounded-lg px-3 py-2" rows="2"></textarea>
            </div>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">模板内容 *</label>
                <textarea id="new-template-content" class="w-full border border-gray-300 rounded-lg px-3 py-2 font-mono text-sm" rows="10" required></textarea>
            </div>
            
            <div class="flex gap-2">
                <button onclick="createTemplate()" class="bg-accent text-white py-2 px-4 rounded-lg hover:bg-blue-600">
                    <i class="fa fa-plus"></i> 创建
                </button>
                <button onclick="validateNewTemplate()" class="bg-yellow-500 text-white py-2 px-4 rounded-lg hover:bg-yellow-600">
                    <i class="fa fa-check"></i> 验证
                </button>
            </div>
        </div>
    `;
}

// 创建模板
async function createTemplate() {
    const name = document.getElementById('new-template-name').value;
    const category = document.getElementById('new-template-category').value;
    const description = document.getElementById('new-template-description').value;
    const template_content = document.getElementById('new-template-content').value;
    
    if (!name || !template_content) {
        alert('请填写必填字段');
        return;
    }
    
    try {
        const response = await fetch('/api/prompts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                category,
                description,
                template_content
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert('模板创建成功');
        loadTemplates();
        showTemplateDetail(data.id);
    } catch (error) {
        console.error('创建模板失败:', error);
        alert('创建模板失败');
    }
}

// 更新模板
async function updateTemplate(templateId) {
    const name = document.getElementById('template-name').value;
    const category = document.getElementById('template-category').value;
    const description = document.getElementById('template-description').value;
    const template_content = document.getElementById('template-content').value;
    
    try {
        const response = await fetch(`/api/prompts/${templateId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                category,
                description,
                template_content,
                change_log: '用户手动更新'
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert('模板更新成功');
        loadTemplates();
    } catch (error) {
        console.error('更新模板失败:', error);
        alert('更新模板失败');
    }
}

// 删除模板
async function deleteTemplate(templateId) {
    if (!confirm('确定要删除此模板吗？')) return;
    
    try {
        const response = await fetch(`/api/prompts/${templateId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert('模板删除成功');
        currentTemplateId = null;
        loadTemplates();
        document.getElementById('template-detail').innerHTML = `
            <div class="text-center text-gray-500 py-8">
                选择一个模板查看详情
            </div>
        `;
    } catch (error) {
        console.error('删除模板失败:', error);
        alert('删除模板失败');
    }
}

// 导出模板
async function exportTemplate(templateId) {
    try {
        const response = await fetch(`/api/prompts/${templateId}/export`);
        const data = await response.json();
        
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${data.name}.json`;
        a.click();
        URL.revokeObjectURL(url);
    } catch (error) {
        console.error('导出模板失败:', error);
        alert('导出模板失败');
    }
}

// 验证新模板
async function validateNewTemplate() {
    const template_content = document.getElementById('new-template-content').value;
    
    try {
        const response = await fetch('/api/prompts/validate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ template_content })
        });
        
        const data = await response.json();
        
        if (data.valid) {
            alert('模板验证通过！\n变量: ' + (data.variables || []).join(', '));
        } else {
            alert('模板验证失败：\n' + (data.errors || []).join('\n'));
        }
    } catch (error) {
        console.error('验证模板失败:', error);
        alert('验证模板失败');
    }
}

// 绑定提示词管理按钮
document.getElementById('prompt-toggle')?.addEventListener('click', openPromptManager);