import { defineStore } from 'pinia';
import { useUserStore } from './userStore'; // Import userStore

// IMPORTANT: Replace with your actual API base URL if different
const API_BASE_URL = 'http://127.0.0.1:8000/api/chat_history';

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
        // Assumes user_id is available, e.g., from another store or auth context
        // You'll need to implement how to get the current user's ID
        const userStore = useUserStore(); // Assuming you have a user store
        if (!userStore.user || !userStore.user.id) {
          throw new Error('User ID not found. Cannot fetch chats.');
        }
        const userId = userStore.user.id;
        const response = await fetch(`${API_BASE_URL}/users/${userId}/chats/`); 
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to fetch chats: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const data = await response.json(); 
        // Backend returns a list of chats directly, not nested under a 'chats' key.
        // Each chat object from backend has 'id', 'title', 'created_at'.
        this.chats = (data || []).map(chat => ({
            id: chat.id, // map 'id' from backend to 'id' in store
            name: chat.title, // map 'title' from backend to 'name' in store
            messages: [], 
            createdAt: chat.created_at // store created_at if needed
        }));
      } catch (error) {
        console.error('Failed to fetch chats:', error);
        this.error = error.message;
      } finally {
        this.isChatListLoading = false;
      }
    },

    // async selectChat(chatId) {
    //   if (this.activeChatId === chatId && this.chats.find(c => c.id === chatId)?.messages?.length > 0) {
    //     // Already selected and messages seem to be loaded, do nothing to avoid re-fetch
    //     // Or, if you always want to ensure freshness, you can proceed to fetch messages.
    //     return;
    //   }
    //   this.activeChatId = chatId;
    //   if (chatId) {
    //     // Fetch messages only if they haven't been loaded for this chat yet
    //     const currentChatData = this.chats.find(c => c.id === chatId);
    //     if (!currentChatData || !currentChatData.messages || currentChatData.messages.length === 0) {
    //         await this.fetchMessagesForChat(chatId);
    //     }
    //   } else {
    //     // No chat selected (e.g., user cleared selection or wants to start a new one)
    //     // The currentChat getter will provide a default 'New Chat' object.
    //   }
    // },
async selectChat(chatId) {
  if (this.activeChatId === chatId && this.chats.find(c => c.id === chatId)?.messages?.length > 0) {
    // Already selected and messages seem to be loaded, do nothing to avoid re-fetch
    return;
  }
  this.activeChatId = chatId; // Set the active chat ID
  if (chatId) {
    // Fetch messages only if they haven't been loaded for this chat yet
    const currentChatData = this.chats.find(c => c.id === chatId);
    if (!currentChatData || !currentChatData.messages || currentChatData.messages.length === 0) {
      await this.fetchMessagesForChat(chatId); // Fetch messages for the selected chat
    }
  }
},


    async fetchMessagesForChat(chatId) {
      if (!chatId) return;
      this.isChatLoading = true;
      this.error = null;
      try {
        const response = await fetch(`${API_BASE_URL}/chats/${chatId}/messages/`); 
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to fetch messages: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const data = await response.json(); 
        // Backend returns a list of messages directly.
        // Each message object has 'id', 'chat_id', 'sender_type', 'content', 'timestamp', etc.
        const chatIndex = this.chats.findIndex(c => c.id === chatId);
        if (chatIndex !== -1) {
          this.chats[chatIndex].messages = (data || []).map(msg => ({
            id: msg.id, // store message id
            sender: msg.sender_type, // map 'sender_type' to 'sender'
            text: msg.content, 
            images: msg.image_urls ? JSON.parse(msg.image_urls) : [], // Parse JSON string
            tables: msg.tables ? JSON.parse(msg.tables) : [], // Parse JSON string
            references: msg.references ? JSON.parse(msg.references) : [], // Parse JSON string
            timestamp: msg.timestamp // store timestamp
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
        const userStore = useUserStore();
        if (!userStore.user || !userStore.user.id) {
          throw new Error('User ID not found. Cannot create chat.');
        }
        const userId = userStore.user.id;
        const response = await fetch(`${API_BASE_URL}/chats/`, { 
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          // Backend expects user_id and title
          body: JSON.stringify({ user_id: userId, title: chatName }),
        });
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to create new chat: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const data = await response.json(); 
        // Backend returns the created chat object with 'id', 'user_id', 'title', 'created_at'
        const newChat = { 
            id: data.id, 
            name: data.title, 
            messages: [],
            createdAt: data.created_at
        };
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
    // This function is to add a user message to the local store
    // The actual sending of the message to the backend should be handled separately
    // and then the response (bot message) should be added.
    addUserMessageToActiveChat(messageContent) {
      if (!this.activeChatId) {
        console.warn('Cannot add user message: No active chat selected.');
        return null;
      }
      
      const userMessage = {
        // id: will be assigned by backend upon saving
        sender: 'user', // or 'user' based on your convention
        text: messageContent,
        timestamp: new Date().toISOString() // Add current timestamp
        // references, image_urls, tables are typically for AI responses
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
    // This function is to add a bot message to the local store
    // It's called after a message has been successfully sent to the backend
    // and the backend has responded.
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
        // Ensure botMessageData has all necessary fields
        // The backend provides sender_type, content, references, image_urls, tables, timestamp
        const newBotMessage = {
            id: botMessageData.id, // from backend
            sender: botMessageData.sender_type, // from backend
            text: botMessageData.content, // from backend
            references: botMessageData.references ? JSON.parse(botMessageData.references) : [],
            images: botMessageData.image_urls ? JSON.parse(botMessageData.image_urls) : [],
            tables: botMessageData.tables ? JSON.parse(botMessageData.tables) : [],
            timestamp: botMessageData.timestamp // from backend
        };
        this.chats[chatIndex].messages.push(newBotMessage);
      }
    },
    
    // Action to store a message (user or AI) to the backend
    async storeMessageOnBackend(chatId, messageData) {
      if (!chatId) {
        console.error('Chat ID is required to store message.');
        return null;
      }
      this.isChatLoading = true;
      this.error = null;
      try {
        const response = await fetch(`${API_BASE_URL}/chats/${chatId}/messages/`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            sender_type: messageData.sender, // 'user' or 'ai'
            content: messageData.text,
            references: messageData.references ? JSON.stringify(messageData.references) : "[]",
            image_urls: messageData.images ? JSON.stringify(messageData.images) : "[]",
            tables: messageData.tables ? JSON.stringify(messageData.tables) : "[]",
          }),
        });
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({ message: response.statusText }));
          throw new Error(`Failed to store message: ${errorData.detail || errorData.message || response.statusText}`);
        }
        const storedMessage = await response.json();
        
        // Update the local message with ID and timestamp from backend if it was a user message
        // Or add the AI message if it was an AI message being stored.
        // For simplicity, we assume ManagerPage will handle adding the AI message via addBotMessageToActiveChat
        // after this call is successful. If it's a user message, we might want to update its ID.
        
        // Find the chat and then the message to update its ID (if it was a placeholder user message)
        // This part might need more sophisticated handling depending on how you manage local message IDs before backend confirmation.
        const chatIndex = this.chats.findIndex(c => c.id === chatId);
        if (chatIndex !== -1) {
            const msgIndex = this.chats[chatIndex].messages.findIndex(m => m.text === storedMessage.content && m.sender === storedMessage.sender_type && !m.id);
            if (msgIndex !== -1) {
                this.chats[chatIndex].messages[msgIndex].id = storedMessage.id;
                this.chats[chatIndex].messages[msgIndex].timestamp = storedMessage.timestamp;
            }
        }
        return storedMessage; // Return the stored message from backend
      } catch (error) {
        console.error('Failed to store message on backend:', error);
        this.error = error.message;
        return null;
      } finally {
        this.isChatLoading = false;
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

