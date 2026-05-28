// 侧边栏折叠功能
document.getElementById('toggle-sidebar').addEventListener('click', function() {
    const sidebar = document.getElementById('sidebar');
    const sidebarTexts = document.querySelectorAll('.sidebar-text');

    if (sidebar.classList.contains('w-64')) {
        sidebar.classList.remove('w-64');
        sidebar.classList.add('w-20');
        sidebarTexts.forEach(text => {
            text.classList.add('hidden');
        });
        document.getElementById('new-chat-btn').classList.add('gap-0');
    } else {
        sidebar.classList.remove('w-20');
        sidebar.classList.add('w-64');
        sidebarTexts.forEach(text => {
            text.classList.remove('hidden');
        });
        document.getElementById('new-chat-btn').classList.remove('gap-0');
    }
});

// 存储选中的对话ID
let selectedChats = new Set();

// 批量选择模式状态
let batchSelectMode = false;

// 切换批量选择模式
function toggleBatchSelectMode() {
    batchSelectMode = !batchSelectMode;
    selectedChats.clear();

    const checkboxes = document.querySelectorAll('.chat-checkbox');
    checkboxes.forEach(cb => {
        if (batchSelectMode) {
            cb.classList.remove('hidden');
            cb.classList.add('visible');
        } else {
            cb.classList.remove('visible');
            cb.classList.add('hidden');
            cb.checked = false;
        }
    });

    updateBatchDeleteButton();
}

// 加载历史对话列表到侧边栏
function loadHistoryList() {
    fetch('/api/chats')
        .then(response => response.json())
        .then(data => {
            if (data.chats && data.chats.length > 0) {
                const historyList = document.getElementById('chat-history-list');
                historyList.innerHTML = '';

                data.chats.forEach(chat => {
                    const date = new Date(chat.created_at);
                    const dateStr = date.toLocaleDateString('zh-CN');

                    const chatItem = document.createElement('div');
                    chatItem.className = 'p-2 rounded-lg hover:bg-gray-100 cursor-pointer flex items-center gap-2 chat-item';
                    chatItem.dataset.chatId = chat.id;

                    chatItem.innerHTML = `
                        <input type="checkbox" class="chat-checkbox w-4 h-4 rounded border-gray-300 text-accent focus:ring-accent cursor-pointer flex-shrink-0 hidden">
                        <div class="flex-1 min-w-0">
                            <div class="text-sm font-medium text-gray-800 truncate sidebar-text">${dateStr}</div>
                            <div class="text-xs text-gray-500 mt-0.5 truncate sidebar-text chat-title">${chat.title}</div>
                        </div>
                    `;

                    // 复选框事件
                    const checkbox = chatItem.querySelector('.chat-checkbox');
                    checkbox.addEventListener('change', function(e) {
                        e.stopPropagation();
                        if (this.checked) {
                            selectedChats.add(chat.id);
                        } else {
                            selectedChats.delete(chat.id);
                        }
                        updateBatchDeleteButton();
                    });

                    // 点击整个条目
                    chatItem.addEventListener('click', function(e) {
                        if (e.target.classList.contains('chat-checkbox')) return;
                        if (batchSelectMode) {
                            checkbox.checked = !checkbox.checked;
                            if (checkbox.checked) {
                                selectedChats.add(chat.id);
                            } else {
                                selectedChats.delete(chat.id);
                            }
                            updateBatchDeleteButton();
                        } else {
                            loadChatHistory(chat.id);
                        }
                    });

                    // 右键菜单
                    chatItem.addEventListener('contextmenu', function(e) {
                        e.preventDefault();
                        showContextMenu(e.clientX, e.clientY, chat.id);
                    });

                    historyList.appendChild(chatItem);
                });
            }
            updateBatchDeleteButton();
        })
        .catch(error => {
            console.error('加载历史对话列表失败:', error);
        });
}

// 更新批量删除按钮状态
function updateBatchDeleteButton() {
    const batchBtn = document.getElementById('batch-delete-btn');
    const count = selectedChats.size;

    if (count > 0) {
        batchBtn.classList.remove('opacity-50', 'cursor-not-allowed');
        batchBtn.classList.add('bg-red-500', 'hover:bg-red-600');
        batchBtn.querySelector('.delete-count').textContent = count;
    } else {
        batchBtn.classList.add('opacity-50', 'cursor-not-allowed');
        batchBtn.classList.remove('bg-red-500', 'hover:bg-red-600');
        batchBtn.querySelector('.delete-count').textContent = '0';
    }
}

// 显示右键菜单
function showContextMenu(x, y, chatId) {
    hideContextMenu();

    const menu = document.createElement('div');
    menu.id = 'context-menu';
    menu.className = 'fixed bg-white shadow-lg rounded-lg py-1 z-50 min-w-[120px] animate-fade-in';
    menu.style.left = Math.min(x, window.innerWidth - 140) + 'px';
    menu.style.top = Math.min(y, window.innerHeight - 50) + 'px';

    menu.innerHTML = `
        <div class="delete-single-btn px-4 py-2 text-sm text-red-600 hover:bg-red-50 cursor-pointer flex items-center gap-2">
            <i class="fa fa-trash-o"></i>
            <span>删除对话</span>
        </div>
    `;

    menu.querySelector('.delete-single-btn').addEventListener('click', function(e) {
        e.stopPropagation();
        hideContextMenu();
        showDeleteConfirmPanel(x, y, [chatId]);
    });

    document.body.appendChild(menu);

    setTimeout(function() {
        document.addEventListener('click', hideContextMenu);
    }, 100);
}

// 隐藏右键菜单
function hideContextMenu() {
    const menu = document.getElementById('context-menu');
    if (menu) {
        menu.remove();
    }
    document.removeEventListener('click', hideContextMenu);
}

// 显示删除确认面板
function showDeleteConfirmPanel(x, y, chatIds) {
    hideDeleteConfirmPanel();

    const panel = document.createElement('div');
    panel.id = 'delete-confirm-panel';
    panel.className = 'fixed bg-white shadow-xl rounded-lg p-4 z-50 animate-fade-in';
    panel.style.left = Math.min(x, window.innerWidth - 260) + 'px';
    panel.style.top = Math.min(y, window.innerHeight - 120) + 'px';
    panel.style.minWidth = '240px';

    const count = chatIds.length;
    const title = count === 1 ? '确定要删除这个对话吗？' : `确定要删除选中的 ${count} 条对话吗？`;

    panel.innerHTML = `
        <div class="text-sm text-gray-700 mb-3">${title}</div>
        <div class="flex justify-end gap-2">
            <button class="cancel-btn px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-colors">取消</button>
            <button class="confirm-btn px-3 py-1.5 text-sm text-white bg-red-500 hover:bg-red-600 rounded-lg transition-colors">删除</button>
        </div>
    `;

    panel.querySelector('.cancel-btn').addEventListener('click', hideDeleteConfirmPanel);
    panel.querySelector('.confirm-btn').addEventListener('click', function() {
        hideDeleteConfirmPanel();
        deleteChats(chatIds);
    });

    document.body.appendChild(panel);

    // 点击面板外区域关闭
    setTimeout(function() {
        document.addEventListener('click', function handleClick(e) {
            if (!panel.contains(e.target)) {
                hideDeleteConfirmPanel();
                document.removeEventListener('click', handleClick);
            }
        });
    }, 100);
}

// 隐藏删除确认面板
function hideDeleteConfirmPanel() {
    const panel = document.getElementById('delete-confirm-panel');
    if (panel) {
        panel.remove();
    }
}

// 批量删除按钮点击事件
document.getElementById('batch-delete-btn').addEventListener('click', function() {
    if (selectedChats.size === 0 && !batchSelectMode) {
        // 首次点击，开启批量选择模式
        toggleBatchSelectMode();
        return;
    }

    if (batchSelectMode && selectedChats.size === 0) {
        // 处于批量选择模式但没有选中项目，关闭批量选择模式
        toggleBatchSelectMode();
        return;
    }

    if (selectedChats.size === 0) return;

    const chatIds = Array.from(selectedChats);
    const rect = this.getBoundingClientRect();
    showDeleteConfirmPanel(rect.left, rect.top - 10, chatIds);
});

// 删除对话
function deleteChats(chatIds) {
    const deletePromises = chatIds.map(id =>
        fetch(`/api/chats/${id}`, { method: 'DELETE' })
            .then(response => response.json())
            .then(data => ({ id, success: data.success }))
            .catch(error => ({ id, success: false, error }))
    );

    Promise.all(deletePromises).then(results => {
        const successCount = results.filter(r => r.success).length;

        // 关闭批量选择模式
        if (batchSelectMode) {
            toggleBatchSelectMode();
        }

        selectedChats.clear();
        loadHistoryList();

        // 检查是否需要创建新对话
        fetch('/api/chats')
            .then(response => response.json())
            .then(data => {
                if (data.chats && data.chats.length > 0) {
                    currentChatId = data.chats[0].id;
                    loadHistory(currentChatId);
                } else {
                    createNewChat();
                }
            });

        showToast(`已删除 ${successCount} 条对话`);
    });
}

// 创建新对话
document.getElementById('new-chat-btn').addEventListener('click', function() {
    createNewChat();
});

function createNewChat() {
    fetch('/api/chats', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        if (data.chat_id) {
            currentChatId = data.chat_id;
            loadHistory(currentChatId);
            loadHistoryList();
        }
    })
    .catch(error => {
        console.error('创建新对话失败:', error);
    });
}

// 显示吐司通知
function showToast(message, duration = 2000) {
    const existing = document.querySelector('.toast-notification');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'toast-notification fixed bottom-6 left-1/2 transform -translate-x-1/2 bg-gray-800 text-white px-4 py-2 rounded-lg shadow-lg text-sm z-50 animate-fade-in';
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.classList.remove('animate-fade-in');
        toast.classList.add('animate-fade-out');
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

// 添加动画样式
const style = document.createElement('style');
style.textContent = `
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes fadeOut {
        from { opacity: 1; }
        to { opacity: 0; }
    }
    .animate-fade-in { animation: fadeIn 0.2s ease-out; }
    .animate-fade-out { animation: fadeOut 0.3s ease-out; }
    .chat-checkbox.hidden { display: none; }
    .chat-checkbox.visible { display: flex; }
`;
document.head.appendChild(style);
