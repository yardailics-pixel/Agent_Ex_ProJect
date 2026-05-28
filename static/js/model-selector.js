let currentModelId = null;
let availableModels = [];

// 加载可用模型列表
async function loadModels() {
    try {
        const response = await fetch('/api/models');
        const data = await response.json();
        
        if (data.models) {
            availableModels = data.models;
            populateModelSelector(data.models);
        }
    } catch (error) {
        console.error('加载模型列表失败:', error);
    }
}

// 填充模型选择器
function populateModelSelector(models) {
    const selector = document.getElementById('model-selector');
    if (!selector) return;
    
    selector.innerHTML = '';
    
    models.forEach(model => {
        const option = document.createElement('option');
        option.value = model.id;
        option.textContent = `${model.display_name} (${model.provider})`;
        option.dataset.modelName = model.name;
        option.dataset.responseTime = model.avg_response_time;
        option.dataset.successRate = model.success_rate;
        selector.appendChild(option);
    });
    
    // 加载用户偏好设置
    loadUserPreferences();
}

// 加载用户偏好设置
async function loadUserPreferences() {
    try {
        const response = await fetch('/api/preferences');
        const data = await response.json();
        
        if (data.default_model_id) {
            const selector = document.getElementById('model-selector');
            selector.value = data.default_model_id;
            currentModelId = data.default_model_id;
        }
    } catch (error) {
        console.error('加载用户偏好失败:', error);
    }
}

// 切换模型
function switchModel(modelId) {
    console.log('[DEBUG] switchModel 被调用, modelId =', modelId);
    currentModelId = parseInt(modelId);
    console.log('[DEBUG] currentModelId 已更新为', currentModelId);

    // 保存用户偏好
    fetch('/api/preferences', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ default_model_id: currentModelId })
    }).then(response => {
        console.log('[DEBUG] 偏好保存成功, response:', response.status);
    }).catch(error => {
        console.error('保存模型偏好失败:', error);
    });
}

// 刷新模型列表
document.getElementById('refresh-models')?.addEventListener('click', function() {
    this.classList.add('fa-spin');
    loadModels().then(() => {
        setTimeout(() => {
            this.classList.remove('fa-spin');
        }, 500);
    });
});

// 模型选择器变化事件
document.getElementById('model-selector')?.addEventListener('change', function() {
    switchModel(this.value);
});

// 页面加载时初始化
window.addEventListener('load', function() {
    loadModels();
});