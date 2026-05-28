// 记忆管理
let currentMemories = [];
let currentMemoryId = null;

// 打开记忆管理面板
function openMemoryManager() {
    let panel = document.getElementById('memory-manager-panel');
    if (!panel) {
        createMemoryManagerPanel();
        panel = document.getElementById('memory-manager-panel');
    }
    panel.classList.remove('hidden');
    loadMemories();
}

// 关闭记忆管理面板
function closeMemoryManager() {
    const panel = document.getElementById('memory-manager-panel');
    if (panel) {
        panel.classList.add('hidden');
    }
}

// 创建记忆管理面板
function createMemoryManagerPanel() {
    const panel = document.createElement('div');
    panel.id = 'memory-manager-panel';
    panel.className = 'fixed inset-0 bg-black bg-opacity-50 hidden z-50 flex items-center justify-center';
    panel.innerHTML = `
        <div class="bg-white rounded-lg shadow-xl w-4/5 max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
            <div class="p-4 border-b border-gray-200 flex justify-between items-center">
                <h2 class="text-lg font-semibold">对话记忆管理</h2>
                <button onclick="closeMemoryManager()" class="text-gray-500 hover:text-gray-700">
                    <i class="fa fa-times"></i>
                </button>
            </div>
            
            <div class="flex-1 flex overflow-hidden">
                <!-- 左侧记忆列表 -->
                <div class="w-1/3 border-r border-gray-200 overflow-y-auto">
                    <div class="p-4 border-b border-gray-200">
                        <div class="flex gap-2 mb-2">
                            <input type="text" id="memory-search" placeholder="搜索记忆..." class="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm">
                            <button onclick="searchMemories()" class="bg-accent text-white px-3 py-2 rounded-lg">
                                <i class="fa fa-search"></i>
                            </button>
                        </div>
                        <div class="flex gap-2">
                            <select id="memory-type-filter" class="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm">
                                <option value="">所有类型</option>
                                <option value="personal_info">个人信息</option>
                                <option value="preference">偏好设置</option>
                                <option value="task">任务信息</option>
                                <option value="context">上下文</option>
                            </select>
                        </div>
                    </div>
                    
                    <div id="memory-list" class="p-2 space-y-2">
                        <!-- 记忆列表项 -->
                    </div>
                    
                    <div class="p-4 border-t border-gray-200">
                        <button onclick="showCreateMemoryForm()" class="w-full bg-accent text-white py-2 px-4 rounded-lg hover:bg-blue-600">
                            <i class="fa fa-plus"></i> 添加记忆
                        </button>
                    </div>
                </div>
                
                <!-- 右侧记忆详情 -->
                <div class="flex-1 overflow-y-auto">
                    <div id="memory-detail" class="p-4">
                        <div class="text-center text-gray-500 py-8">
                            选择一条记忆查看详情
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="p-4 border-t border-gray-200 flex justify-between items-center">
                <div class="flex gap-2">
                    <button onclick="exportMemories()" class="text-sm text-gray-600 hover:text-accent px-3 py-1 rounded-lg hover:bg-gray-100">
                        <i class="fa fa-download"></i> 导出
                    </button>
                    <button onclick="importMemories()" class="text-sm text-gray-600 hover:text-accent px-3 py-1 rounded-lg hover:bg-gray-100">
                        <i class="fa fa-upload"></i> 导入
                    </button>
                    <button onclick="cleanupMemories()" class="text-sm text-gray-600 hover:text-accent px-3 py-1 rounded-lg hover:bg-gray-100">
                        <i class="fa fa-broom"></i> 清理
                    </button>
                </div>
                <button onclick="showMemoryStats()" class="text-sm text-gray-600 hover:text-accent px-3 py-1 rounded-lg hover:bg-gray-100">
                    <i class="fa fa-chart-bar"></i> 统计
                </button>
            </div>
        </div>
    `;
    document.body.appendChild(panel);
}

// 加载记忆列表
async function loadMemories() {
    try {
        const memoryType = document.getElementById('memory-type-filter')?.value;
        let url = '/api/memories';
        if (memoryType) {
            url += `?memory_type=${memoryType}`;
        }
        
        const response = await fetch(url);
        const data = await response.json();
        
        if (data.memories) {
            currentMemories = data.memories;
            renderMemoryList(data.memories);
        }
    } catch (error) {
        console.error('加载记忆列表失败:', error);
        alert('加载记忆列表失败');
    }
}

// 渲染记忆列表
function renderMemoryList(memories) {
    const listContainer = document.getElementById('memory-list');
    if (!listContainer) return;
    
    listContainer.innerHTML = '';
    
    if (memories.length === 0) {
        listContainer.innerHTML = '<div class="text-center text-gray-500 py-8">暂无记忆</div>';
        return;
    }
    
    memories.forEach(memory => {
        const item = document.createElement('div');
        item.className = `p-3 rounded-lg cursor-pointer hover:bg-gray-100 ${currentMemoryId === memory.id ? 'bg-blue-50 border-2 border-blue-500' : 'border border-gray-200'}`;
        
        const typeLabels = {
            'personal_info': '个人信息',
            'preference': '偏好设置',
            'task': '任务信息',
            'context': '上下文'
        };
        
        item.innerHTML = `
            <div class="flex justify-between items-start">
                <div class="flex-1 min-w-0">
                    <div class="text-sm font-medium text-gray-800 truncate">${memory.content.substring(0, 50)}...</div>
                    <div class="text-xs text-gray-500 mt-1">
                        <span class="bg-blue-100 text-blue-800 px-1 rounded">${typeLabels[memory.memory_type] || memory.memory_type}</span>
                        <span class="ml-2">重要性: ${memory.importance_score.toFixed(1)}</span>
                    </div>
                </div>
                <button onclick="event.stopPropagation(); deleteMemory(${memory.id})" class="text-red-500 hover:text-red-700 ml-2">
                    <i class="fa fa-trash"></i>
                </button>
            </div>
        `;
        item.onclick = () => showMemoryDetail(memory.id);
        listContainer.appendChild(item);
    });
}

// 显示记忆详情
async function showMemoryDetail(memoryId) {
    currentMemoryId = memoryId;
    renderMemoryList(currentMemories);
    
    try {
        const response = await fetch(`/api/memories/${memoryId}`);
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        const typeLabels = {
            'personal_info': '个人信息',
            'preference': '偏好设置',
            'task': '任务信息',
            'context': '上下文'
        };
        
        const detailContainer = document.getElementById('memory-detail');
        detailContainer.innerHTML = `
            <div class="space-y-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">类型</label>
                    <select id="memory-type" class="w-full border border-gray-300 rounded-lg px-3 py-2">
                        <option value="personal_info" ${data.memory_type === 'personal_info' ? 'selected' : ''}>个人信息</option>
                        <option value="preference" ${data.memory_type === 'preference' ? 'selected' : ''}>偏好设置</option>
                        <option value="task" ${data.memory_type === 'task' ? 'selected' : ''}>任务信息</option>
                        <option value="context" ${data.memory_type === 'context' ? 'selected' : ''}>上下文</option>
                    </select>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">内容</label>
                    <textarea id="memory-content" class="w-full border border-gray-300 rounded-lg px-3 py-2" rows="5">${data.content}</textarea>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">重要性评分 (0-1)</label>
                    <input type="range" id="memory-importance" min="0" max="1" step="0.1" value="${data.importance_score}" class="w-full">
                    <div class="text-center text-sm text-gray-600">${data.importance_score.toFixed(1)}</div>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">元数据</label>
                    <textarea id="memory-metadata" class="w-full border border-gray-300 rounded-lg px-3 py-2 font-mono text-sm" rows="3">${JSON.stringify(data.metadata || {}, null, 2)}</textarea>
                </div>
                
                <div class="text-xs text-gray-500">
                    <div>创建时间: ${new Date(data.created_at).toLocaleString('zh-CN')}</div>
                    <div>访问次数: ${data.access_count}</div>
                    <div>最后访问: ${data.last_accessed_at ? new Date(data.last_accessed_at).toLocaleString('zh-CN') : '从未'}</div>
                </div>
                
                <div class="flex gap-2">
                    <button onclick="updateMemory(${memoryId})" class="bg-accent text-white py-2 px-4 rounded-lg hover:bg-blue-600">
                        <i class="fa fa-save"></i> 保存
                    </button>
                </div>
            </div>
        `;
        
        // 绑定重要性滑块事件
        document.getElementById('memory-importance').addEventListener('input', function() {
            this.nextElementSibling.textContent = parseFloat(this.value).toFixed(1);
        });
    } catch (error) {
        console.error('加载记忆详情失败:', error);
        alert('加载记忆详情失败');
    }
}

// 显示创建记忆表单
function showCreateMemoryForm() {
    const detailContainer = document.getElementById('memory-detail');
    detailContainer.innerHTML = `
        <div class="space-y-4">
            <h3 class="text-lg font-semibold">添加新记忆</h3>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">类型 *</label>
                <select id="new-memory-type" class="w-full border border-gray-300 rounded-lg px-3 py-2">
                    <option value="personal_info">个人信息</option>
                    <option value="preference">偏好设置</option>
                    <option value="task">任务信息</option>
                    <option value="context">上下文</option>
                </select>
            </div>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">内容 *</label>
                <textarea id="new-memory-content" class="w-full border border-gray-300 rounded-lg px-3 py-2" rows="5" required></textarea>
            </div>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">重要性评分 (0-1)</label>
                <input type="range" id="new-memory-importance" min="0" max="1" step="0.1" value="0.5" class="w-full">
                <div class="text-center text-sm text-gray-600">0.5</div>
            </div>
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">元数据 (JSON)</label>
                <textarea id="new-memory-metadata" class="w-full border border-gray-300 rounded-lg px-3 py-2 font-mono text-sm" rows="3">{}</textarea>
            </div>
            
            <div class="flex gap-2">
                <button onclick="createMemory()" class="bg-accent text-white py-2 px-4 rounded-lg hover:bg-blue-600">
                    <i class="fa fa-plus"></i> 添加
                </button>
            </div>
        </div>
    `;
    
    // 绑定重要性滑块事件
    document.getElementById('new-memory-importance').addEventListener('input', function() {
        this.nextElementSibling.textContent = parseFloat(this.value).toFixed(1);
    });
}

// 创建记忆
async function createMemory() {
    const memory_type = document.getElementById('new-memory-type').value;
    const content = document.getElementById('new-memory-content').value;
    const importance_score = parseFloat(document.getElementById('new-memory-importance').value);
    const metadata_str = document.getElementById('new-memory-metadata').value;
    
    if (!content) {
        alert('请填写必填字段');
        return;
    }
    
    let metadata = {};
    try {
        metadata = JSON.parse(metadata_str);
    } catch (e) {
        alert('元数据格式错误，请输入有效的 JSON');
        return;
    }
    
    try {
        const response = await fetch('/api/memories', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                chat_id: currentChatId,
                memory_type,
                content,
                importance_score,
                metadata
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert('记忆添加成功');
        loadMemories();
        showMemoryDetail(data.id);
    } catch (error) {
        console.error('添加记忆失败:', error);
        alert('添加记忆失败');
    }
}

// 更新记忆
async function updateMemory(memoryId) {
    const memory_type = document.getElementById('memory-type').value;
    const content = document.getElementById('memory-content').value;
    const importance_score = parseFloat(document.getElementById('memory-importance').value);
    const metadata_str = document.getElementById('memory-metadata').value;
    
    let metadata = {};
    try {
        metadata = JSON.parse(metadata_str);
    } catch (e) {
        alert('元数据格式错误，请输入有效的 JSON');
        return;
    }
    
    try {
        const response = await fetch(`/api/memories/${memoryId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                memory_type,
                content,
                importance_score,
                metadata
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert('记忆更新成功');
        loadMemories();
    } catch (error) {
        console.error('更新记忆失败:', error);
        alert('更新记忆失败');
    }
}

// 删除记忆
async function deleteMemory(memoryId) {
    if (!confirm('确定要删除此记忆吗？')) return;
    
    try {
        const response = await fetch(`/api/memories/${memoryId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert('记忆删除成功');
        currentMemoryId = null;
        loadMemories();
        document.getElementById('memory-detail').innerHTML = `
            <div class="text-center text-gray-500 py-8">
                选择一条记忆查看详情
            </div>
        `;
    } catch (error) {
        console.error('删除记忆失败:', error);
        alert('删除记忆失败');
    }
}

// 搜索记忆
async function searchMemories() {
    const query = document.getElementById('memory-search').value;
    const memoryType = document.getElementById('memory-type-filter').value;
    
    if (!query) {
        loadMemories();
        return;
    }
    
    try {
        let url = `/api/memories/search?q=${encodeURIComponent(query)}`;
        if (memoryType) {
            url += `&memory_type=${memoryType}`;
        }
        
        const response = await fetch(url);
        const data = await response.json();
        
        if (data.memories) {
            currentMemories = data.memories;
            renderMemoryList(data.memories);
        }
    } catch (error) {
        console.error('搜索记忆失败:', error);
        alert('搜索记忆失败');
    }
}

// 导出记忆
async function exportMemories() {
    try {
        const response = await fetch('/api/memories/export');
        const data = await response.json();
        
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `memories_${new Date().toISOString().split('T')[0]}.json`;
        a.click();
        URL.revokeObjectURL(url);
    } catch (error) {
        console.error('导出记忆失败:', error);
        alert('导出记忆失败');
    }
}

// 导入记忆
function importMemories() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        
        try {
            const text = await file.text();
            const data = JSON.parse(text);
            
            const response = await fetch('/api/memories/import', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    chat_id: currentChatId,
                    memories: data.memories || []
                })
            });
            
            const result = await response.json();
            
            if (result.error) {
                alert(result.error);
                return;
            }
            
            alert(result.message);
            loadMemories();
        } catch (error) {
            console.error('导入记忆失败:', error);
            alert('导入记忆失败');
        }
    };
    input.click();
}

// 清理记忆
async function cleanupMemories() {
    if (!confirm('确定要清理过期和多余的记忆吗？')) return;
    
    try {
        const response = await fetch('/api/memories/cleanup', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        alert(data.message);
        loadMemories();
    } catch (error) {
        console.error('清理记忆失败:', error);
        alert('清理记忆失败');
    }
}

// 显示记忆统计
async function showMemoryStats() {
    try {
        const response = await fetch('/api/memories/stats');
        const data = await response.json();
        
        alert(`记忆统计：\n总记忆数: ${data.total_memories}\n平均重要性: ${data.avg_importance_score}\n总访问次数: ${data.total_accesses}\n保留天数: ${data.retention_days}\n最大条目数: ${data.max_items}`);
    } catch (error) {
        console.error('获取记忆统计失败:', error);
        alert('获取记忆统计失败');
    }
}

// 绑定记忆管理按钮
document.getElementById('memory-toggle')?.addEventListener('click', openMemoryManager);