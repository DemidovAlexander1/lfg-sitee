document.addEventListener('DOMContentLoaded', function() {
    var socket = io();
    var messagesDiv = document.getElementById('chat-messages');
    var messageInput = document.getElementById('message-input');
    var sendBtn = document.getElementById('send-btn');
    var onlineList = document.getElementById('online-list');
    var typingTimeout;

    // Авто-расширение textarea
    function autoResize(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = (textarea.scrollHeight) + 'px';
    }

    if (messageInput) {
        messageInput.addEventListener('input', function() {
            autoResize(this);

            // Индикатор печатания
            socket.emit('typing', { typing: true });
            clearTimeout(typingTimeout);
            typingTimeout = setTimeout(function() {
                socket.emit('typing', { typing: false });
            }, 1000);
        });

        autoResize(messageInput);
    }

    function sendMessage() {
        if (!messageInput) return;
        var msg = messageInput.value.trim();
        if (msg) {
            socket.emit('send_message', {message: msg});
            messageInput.value = '';
            autoResize(messageInput);
            socket.emit('typing', { typing: false }); // сбрасываем индикатор
        }
    }

    if (sendBtn) {
        sendBtn.addEventListener('click', sendMessage);
    }

    if (messageInput) {
        messageInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    }

    socket.on('new_message', function(data) {
        var msgDiv = document.createElement('div');
        msgDiv.className = 'message';
        msgDiv.innerHTML = '<span class="msg-user">' + data.user + ':</span> ' +
                           '<span class="msg-text">' + data.message + '</span> ' +
                           '<span class="msg-time">' + data.timestamp + '</span>';
        messagesDiv.appendChild(msgDiv);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    });

    socket.on('user_status', function(data) {
        // Обновляем список онлайн пользователей
        fetch('/online-users')
            .then(response => response.text())
            .then(html => {
                if (onlineList) onlineList.innerHTML = html;
            });
    });

    socket.on('user_typing', function(data) {
        // Показываем/скрываем индикатор "печатает"
        var typingIndicator = document.getElementById('typing-indicator');
        if (!typingIndicator) {
            typingIndicator = document.createElement('div');
            typingIndicator.id = 'typing-indicator';
            typingIndicator.className = 'typing-indicator';
            messagesDiv.appendChild(typingIndicator);
        }

        if (data.typing) {
            typingIndicator.innerHTML = data.username + ' печатает...';
            typingIndicator.style.display = 'block';
        } else {
            typingIndicator.style.display = 'none';
        }
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    });
});