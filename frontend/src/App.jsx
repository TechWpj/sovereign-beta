import Sidebar from './components/Sidebar';
import ChatView from './components/ChatView';
import { useConversations } from './hooks/useConversations';
import { useChat } from './hooks/useChat';

export default function App() {
  const {
    conversations,
    activeId,
    activeConversation,
    setActiveId,
    createConversation,
    deleteConversation,
    addMessage,
    updateLastMessage,
    addToolCallToLastMessage,
  } = useConversations();

  const { isStreaming, sendMessage, stopStreaming } = useChat({
    addMessage,
    updateLastMessage,
    addToolCallToLastMessage,
  });

  function handleSend(content) {
    const conv = activeConversation || createConversation();
    sendMessage(content, conv);
  }

  function handleNewChat() {
    createConversation();
  }

  return (
    <div className="flex h-full">
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        onSelect={setActiveId}
        onCreate={handleNewChat}
        onDelete={deleteConversation}
      />
      <ChatView
        conversation={activeConversation}
        isStreaming={isStreaming}
        onSend={handleSend}
        onStop={stopStreaming}
      />
    </div>
  );
}
