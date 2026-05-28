// currentChatId 变量在 common.js 中定义

// Markdown 解析函数
function markdownToHtml(markdown) {
    // 处理代码块
    markdown = markdown.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
    
    // 处理标题
    markdown = markdown.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    markdown = markdown.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    markdown = markdown.replace(/^# (.*$)/gim, '<h1>$1</h1>');
    
    // 处理粗体
    markdown = markdown.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // 处理斜体
    markdown = markdown.replace(/\*(.*?)\*/g, '<em>$1</em>');
    
    // 处理换行
    markdown = markdown.replace(/\n/g, '<br>');
    
    return markdown;
}

// 加载历史对话记录
function loadHistory(chatId) {
    let url = '/api/history';
    if (chatId) {
        url += `?chat_id=${chatId}`;
    }
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            const chatContainer = document.getElementById('chat-container');
            chatContainer.innerHTML = ''; // 清空现有内容
            
            if (data.history && data.history.length > 0) {
                let lastDate = null;
                
                data.history.forEach(message => {
                    // 格式化时间戳
                    const date = new Date(message.timestamp);
                    const currentDate = date.toLocaleDateString('zh-CN');
                    
                    // 如果日期发生变化，添加日期分隔符
                    if (currentDate !== lastDate) {
                        chatContainer.innerHTML += `
                            <div class="flex justify-center">
                                <div class="bg-gray-200 text-gray-600 text-xs px-3 py-1 rounded-full">
                                    ${currentDate}
                                </div>
                            </div>
                        `;
                        lastDate = currentDate;
                    }
                    
                    // 添加消息气泡
                    if (message.role === 'user') {
                        chatContainer.innerHTML += `
                            <div class="flex justify-end">
                                <div class="max-w-[80%] bg-accent text-white p-4 rounded-lg rounded-tl-none">
                                    <p>${message.content}</p>
                                    <div class="text-xs mt-1 text-blue-200">${date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
                                </div>
                            </div>
                        `;
                    } else {
                        const formattedContent = markdownToHtml(message.content);
                        chatContainer.innerHTML += `
                            <div class="flex">
                                <div class="max-w-[80%] bg-white border border-gray-200 p-4 rounded-lg rounded-tr-none">
                                    <div>${formattedContent}</div>
                                    <div class="text-xs mt-1 text-gray-400">${date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
                                </div>
                            </div>
                        `;
                    }
                });
            } else {
                // 如果没有历史记录，添加系统消息
                const now = new Date();
                const currentDate = now.toLocaleDateString('zh-CN');
                chatContainer.innerHTML = `
                    <div class="flex justify-center">
                        <div class="bg-gray-200 text-gray-600 text-xs px-3 py-1 rounded-full">
                            ${currentDate}
                        </div>
                    </div>
                `;
            }
            
            // 滚动到底部
            chatContainer.scrollTop = chatContainer.scrollHeight;
        })
        .catch(error => {
            console.error('加载历史记录失败:', error);
        });
}

// 加载特定对话的历史记录
function loadChatHistory(chatId) {
    currentChatId = chatId;
    loadHistory(chatId);
}

// 聊天表单提交
document.getElementById('chat-form').addEventListener('submit', function(e) {
    e.preventDefault();
    const input = document.getElementById('message-input');
    const message = input.value.trim();
    
    if (message) {
        // 添加用户消息
        const chatContainer = document.getElementById('chat-container');
        const now = new Date();
        chatContainer.innerHTML += `
            <div class="flex justify-end">
                <div class="max-w-[80%] bg-accent text-white p-4 rounded-lg rounded-tl-none">
                    <p>${message}</p>
                    <div class="text-xs mt-1 text-blue-200">${now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
                </div>
            </div>
        `;
        
        // 清空输入框
        input.value = '';
        
        // 滚动到底部
        chatContainer.scrollTop = chatContainer.scrollHeight;
        
        // 显示加载状态
        chatContainer.innerHTML += `
            <div class="flex">
                <div class="max-w-[80%] bg-white border border-gray-200 p-4 rounded-lg rounded-tr-none">
                    <p class="text-gray-500">AI 正在思考...</p>
                </div>
            </div>
        `;
        chatContainer.scrollTop = chatContainer.scrollHeight;

        console.log('[DEBUG] 发送聊天请求, model_id:', currentModelId, 'chat_id:', currentChatId);

        // 调用后端 API 获取 AI 回复
        fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                chat_id: currentChatId,
                model_id: currentModelId,
                use_memory: true,
                use_cache: true
            })
        })
        .then(response => response.json())
        .then(data => {
            // 移除加载状态
            const lastElement = chatContainer.lastElementChild;
            if (lastElement) {
                chatContainer.removeChild(lastElement);
            }
            
            // 添加 AI 回复
            if (data.response) {
                const now = new Date();
                const formattedResponse = markdownToHtml(data.response);
                chatContainer.innerHTML += `
                    <div class="flex">
                        <div class="max-w-[80%] bg-white border border-gray-200 p-4 rounded-lg rounded-tr-none">
                            <div>${formattedResponse}</div>
                            <div class="text-xs mt-1 text-gray-400">${now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
                        </div>
                    </div>
                `;
                // 更新当前对话ID
                if (data.chat_id) {
                    currentChatId = data.chat_id;
                }
                // 刷新侧边栏对话列表
                loadHistoryList();
            } else if (data.error) {
                const now = new Date();
                chatContainer.innerHTML += `
                    <div class="flex">
                        <div class="max-w-[80%] bg-red-50 border border-red-200 p-4 rounded-lg rounded-tr-none">
                            <p class="text-red-600">错误: ${data.error}</p>
                            <div class="text-xs mt-1 text-gray-400">${now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
                        </div>
                    </div>
                `;
            }
            
            // 滚动到底部
            chatContainer.scrollTop = chatContainer.scrollHeight;
        })
        .catch(error => {
            // 移除加载状态
            const lastElement = chatContainer.lastElementChild;
            if (lastElement) {
                chatContainer.removeChild(lastElement);
            }
            
            // 显示错误信息
            const now = new Date();
            chatContainer.innerHTML += `
                <div class="flex">
                    <div class="max-w-[80%] bg-red-50 border border-red-200 p-4 rounded-lg rounded-tr-none">
                        <p class="text-red-600">请求失败: ${error.message}</p>
                        <div class="text-xs mt-1 text-gray-400">${now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}</div>
                    </div>
                </div>
            `;
            
            // 滚动到底部
            chatContainer.scrollTop = chatContainer.scrollHeight;
        });
    }
});

// 初始加载历史记录
window.onload = function() {
    // 首先获取用户的所有对话
    fetch('/api/chats')
    .then(response => response.json())
    .then(data => {
        if (data.chats && data.chats.length > 0) {
            // 如果有对话，加载最新的对话
            const latestChat = data.chats[0]; // 按创建时间倒序排列，第一个就是最新的
            currentChatId = latestChat.id;
            loadHistory(currentChatId);
            loadHistoryList(); // 加载对话列表
        } else {
            // 如果没有对话，创建一个新对话
            fetch('/api/chats', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.chat_id) {
                    currentChatId = data.chat_id;
                    loadHistory(currentChatId);
                    loadHistoryList(); // 加载对话列表
                }
            })
            .catch(error => {
                console.error('创建对话失败:', error);
            });
        }
    })
    .catch(error => {
        console.error('获取对话列表失败:', error);
        // 如果获取对话列表失败，创建一个新对话
        fetch('/api/chats', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.chat_id) {
                currentChatId = data.chat_id;
                loadHistory(currentChatId);
                loadHistoryList(); // 加载对话列表
            }
        })
        .catch(error => {
            console.error('初始化对话失败:', error);
        });
    });
};
