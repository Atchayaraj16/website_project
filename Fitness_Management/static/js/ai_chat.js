// AI Fitness Hub - chat window auto-scroll
document.addEventListener('DOMContentLoaded', function () {
  const chatWindow = document.getElementById('chat-window');
  if (chatWindow) {
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }
});
