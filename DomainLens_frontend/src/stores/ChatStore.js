import { defineStore } from 'pinia';

// IMPORTANT: Replace with your actual API base URL if different
const API_BASE_URL = 'http://127.0.0.1:8000';

export const useChatStore = defineStore('chat', {
  state: () => ({
    chats: [], // Array of { id: string, name: string, messages: [] }
    activeChatId: null,
    isChatLoading: false, // For loading individual chat messages, creating/sending messages
    isChatListLoading: false, // For loading the list of chats
    error: null,
  }),
  getters: {
    currentChat(state) {
      if (!state.activeChatId) {
        // If no chat is selected, and potentially no chats exist yet.
        // ManagerPage can use this to show a welcome/instruction message.
        return { id: null, name: 'New Chat', messages: [] };
      }
      const chat = state.chats.find(c => c.id === state.activeChatId);
      // Ensure messages is always an array, even if the chat is new or messages haven't loaded.
      return chat ? { ...chat, messages: chat.messages || [] } : { id: state.activeChatId, name: 'Chat', messages: [] };
    },
    activeChatMessages: (state) => {
        const chat = state.chats.find(c => c.id === state.activeChatId);
        return chat ? (chat.messages || []) : [];
    }
  },
  actions: {
    async fetchChats() {
      this.isChatListLoading = true;
      this.error = null;
      try {
        // IMPORTANT: Replace '/get_chats_for_user' with your actual endpoint
        const response = await fetch(`${API_BASE_URL}/get_chats_for_user`); 
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to fetch chats: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const data = await response.json(); // Expects { chats: [{ chat_id, chat_name }, ...] }
        this.chats = (data.chats || []).map(chat => ({
            id: chat.chat_id,
            name: chat.chat_name,
            messages: [] // Messages will be loaded on demand or if already fetched
        }));
      } catch (error) {
        console.error('Failed to fetch chats:', error);
        this.error = error.message;
      } finally {
        this.isChatListLoading = false;
      }
    },

    async selectChat(chatId) {
      if (this.activeChatId === chatId && this.chats.find(c => c.id === chatId)?.messages?.length > 0) {
        // Already selected and messages seem to be loaded, do nothing to avoid re-fetch
        // Or, if you always want to ensure freshness, you can proceed to fetch messages.
        return;
      }
      this.activeChatId = chatId;
      if (chatId) {
        // Fetch messages only if they haven't been loaded for this chat yet
        const currentChatData = this.chats.find(c => c.id === chatId);
        if (!currentChatData || !currentChatData.messages || currentChatData.messages.length === 0) {
            await this.fetchMessagesForChat(chatId);
        }
      } else {
        // No chat selected (e.g., user cleared selection or wants to start a new one)
        // The currentChat getter will provide a default 'New Chat' object.
      }
    },

    async fetchMessagesForChat(chatId) {
      if (!chatId) return;
      this.isChatLoading = true;
      this.error = null;
      try {
        // IMPORTANT: Replace '/get_chat_messages/${chatId}' with your actual endpoint
        const response = await fetch(`${API_BASE_URL}/get_chat_messages/${chatId}`); 
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to fetch messages: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const data = await response.json(); // Expects { messages: [{ sender, text/content, ... }, ...] }
        
        const chatIndex = this.chats.findIndex(c => c.id === chatId);
        if (chatIndex !== -1) {
          this.chats[chatIndex].messages = (data.messages || []).map(msg => ({
            // Map your API response fields to the message object structure used by ManagerPage.vue
            sender: msg.sender,
            text: msg.text || msg.content, // Adapt to your API's field name for message text
            images: msg.images || [],
            tables: msg.tables || [],
            references: msg.references || [],
            // Include any other fields your message objects might have (e.g., id, timestamp)
          }));
        }
      } catch (error) {
        console.error(`Failed to fetch messages for chat ${chatId}:`, error);
        this.error = error.message;
        // Optionally, add an error message to the chat itself
        const chatIndex = this.chats.findIndex(c => c.id === chatId);
        if (chatIndex !== -1) {
            if (!this.chats[chatIndex].messages) this.chats[chatIndex].messages = [];
            this.chats[chatIndex].messages.push({ sender: 'bot', text: `Error loading messages: ${error.message}` });
        }
      } finally {
        this.isChatLoading = false;
      }
    },

    async createNewChat(chatName) {
      this.isChatLoading = true;
      this.error = null;
      try {
        // IMPORTANT: Replace '/create_chat' with your actual endpoint
        const response = await fetch(`${API_BASE_URL}/create_chat`, { 
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ chat_name: chatName }),
        });
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to create new chat: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const data = await response.json(); // Expects { chat_id, chat_name }
        
        const newChat = { id: data.chat_id, name: data.chat_name, messages: [] };
        this.chats.push(newChat);
        this.activeChatId = newChat.id; // Automatically select the new chat
        return newChat; // Return the created chat object
      } catch (error) {
        console.error('Failed to create new chat:', error);
        this.error = error.message;
        return null; // Indicate failure
      } finally {
        this.isChatLoading = false;
      }
    },

    // Called by ManagerPage.vue before it makes the API call to send a message
    addUserMessageToActiveChat(messageContent) {
      if (!this.activeChatId) {
        console.warn('Cannot add user message: No active chat selected.');
        // This case should ideally be handled by ManagerPage creating/selecting a chat first.
        return null;
      }
      
      const userMessage = {
        sender: 'user',
        text: messageContent,
        // Add other fields if your message objects require them (e.g., timestamp, id)
      };

      const chatIndex = this.chats.findIndex(c => c.id === this.activeChatId);
      if (chatIndex !== -1) {
        if (!this.chats[chatIndex].messages) {
            this.chats[chatIndex].messages = [];
        }
        this.chats[chatIndex].messages.push(userMessage);
        return userMessage; // Return the added message
      }
      return null;
    },

    // Called by ManagerPage.vue after it receives and processes the bot's response
    addBotMessageToActiveChat(botMessageData) {
      if (!this.activeChatId) {
        console.warn('Cannot add bot message: No active chat selected.');
        return;
      }
      const chatIndex = this.chats.findIndex(c => c.id === this.activeChatId);
      if (chatIndex !== -1) {
        if (!this.chats[chatIndex].messages) {
            this.chats[chatIndex].messages = [];
        }
        // Ensure botMessageData has all fields expected by ManagerPage.vue template
        // e.g., { sender: 'bot', text: '...', images: [], tables: [], references: [] }
        this.chats[chatIndex].messages.push(botMessageData);
      }
    },
    
    // Allow ManagerPage to control the global chat loading state for its API calls
    setOverallChatLoading(isLoading) {
        this.isChatLoading = isLoading;
    },

    // If you implement chat renaming and need to update it locally
    updateChatNameInStore(chatId, newName) {
        const chatIndex = this.chats.findIndex(c => c.id === chatId);
        if (chatIndex !== -1) {
            this.chats[chatIndex].name = newName;
        }
    }
  },
});