<template>
    <div class="app-container" :class="{ 'dark-mode': isDarkMode }">
      <!-- Sidebar for chat history -->
      <div class="sidebar" :class="{ 'sidebar-collapsed': !sidebarOpen }" v-click-outside="closeSidebarOnMobile">
        <div class="sidebar-header">
          <button class="sidebar-toggle" @click="toggleSidebar">
            <svg class="menu-icon" viewBox="0 0 24 24">
              <path d="M3 18h18v-2H3v2zm0-5h18v-2H3v2zm0-7v2h18V6H3z"/>
            </svg>
          </button>
          <img 
            v-if="sidebarOpen" 
            src="@/assets/intelob_technology_logo.jpeg" 
            alt="Domain Lens" 
            class="sidebar-logo"
          />
          <h2 v-if="sidebarOpen">Domain Lens</h2>
        </div>
        
        <button class="new-chat-btn" @click="startNewChat">
          {{ sidebarOpen ? '+ New Chat' : '+' }}
        </button>
        
        <div class="chat-history">
          <div 
            v-for="(chat, index) in sortedChatHistory" 
            :key="index" 
            class="history-item"
            :class="{ active: currentChatIndex === chatHistory.indexOf(chat) }"
            @mouseenter="hoveredChatIndex = chatHistory.indexOf(chat)"
            @mouseleave="hoveredChatIndex = -1"
            @click="loadChat(chatHistory.indexOf(chat))"
          >
            <span v-if="sidebarOpen" class="history-text">{{ chat.name || getChatPreview(chat) }}</span>
            <span v-else class="history-number">{{ chatHistory.indexOf(chat) + 1 }}</span>
            
            <div class="chat-actions" v-if="sidebarOpen && hoveredChatIndex === chatHistory.indexOf(chat)">
              <button class="chat-menu-btn" @click.stop="toggleChatMenu(chatHistory.indexOf(chat))">
                <svg viewBox="0 0 24 24">
                  <path d="M12 8c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z"/>
                </svg>
              </button>
              <div v-if="showChatMenu === chatHistory.indexOf(chat)" class="chat-menu">
                <div class="chat-menu-item" @click.stop="renameChat(chatHistory.indexOf(chat))">
                  <svg viewBox="0 0 24 24">
                    <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/>
                  </svg>
                  <span>Rename Chat</span>
                </div>
                <div class="chat-menu-item" @click.stop="deleteChat(chatHistory.indexOf(chat))">
                  <svg viewBox="0 0 24 24">
                    <path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/>
                  </svg>
                  <span>Delete Chat</span>
                </div>
              </div>
            </div>
          </div>
        </div>
  
        <!-- Profile section at bottom -->
        <div class="profile-section" @click="toggleProfileMenu">
          <div class="profile-icon">
            <svg viewBox="0 0 24 24">
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/>
            </svg>
          </div>
          <span v-if="sidebarOpen" class="profile-text">{{ userStore.user?.full_name || 'My Profile' }}</span>
          <div v-if="showProfileMenu && sidebarOpen" class="profile-menu">
            <div class="profile-menu-item">
              <span>Total Active Users: {{ activeUsers }}</span>
            </div>
            <div class="profile-menu-item">
              <span>Approved Users: {{ approvedUsers }}</span>
            </div>
            <div class="profile-menu-item">
              <span>Pending Requests: {{ pendingRequests.length }}</span>
            </div>
            <div v-for="user in pendingRequests" :key="user.id" class="profile-menu-item">
              <span>{{ user.full_name }} ({{ user.email }})</span>
              <button @click="approveUser(user.id)">Approve</button>
              <button @click="rejectUser(user.id)">Reject</button>
            </div>
            <div class="profile-menu-item" @click.stop="toggleTheme">
              <svg viewBox="0 0 24 24">
                <path v-if="isDarkMode" d="M12 3c.132 0 .263 0 .393 0a7.5 7.5 0 0 0 7.92 12.446a9 9 0 1 7-8.313-12.454z"/>
                <path v-else d="M12 7c-2.76 0-5 2.24-5 5s2.24 5 5 5 5-2.24 5-5-2.24-5-5-5zM2 13h2c.55 0 1-.45 1-1s-.45-1-1-1H2c-.55 0-1 .45-1 1s.45 1 1 1zm18 0h2c.55 0 1-.45 1-1s-.45-1-1-1h-2c-.55 0-1 .45-1 1s.45 1 1 1zM11 2v2c0 .55.45 1 1 1s1-.45 1-1V2c0-.55-.45-1-1-1s-1 .45-1 1zm0 18v2c0 .55.45 1 1 1s1-.45 1-1v-2c0-.55-.45-1-1-1s-1 .45-1 1zM5.99 4.58c-.39-.39-1.03-.39-1.41 0-.39.39-.39 1.03 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0s.39-1.03 0-1.41L5.99 4.58zm12.37 12.37c-.39-.39-1.03-.39-1.41 0-.39.39-.39 1.03 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0 .39-.39.39-1.03 0-1.41l-1.06-1.06zm1.06-10.96c.39-.39.39-1.03 0-1.41-.39-.39-1.03-.39-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06zM7.05 18.36c.39-.39.39-1.03 0-1.41-.39-.39-1.03-.39-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s.03.39 1.41 0l1.06-1.06z"/>
              </svg>
              <span>{{ isDarkMode ? 'Light Mode' : 'Dark Mode' }}</span>
            </div>
            <div class="profile-menu-item" @click.stop="openSettings">
              <svg viewBox="0 0 24 24">
                <path d="M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22-.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z"/>
              </svg>
              <span>Settings</span>
            </div>
            <div class="profile-menu-item" @click.stop="logout">
              <svg viewBox="0 0 24 24">
                <path d="M17 7l-1.41 1.41L18.17 11H8v2h10.17l-2.58 2.58L17 17l5-5zM4 5h8V3H4c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h8v-2H4V5z"/>
              </svg>
              <span>Logout</span>
            </div>
          </div>
        </div>
      </div>
  
      <!-- Main chat area -->
      <div class="chat-container" :class="{ 'full-width': !sidebarOpen }">
        <!-- Add top header with profile -->
        <div class="chat-header">
          <div class="mode-selector">
            <select v-model="chatMode" @change="handleModeChange">
              <option value="pdf">Chat with PDF</option>
              <option value="ai">Chat with AI</option>
            </select>
          </div>
          <div class="top-profile-section" @click="toggleTopProfileMenu" v-click-outside="closeTopProfileMenu">
            <div class="top-profile-icon">
              <svg viewBox="0 0 24 24">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/>
              </svg>
            </div>
            <div v-if="showTopProfileMenu" class="top-profile-menu">
              <div class="top-profile-menu-item" @click.stop="toggleTheme">
                <svg viewBox="0 0 24 24">
                  <path v-if="isDarkMode" d="M12 3c.132 0 .263 0 .393 0a7.5 7.5 0 0 0 7.92 12.446a9 9 0 1 7-8.313-12.454z"/>
                  <path v-else d="M12 7c-2.76 0-5 2.24-5 5s2.24 5 5 5 5-2.24 5-5-2.24-5-5-5zM2 13h2c.55 0 1-.45 1-1s-.45-1-1-1H2c-.55 0-1 .45-1 1s.45 1 1 1zm18 0h2c.55 0 1-.45 1-1s-.45-1-1-1h-2c-.55 0-1 .45-1 1s.45 1 1 1zM11 2v2c0 .55.45 1 1 1s1-.45 1-1V2c0-.55-.45-1-1-1s-1 .45-1 1zm0 18v2c0 .55.45 1 1 1s1-.45 1-1v-2c0-.55-.45-1-1-1s-1 .45-1 1zM5.99 4.58c-.39-.39-1.03-.39-1.41 0-.39.39-.39 1.03 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0s.39-1.03 0-1.41L5.99 4.58zm12.37 12.37c-.39-.39-1.03-.39-1.41 0-.39.39-.39 1.03 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0 .39-.39.39-1.03 0-1.41l-1.06-1.06zm1.06-10.96c.39-.39.39-1.03 0-1.41-.39-.39-1.03-.39-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06zM7.05 18.36c.39-.39.39-1.03 0-1.41-.39-.39-1.03-.39-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06z"/>
                </svg>
                <span>{{ isDarkMode ? 'Light Mode' : 'Dark Mode' }}</span>
              </div>
              <div class="top-profile-menu-item" @click.stop="openSettings">
                <svg viewBox="0 0 24 24">
                  <path d="M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22-.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z"/>
                </svg>
                <span>Settings</span>
              </div>
              <div class="top-profile-menu-item" @click.stop="logout">
                <svg viewBox="0 0 24 24">
                  <path d="M17 7l-1.41 1.41L18.17 11H8v2h10.17l-2.58 2.58L17 17l5-5zM4 5h8V3H4c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h8v-2H4V5z"/>
                </svg>
                <span>Logout</span>
              </div>
            </div>
          </div>
        </div>
  
        <!-- Welcome message - shown only when no messages exist -->
        <div class="welcome-message" v-if="currentChat.messages.length === 0">
          <img src="@/assets/intelob_technology_logo.jpeg" alt="DomainLens" class="welcome-logo" />
          <h2>Welcome To Domain Lens</h2>
          <p>How can I help you today?</p>
        </div>
        
        <div class="messages" ref="messagesContainer">
          <div v-for="(msg, index) in currentChat.messages" :key="index" :class="['message', msg.sender]">
              <!-- Handle bot and ai messages -->
  <template v-if="msg.sender === 'bot' || msg.sender === 'ai'">
    <!-- If msg.text is an array -->
    <template v-if="Array.isArray(msg.text)">
      <div v-for="(part, partIndex) in msg.text" :key="partIndex" class="message-part">
        <div v-if="part.type === 'theory'" class="theory-text">{{ part.content }}</div>
        <div v-else-if="part.type === 'code'" class="code-block">
          <div class="code-header">
            <span class="language-label">{{ part.language }}</span>
            <button class="copy-button" @click="copyCode(part.content)">
              <svg viewBox="0 0 24 24" class="copy-icon">
                <path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/>
              </svg>
              Copy
            </button>
          </div>
          <pre><code>{{ part.content }}</code></pre>
        </div>
      </div>
    </template>
    <!-- If msg.text is plain text -->
    <template v-else>
      <div v-for="(part, partIndex) in parseText(msg.text)" :key="partIndex" class="message-part">
        <div v-if="part.type === 'theory'" class="theory-text">{{ part.content }}</div>
        <div v-else-if="part.type === 'code'" class="code-block">
          <div class="code-header">
            <span class="language-label">{{ part.language }}</span>
            <button class="copy-button" @click="copyCode(part.content)">
              <svg viewBox="0 0 24 24" class="copy-icon">
                <path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/>
              </svg>
              Copy
            </button>
          </div>
          <pre><code>{{ part.content }}</code></pre>
        </div>
      </div>
    </template>
  </template>

            <div v-else  class="text">
              <template v-if="msg.sender === 'user'">
                <div v-if="editingMessageIndex === index" class="edit-container">
                  <input 
                    v-model="editingText" 
                    @keyup.enter="sendEditedMessage"
                    @blur="cancelEdit"
                    ref="editInput"
                    class="edit-input"
                  />
                  <div class="edit-actions">
                    <button @click="sendEditedMessage" class="edit-send-btn">Send</button>
                    <button @click="cancelEdit" class="edit-cancel-btn">Cancel</button>
                  </div>
                </div>
                <div v-else class="message-content">
                  {{ msg.text }}
                  <button class="edit-button" @click="startEdit(index)">
                    <svg viewBox="0 0 24 24" class="edit-icon">
                      <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/>
                    </svg>
                  </button>
                </div>
              </template>
              <template v-else>
                {{ msg.text }}
              </template>
            </div>
            
            <!-- Display images if available -->
            <div v-if="msg.images && msg.images.length > 0" class="message-images">
              <div v-for="(image, index) in msg.images" :key="index" class="message-image">
                <img :src="`http://127.0.0.1:8000/get_image/${encodeURIComponent(image.path)}`" 
                     :alt="image.caption || 'Image'" 
                     class="clickable-image" 
                     @click="openImage(image.path)" />
                <p v-if="image.caption" class="image-caption">{{ image.caption }}</p>
              </div>
            </div>
            
            <!-- Display tables if available -->
            <div v-if="msg.tables && msg.tables.length > 0" class="message-tables">
              <div v-for="(table, index) in msg.tables" :key="index" class="message-table">
                <pre class="table-content">{{ table }}</pre>
              </div>
            </div>
            
            <!-- Only show sources for PDF mode responses -->
            <div v-if="msg.references && msg.references.length > 0 && chatMode === 'pdf'" class="sources">
              <div 
                v-for="(ref, refIndex) in msg.references" 
                :key="refIndex" 
                class="source"
                @click="openSource(ref)"
              >
                {{ ref }}
              </div>
            </div>
            
            <!-- Add thought process after bot message -->
            <div v-if="(msg.sender === 'bot' || msg.sender==='ai') && isRequestInProgress && index === currentChat.messages.length - 1" class="thought-process-container">
              <div class="thought-process">
                <div class="thought-process-header">
                  <span>Thought Process</span>
                </div>
                <div class="thought-process-content">
                  <div v-for="(step, stepIndex) in visibleThoughtSteps" :key="stepIndex" class="thought-step">
                    <div class="step-icon">
                      <svg viewBox="0 0 24 24">
                        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm-1-13h2v6h-2zm0 8h2v2h-2z"/>
                      </svg>
                    </div>
                    <div class="step-text">{{ step }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          
          <!-- Thought Process and Typing Indicator -->
          <div v-if="loading" class="loading-container">
            <!-- Thought Process -->
            <div class="thought-process-container">
              <div class="thought-process">
                <div class="thought-process-header">
                  <span>Thought Process</span>
                </div>
                <div class="thought-process-content">
                  <div v-for="(step, stepIndex) in visibleThoughtSteps" :key="stepIndex" class="thought-step">
                    <div class="step-icon">
                      <svg viewBox="0 0 24 24">
                        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm-1-13h2v6h-2zm0 8h2v2h-2z"/>
                      </svg>
                    </div>
                    <div class="step-text">{{ step }}</div>
                  </div>
                </div>
              </div>
            </div>
            
            <!-- Typing indicator -->
            <div class="typing-indicator">
              <div class="typing-dot"></div>
              <div class="typing-dot"></div>
              <div class="typing-dot"></div>
            </div>
          </div>
        </div>
  
        <!-- Floating input box - position changes based on whether it's first message -->
        <div class="input-box" :class="{ 
          'centered-input': true,
          'has-messages': currentChat.messages.length > 0 
        }">
          <input
            v-model="userInput"
            @keyup.enter="sendMessage"
            placeholder="Ask Me Anything..."
            ref="inputField"
            :disabled="isRequestInProgress"
          />
          <button 
            v-if="!isRequestInProgress" 
            @click="sendMessage"
            :disabled="!userInput.trim()"
            class="send-button"
          >
            Send
          </button>
          <button 
            v-else 
            @click="stopResponse"
            class="stop-button send-button"
          >
            Stop
          </button>
        </div>
      </div>
  
      <!-- Rename Chat Modal -->
      <div v-if="showRenameModal" class="modal-overlay" @click.self="cancelRename">
        <div class="modal-content">
          <h3>Rename Chat</h3>
          <input 
            v-model="newChatName" 
            @keyup.enter="confirmRename"
            placeholder="Enter new chat name"
            ref="renameInput"
          />
          <div class="modal-actions">
            <button @click="cancelRename">Cancel</button>
            <button @click="confirmRename" class="primary">Save</button>
          </div>
        </div>
      </div>
  
      <!-- PDF Viewer -->
      <PdfViewer
        v-if="showPdfViewer"
        :file_name="currentPdfFile"
        :page_number="currentPdfPage"
        :is-dark-mode="isDarkMode"
        @close="closePdfViewer"
      />
  
      <!-- Add image viewer modal -->
      <div v-if="showImageModal" class="modal-overlay" @click="closeImageModal">
        <div class="image-modal-content" @click.stop>
          <img :src="`http://127.0.0.1:8000/get_image/${encodeURIComponent(currentImage)}`" 
               :alt="'Full size image'"
               class="modal-image"
          />
          <button class="close-modal-btn" @click="closeImageModal">×</button>
        </div>
      </div>
    </div>
    <div>
      <button @click="logout">Logout</button>
    </div>
  </template>
  
  <script setup>
  import { ref, watch, nextTick, onMounted, computed } from 'vue'
  import { useUserStore } from '../stores/userStore';
  import { useChatStore } from '../stores/ChatStore';
  import axios from 'axios'
  import PdfViewer from './PdfViewer.vue'
  import { v4 as uuidv4 } from 'uuid'
  import { useRouter } from 'vue-router';
  
  const router = useRouter();
  const userStore = useUserStore();
  const chatStore = useChatStore();
  
  // Custom directive to handle clicks outside an element
  const vClickOutside = {
    mounted(el, binding) {
      el.clickOutsideEvent = function(event) {
        if (!(el === event.target || el.contains(event.target))) {
          binding.value()
        }
      }
      document.body.addEventListener('click', el.clickOutsideEvent)
    },
    unmounted(el) {
      document.body.removeEventListener('click', el.clickOutsideEvent)
    }
  }
  
  const userInput = ref('')
  const loading = ref(false)
  const messagesContainer = ref(null)
  const sidebarOpen = ref(true)
  const inputField = ref(null)
  const isDarkMode = ref(false)
  const showProfileMenu = ref(false)
  const hoveredChatIndex = ref(-1)
  const showChatMenu = ref(-1)
  const showRenameModal = ref(false)
  const newChatName = ref('')
  const chatToRename = ref(-1)
  const chatMode = ref('pdf')
  const showTopProfileMenu = ref(false)
  const isRequestInProgress = ref(false)
  const currentRequestId = ref(null)
  
  // Chat history management
  const chatHistory = ref([])
  const currentChatIndex = ref(0)
  
  // Initialize with a new chat
  if (chatHistory.value.length === 0) {
    chatHistory.value.push({ messages: [], name: 'New Chat', lastUsed: Date.now() })
  }
  
  const currentChat = ref(chatHistory.value[currentChatIndex.value])
  
  // Computed property to sort chat history - newest first
  const sortedChatHistory = computed(() => {
    return [...chatHistory.value].sort((a, b) => b.lastUsed - a.lastUsed)
  })
  
  const toggleSidebar = () => {
    sidebarOpen.value = !sidebarOpen.value
  }
  
  const toggleProfileMenu = () => {
    showProfileMenu.value = !showProfileMenu.value
  }

  const parseText = (text) => {
  try {
    // Attempt to parse the text as JSON
    const parsed = JSON.parse(text);
    if (Array.isArray(parsed)) {
      return parsed; // Return the parsed array if valid
    }
  } catch (e) {
    console.warn('Failed to parse text as JSON:', e);
  }

  // Fallback: Treat the entire text as a single "theory" block
  return [{ type: 'theory', content: text }];
};
  
  const closeProfileMenu = () => {
    showProfileMenu.value = false
  }
  
  const toggleTheme = () => {
    isDarkMode.value = !isDarkMode.value
    localStorage.setItem('darkMode', isDarkMode.value)
    closeProfileMenu()
  }
  
  const openSettings = () => {
    alert("Settings would open here")
    closeProfileMenu()
  }
  
  const logout = () => {
    router.push('/');
  }
  
  const closeSidebarOnMobile = () => {
    if (window.innerWidth <= 768) {
      sidebarOpen.value = false
    }
  }
  
  // const startNewChat = () => {
  //   const newChat = { messages: [], name: 'New Chat', lastUsed: Date.now() }
  //   chatHistory.value.unshift(newChat) // Add new chat at the beginning
  //   currentChatIndex.value = 0
  //   currentChat.value = newChat
  //   userInput.value = ''
  //   nextTick(() => {
  //     inputField.value.focus()
  //   })
  // }

  const startNewChat = async () => {
  const newChatName = 'New Chat'; // You can customize this as needed
  const newChat = await chatStore.createNewChat(newChatName); // Create new chat in the store
  if (newChat) {
    chatHistory.value.unshift(newChat); // Add new chat to chatHistory
    currentChatIndex.value = 0; // Set the current chat index to the new chat
    currentChat.value = newChat; // Set the current chat to the new chat
    userInput.value = ''; // Clear the input field
    nextTick(() => {
      inputField.value.focus(); // Focus on the input field
    });
  }
};

  
  // const loadChat = (index) => {
  //   currentChatIndex.value = index
  //   currentChat.value = chatHistory.value[index]
  //   // Update last used timestamp
  //   chatHistory.value[index].lastUsed = Date.now()
  //   scrollToBottom()
  //   closeSidebarOnMobile()
  //   showChatMenu.value = -1
  // }

  const loadChat = async (index) => {
  const selectedChat = sortedChatHistory.value[index]; // Get the selected chat
  await chatStore.selectChat(selectedChat.id); // Call the action to select the chat and fetch messages
  currentChatIndex.value = index; // Update the current chat index
  currentChat.value = selectedChat; 
  scrollToBottom(); // Scroll to the bottom of the messages
  closeSidebarOnMobile(); // Close the sidebar on mobile
  showChatMenu.value = -1; // Close the chat menu
};

  
  const toggleChatMenu = (index) => {
    showChatMenu.value = showChatMenu.value === index ? -1 : index
  }
  
  const renameChat = (index) => {
    chatToRename.value = index
    newChatName.value = chatHistory.value[index].name || getChatPreview(chatHistory.value[index])
    showRenameModal.value = true
    showChatMenu.value = -1
    nextTick(() => {
      document.querySelector('.modal-content input').focus()
    })
  }
  
  const confirmRename = () => {
    if (newChatName.value.trim() && chatToRename.value >= 0) {
      chatHistory.value[chatToRename.value].name = newChatName.value.trim()
      showRenameModal.value = false
      newChatName.value = ''
      chatToRename.value = -1
    }
  }
  
  const cancelRename = () => {
    showRenameModal.value = false
    newChatName.value = ''
    chatToRename.value = -1
  }
  
  const deleteChat = (index) => {
    if (chatHistory.value.length <= 1) {
      alert("You need to keep at least one chat")
      return
    }
    
    if (confirm("Are you sure you want to delete this chat?")) {
      const wasCurrentChat = currentChatIndex.value === index
      chatHistory.value.splice(index, 1)
      
      if (wasCurrentChat) {
        // If we deleted the current chat, load the first available chat
        currentChatIndex.value = 0
        currentChat.value = chatHistory.value[0]
      } else if (currentChatIndex.value > index) {
        // Adjust current chat index if needed
        currentChatIndex.value -= 1
      }
      
      showChatMenu.value = -1
    }
  }
  
  const getChatPreview = (chat) => {
    if (chat.messages.length === 0) return "New Chat"
    const firstUserMessage = chat.messages.find(msg => msg.sender === 'user')
    return firstUserMessage ? firstUserMessage.text.substring(0, 30) + (firstUserMessage.text.length > 30 ? '...' : '') : "Chat"
  }
  
  // Add new function to generate chat name
  const generateChatName = (question) => {
    // Remove question marks and trim whitespace
    const cleanQuestion = question.replace(/\?/g, '').trim()
    // Take first 30 characters and add ellipsis if longer
    return cleanQuestion.length > 30 ? cleanQuestion.substring(0, 30) + '...' : cleanQuestion
  }
  
  // Add axios cancel token source
  const CancelToken = axios.CancelToken;
  const source = ref(null);
  
  const handleModeChange = () => {
    // Don't clear the chat when switching modes
    // Just update the mode for the next message
    console.log(`Switched to ${chatMode.value} mode`)
  }
  
  // Add new refs for thought process
  const thoughtProcessSteps = ref([])
  
  // Add new ref for visible steps
  const visibleThoughtSteps = ref([])
  
  // Add new ref for generating response interval
  const generatingResponseInterval = ref(null)
  
  // Modify updateThoughtProcess function
  const updateThoughtProcess = async (steps) => {
    thoughtProcessSteps.value = steps
    visibleThoughtSteps.value = []
    
    // Show each step with a delay
    for (const step of steps) {
      await new Promise(resolve => setTimeout(resolve, 2000)) // 2 second delay between steps
      visibleThoughtSteps.value.push(step)
      
      // If this is the last step and it's "Generating response...", start repeating it
      if (step === "Generating response..." && steps.indexOf(step) === steps.length - 1) {
        // Clear any existing interval
        if (generatingResponseInterval.value) {
          clearInterval(generatingResponseInterval.value)
        }
        
        // Start new interval to add dots
        let dots = 0
        generatingResponseInterval.value = setInterval(() => {
          dots = (dots + 1) % 4
          const dotsText = '.'.repeat(dots)
          visibleThoughtSteps.value[visibleThoughtSteps.value.length - 1] = `Generating response${dotsText}`
        }, 500)
      }
    }
  }
  
  // Modify sendMessage function
  const sendMessage = async () => {
    if (!userInput.value.trim() || isRequestInProgress.value) return;
  
    // Clear any existing interval
    if (generatingResponseInterval.value) {
      clearInterval(generatingResponseInterval.value)
      generatingResponseInterval.value = null
    }
  
    // If this is the first message in the chat, update the chat name
    if (currentChat.value.messages.length === 0) {
      currentChat.value.name = generateChatName(userInput.value)
    }
  
    // Push user's message
    currentChat.value.messages.push({ sender: 'user', text: userInput.value });
    scrollToBottom();
  
    const messageText = userInput.value;
    const currentChatId = chatStore.activeChatId; 
    userInput.value = '';
    loading.value = true;
    isRequestInProgress.value = true;
  
    // Show initial thought process
    await updateThoughtProcess([
      "Processing your question...",
      "Analyzing the context...",
      chatMode.value === 'pdf' ? "Searching through PDF database..." : "Preparing AI response..."
    ]);
  
    try {
      let response;
      if (chatMode.value === 'pdf') {
        // Update thought process for PDF mode
        await updateThoughtProcess([
          "Question received",
          "Searching through PDF database...",
          "Analyzing relevant content...",
          "Generating response..."
        ]);
        
        response = await axios.post('http://127.0.0.1:8000/ask/', new URLSearchParams({
          question: messageText,
          request_id: Date.now().toString(),
          user_id:userStore.user ? userStore.user.id : null,
          chat_id: currentChatId
        }), {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        })
      } else {
        // Update thought process for AI mode
        await updateThoughtProcess([
          "Question received",
          "Analyzing context...",
          "Generating response..."
        ]);
        
        response = await axios.post('http://127.0.0.1:8000/chat_with_ai/', new URLSearchParams({
          message: messageText,
          request_id: Date.now().toString()
        }), {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        })
      }
  
      // Clear the interval when response is received
      if (generatingResponseInterval.value) {
        clearInterval(generatingResponseInterval.value)
        generatingResponseInterval.value = null
      }
  
      // Add the response to the chat with images and tables
      currentChat.value.messages.push({
        sender: 'bot',
        text: chatMode.value === 'pdf' ? response.data.answer : response.data.response,
        references: chatMode.value === 'pdf' ? response.data.references : [],
        images: chatMode.value === 'pdf' ? response.data.images : [],
        tables: chatMode.value === 'pdf' ? response.data.tables : []
      });
      
      scrollToBottom();
      
    } catch (error) {
      console.error('Error chatting:', error);
      // Clear the interval on error
      if (generatingResponseInterval.value) {
        clearInterval(generatingResponseInterval.value)
        generatingResponseInterval.value = null
      }
    } finally {
      loading.value = false;
      isRequestInProgress.value = false;
      scrollToBottom();
    }
  }
  
  const stopResponse = async () => {
    if (source.value) {
      source.value.cancel('Request cancelled by user');
    }
    
    if (currentRequestId.value) {
      try {
        const stopFormData = new FormData();
        stopFormData.append('request_id', currentRequestId.value);
        await axios.post('http://127.0.0.1:8000/stop_processing', stopFormData);
      } catch (error) {
        console.error('Error stopping request:', error);
      }
    }
    
    loading.value = false;
    isRequestInProgress.value = false;
    source.value = null;
    currentRequestId.value = null
  }
  
  const scrollToBottom = () => {
    nextTick(() => {
      if (messagesContainer.value) {
        messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
      }
    })
  }
  
  // Load chat history from localStorage on mount
  onMounted(async () => {
    // Fetch chat history from the backend when the component is mounted
    await chatStore.fetchChats();
    console.log('Fetched chats:', chatStore.chats);
    // Automatically select the first chat if available
    if (chatStore.chats.length > 0) {
      chatStore.selectChat(chatStore.chats[0].id);
    }
  
    const savedHistory = localStorage.getItem('chatHistory')
    if (savedHistory) {
      chatHistory.value = JSON.parse(savedHistory)
      // Ensure all chats have lastUsed property
      chatHistory.value.forEach(chat => {
        if (!chat.lastUsed) {
          chat.lastUsed = Date.now()
        }
      })
      currentChatIndex.value = 0
      currentChat.value = chatHistory.value[0]
      scrollToBottom()
    }
    chatHistory.value = [...chatStore.chats]; 
    currentChatIndex.value = 0
      currentChat.value = chatHistory.value[0]
      scrollToBottom()

    console.log('Loaded chatHistory:', chatHistory.value)
    
    // Load theme preference
    const savedTheme = localStorage.getItem('darkMode')
    if (savedTheme !== null) {
      isDarkMode.value = savedTheme === 'true'
    }
    
    inputField.value.focus()
    
    // Close sidebar by default on mobile
    if (window.innerWidth <= 768) {
      sidebarOpen.value = false
    }
  })
  
  // Save chat history to localStorage when it changes
  watch(chatHistory, (newHistory) => {
    localStorage.setItem('chatHistory', JSON.stringify(newHistory))
  }, { deep: true })
  
  watch(
    () => chatStore.currentChat,
    (newChat) => {
      // Update the current chat when it changes in the store
      currentChat.value = newChat;
    },
    { immediate: true }
  );
  
  const toggleTopProfileMenu = () => {
    showTopProfileMenu.value = !showTopProfileMenu.value
  }
  
  const closeTopProfileMenu = () => {
    showTopProfileMenu.value = false
  }
  
  // PDF Viewer state
  const showPdfViewer = ref(false)
  const currentPdfFile = ref('')
  const currentPdfPage = ref(1)
  
  // Handle source click
  const openSource = (ref) => {
    // Extract filename and page number from reference
    const match = ref.match(/(.*) - Page (\d+)/)
    if (match) {
      const [, filename, pageNumber] = match
      currentPdfFile.value = filename
      currentPdfPage.value = parseInt(pageNumber)
      showPdfViewer.value = true
    }
  }
  
  const closePdfViewer = () => {
    showPdfViewer.value = false
    currentPdfFile.value = ''
    currentPdfPage.value = 1
  }
  
  // Add copyCode function
  const copyCode = async (code) => {
    try {
      await navigator.clipboard.writeText(code);
      // You could add a toast notification here if you want
      console.log('Code copied to clipboard');
    } catch (err) {
      console.error('Failed to copy code:', err);
    }
  };
  
  // Add new refs for editing functionality
  const editingMessageIndex = ref(-1)
  const editingText = ref('')
  const editInput = ref(null)
  
  // Add new functions for editing
  const startEdit = (index) => {
    editingMessageIndex.value = index
    editingText.value = currentChat.value.messages[index].text
    // Focus the input after the next render
    nextTick(() => {
      if (editInput.value) {
        editInput.value.focus()
      }
    })
  }
  
  const cancelEdit = () => {
    editingMessageIndex.value = -1
    editingText.value = ''
  }
  
  const sendEditedMessage = async () => {
    if (!editingText.value.trim()) return
  
    // Cancel any ongoing request first
    if (isRequestInProgress.value) {
      await stopResponse()
    }
  
    // Update the user's message
    currentChat.value.messages[editingMessageIndex.value].text = editingText.value
  
    // Find the next bot message after the edited user message
    const nextBotMessageIndex = currentChat.value.messages.findIndex(
      (msg, index) => index > editingMessageIndex.value && msg.sender === 'bot'
    )
  
    // If there's a bot message after the edited user message, remove it
    if (nextBotMessageIndex !== -1) {
      currentChat.value.messages.splice(nextBotMessageIndex, 1)
    }
  
    // Send the edited message
    const messageText = editingText.value
    loading.value = true
    isRequestInProgress.value = true
  
    try {
      let response
      if (chatMode.value === 'pdf') {
        response = await axios.post('http://127.0.0.1:8000/ask/', new URLSearchParams({
          question: messageText,
          request_id: Date.now().toString()
        }), {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        })
            // After the question is stored, add the user's message to the active chat in the store
    chatStore.addUserMessageToActiveChat(messageText); // Store the user's message in the chat store
    // Now, add the bot's response to the chat store
    chatStore.addBotMessageToActiveChat(response.data); // Assuming this method exists to add the bot's response

      } else {
        response = await axios.post('http://127.0.0.1:8000/chat_with_ai/', new URLSearchParams({
          message: messageText,
          request_id: Date.now().toString()
        }), {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        })
      }
  
      // Create the new bot message
      const newBotMessage = {
        sender: 'bot',
        text: chatMode.value === 'pdf' ? response.data.answer : response.data.response,
        references: chatMode.value === 'pdf' ? response.data.references : [],
        images: chatMode.value === 'pdf' ? response.data.images : [],
        tables: chatMode.value === 'pdf' ? response.data.tables : []
      }
  
      // Insert the new bot message right after the edited question
      currentChat.value.messages.splice(editingMessageIndex.value + 1, 0, newBotMessage)
  
      // Reset editing state
      editingMessageIndex.value = -1
      editingText.value = ''
      loading.value = false
      isRequestInProgress.value = false
  
      // Scroll to show the new message
      scrollToBottom()
    } catch (error) {
      console.error('Error sending edited message:', error)
      
      // Insert error message right after the edited question
      currentChat.value.messages.splice(editingMessageIndex.value + 1, 0, {
        sender: 'bot',
        text: "Sorry, I couldn't fetch a response.",
        references: []
      })
  
      // Reset editing state even on error
      editingMessageIndex.value = -1
      editingText.value = ''
      loading.value = false
      isRequestInProgress.value = false
      scrollToBottom()
    }
  }
  
  // Add new refs for image modal
  const showImageModal = ref(false)
  const currentImage = ref('')
  
  // Add new functions for image handling
  const openImage = (imagePath) => {
    currentImage.value = imagePath
    showImageModal.value = true
  }
  
  const closeImageModal = () => {
    showImageModal.value = false
    currentImage.value = ''
  }

  // Add new refs for user stats
  const activeUsers = ref(0);
  const approvedUsers = ref(0);
  const pendingRequests = ref([]);

  // Add new functions for user stats
  const fetchUserStats = async () => {
    try {
      const response = await axios.get('http://127.0.0.1:8000/manager/user-stats');
      activeUsers.value = response.data.active_users;
      approvedUsers.value = response.data.approved_users;
      pendingRequests.value = response.data.pending_requests;
    } catch (error) {
      console.error('Error fetching user stats:', error);
    }
  };

  const approveUser = async (userId) => {
    try {
      await axios.post(`http://127.0.0.1:8000/manager/approve/${userId}`);
      fetchUserStats();
    } catch (error) {
      console.error('Error approving user:', error);
    }
  };

  const rejectUser = async (userId) => {
    try {
      await axios.post(`http://127.0.0.1:8000/manager/reject/${userId}`);
      fetchUserStats();
    } catch (error) {
      console.error('Error rejecting user:', error);
    }
  };

  // Fetch user stats on mount
  onMounted(() => {
    fetchUserStats();
  });
  </script>
  
  <style scoped>
  /* Base Styles */
  .app-container {
    display: flex;
    height: 100vh;
    width: 100vw;
    background-color: #f5f5f5;
    position: fixed;
    top: 0;
    left: 0;
    margin: 0;
    padding: 0;
    overflow: hidden;
    transition: background-color 0.3s ease;
  }
  
  .app-container.dark-mode {
    background-color: #1a1a1a;
    color: #ffffff;
  }
  
  /* Sidebar Styles */
  .sidebar {
    width: 250px;
    background-color: #1a1a2e;
    color: white;
    padding: 0;
    overflow-y: hidden;
    border-right: 1px solid #333;
    transition: all 0.3s ease;
    height: 100vh;
    display: flex;
    flex-direction: column;
    z-index: 10;
  }
  
  .dark-mode .sidebar {
    background-color: #1e1e1e;
    border-right: 1px solid #444;
  }
  
  .sidebar-collapsed {
    width: 60px;
    overflow: hidden;
  }
  
  .sidebar-header {
    padding: 15px 10px;
    text-align: center;
    border-bottom: 1px solid #333;
    margin-bottom: 15px;
    background-color: #25253a;
    display: flex;
    align-items: center;
    position: relative;
  }
  
  .dark-mode .sidebar-header {
    background-color: #2d2d2d;
    border-bottom: 1px solid #444;
  }
  
  .sidebar-header h2 {
    color: #fff;
    margin: 0 0 0 10px;
    font-size: 1.2rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1;
    text-align: left;
  }
  
  .sidebar-logo {
    height: 30px;
    width: 30px;
    border-radius: 50%;
    object-fit: cover;
    margin-right: 10px;
  }
  
  .sidebar-collapsed .sidebar-header h2 {
    display: none;
  }
  
  .sidebar-collapsed .sidebar-header {
    justify-content: center;
    padding: 15px 0;
  }
  
  .menu-icon {
    width: 24px;
    height: 24px;
    fill: white;
  }
  
  .sidebar-toggle {
    background: transparent;
    border: none;
    cursor: pointer;
    padding: 5px;
    margin-right: 10px;
  }
  
  .new-chat-btn {
    margin: 0 10px 15px 10px;
    padding: 12px 24px;
    background-color: #007bff;
    color: white;
    border: none;
    border-radius: 24px;
    cursor: pointer;
    font-weight: bold;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    transition: background-color 0.2s ease;
  }
  
  .dark-mode .new-chat-btn {
    background-color: #2d2d2d;
  }
  
  .new-chat-btn:hover {
    background-color: #0056b3;
  }
  
  .dark-mode .new-chat-btn:hover {
    background-color: #404040;
  }
  
  /* Chat History Styles */
  .chat-history {
    flex: 1;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 0 10px;
  }
  
  .history-item {
    padding: 8px 12px;
    cursor: pointer;
    word-break: break-word;
    display: flex;
    justify-content: space-between;
    align-items: center;
    position: relative;
    border-radius: 4px;
    transition: all 0.2s;
  }
  
  .history-item:not(.active):hover {
    background-color: rgba(255, 255, 255, 0.05);
  }
  
  .history-item.active {
    background-color: rgba(74, 74, 90, 0.3);
    border-left: 2px solid #4CAF50;
  }
  
  .dark-mode .history-item.active {
    background-color: rgba(85, 85, 85, 0.3);
  }
  
  .history-text {
    flex: 1;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    padding-right: 10px;
    font-size: 0.9rem;
  }
  
  .history-number {
    width: 100%;
    display: inline-block;
  }
  
  /* Chat Actions Styles */
  .chat-actions {
    position: relative;
  }
  
  .chat-menu-btn {
    background: transparent;
    border: none;
    cursor: pointer;
    padding: 4px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 4px;
  }
  
  .chat-menu-btn:hover {
    background-color: rgba(255, 255, 255, 0.1);
  }
  
  .chat-menu-btn svg {
    width: 20px;
    height: 20px;
    fill: white;
  }
  
  .chat-menu {
    position: absolute;
    right: 0;
    top: 100%;
    background-color: #2a2a3a;
    border-radius: 4px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
    z-index: 10;
    min-width: 150px;
  }
  
  .dark-mode .chat-menu {
    background-color: #333;
  }
  
  .chat-menu-item {
    padding: 8px 12px;
    display: flex;
    align-items: center;
    cursor: pointer;
    transition: background-color 0.2s;
  }
  
  .chat-menu-item:hover {
    background-color: rgba(255, 255, 255, 0.1);
  }
  
  .chat-menu-item svg {
    width: 16px;
    height: 16px;
    fill: white;
    margin-right: 8px;
  }
  
  .chat-menu-item span {
    font-size: 0.9rem;
  }
  
  /* Profile Section Styles */
  .profile-section {
    padding: 15px 10px;
    border-top: 1px solid #333;
    display: flex;
    align-items: center;
    cursor: pointer;
    position: relative;
    margin-top: auto;
  }
  
  .dark-mode .profile-section {
    border-top: 1px solid #444;
  }
  
  .profile-section:hover {
    background-color: rgba(255, 255, 255, 0.1);
  }
  
  .profile-icon {
    width: 24px;
    height: 24px;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  
  .profile-icon svg {
    width: 20px;
    height: 20px;
    fill: white;
  }
  
  .profile-text {
    margin-left: 10px;
    font-size: 0.9rem;
  }
  
  .profile-menu {
    position: absolute;
    bottom: 60px;
    left: 10px;
    width: calc(100% - 20px);
    background-color: #2a2a3a;
    border-radius: 5px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
    z-index: 100;
    overflow: hidden;
  }
  
  .dark-mode .profile-menu {
    background-color: #333;
  }
  
  .profile-menu-item {
    padding: 8px 12px;
    display: flex;
    align-items: center;
    transition: background-color 0.2s;
  }
  
  .profile-menu-item:hover {
    background-color: rgba(255, 255, 255, 0.1);
  }
  
  .profile-menu-item svg {
    width: 18px;
    height: 18px;
    fill: white;
    margin-right: 10px;
  }
  
  .profile-menu-item span {
    font-size: 0.9rem;
  }
  
  /* Chat Container Styles */
  .chat-container {
    flex: 1;
    display: flex;
    flex-direction: column;
    position: relative;
    transition: margin-left 0.3s ease, background-color 0.3s ease;
    background-color: #f5f5f5;
    height: 100vh;
    width: 100%;
    margin: 0;
    padding: 0;
    overflow: hidden;
  }
  
  .dark-mode .chat-container {
    background-color: #1a1a1a;
    color: #ffffff;
  }
  
  .full-width {
    margin-left: 0;
    width: 100vw;
  }
  
  .messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    background-color: #e4e4f3;
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 100vh;
    margin: 20px;
    position: relative;
    min-height: 100%;
    padding-bottom: 200px;
    padding-top: 70px; /* Add more top padding */
  }
  
  .dark-mode .messages {
    background-color: #1a1a1a;
  }
  
  .message {
    margin-bottom: 20px;
    max-width: 80%;
    opacity: 0;
    animation: fadeIn 0.3s ease forwards;
    width: 100%;
  }
  
  @keyframes fadeIn {
    to {
      opacity: 1;
    }
  }
  
  .message.user {
    margin-left: auto;
  }
  
  .message.user .text {
    background: #007bff;
    color: white;
    padding: 12px 16px;
    border-radius: 18px 18px 0 18px;
    max-width: 80%;
    margin-left: auto;
    position: relative;
  }
  
  .dark-mode .message.user .text {
    background: #2d2d2d;
    border: 1px solid rgba(255, 255, 255, 0.1);
  }
  
  .dark-mode .message.user .text:hover {
    border-color: rgba(77, 171, 247, 0.3);
  }
  
  .message.bot .text {
    background: #f8f9fa;
    color: #212529;
    padding: 12px 16px;
    border-radius: 18px 18px 18px 0;
    box-shadow: 0 1px 2px rgba(0,0,0,0.1);
    max-width: 80%;
  }
  
  .dark-mode .message.bot .text {
    background: #2d2d2d;
    color: #ffffff;
  }
  
  .input-box {
    display: flex;
    padding: 16px;
    border-top: 1px solid #ddd;
    background: white;
    transition: all 0.3s ease;
    width: 100%;
    margin: 0;
    position: relative;
    height: 80px;
    box-sizing: border-box;
    z-index: 10;
  }
  
  .dark-mode .input-box {
    background: #1a1a1a;
    border-top: 1px solid #333;
  }
  
  .input-box input {
    flex: 1;
    padding: 12px 16px;
    font-size: 16px;
    border: 1px solid #ccc;
    border-radius: 24px;
    outline: none;
    background: white;
    color: #333;
    width: 100%;
  }
  
  .dark-mode .input-box input {
    background: #2d2d2d;
    color: white;
    border: 1px solid #404040;
  }
  
  .dark-mode .input-box input::placeholder {
    color: #888;
  }
  
  .input-box input:focus {
    border-color: #007bff;
    box-shadow: 0 0 0 2px rgba(0,123,255,0.25);
  }
  
  .dark-mode .input-box input:focus {
    border-color: #404040;
    box-shadow: 0 0 0 2px rgba(64,64,64,0.25);
  }
  
  .input-box button {
    margin-left: 12px;
    padding: 12px 24px;
    background: #007bff;
    color: white;
    border: none;
    border-radius: 24px;
    cursor: pointer;
    font-weight: bold;
    transition: all 0.2s ease;
  }
  
  .dark-mode .input-box button {
    background: #4dabf7;
    color: #1a1a1a;
  }
  
  .input-box button:hover {
    background: #0056b3;
    transform: translateY(-1px);
  }
  
  .dark-mode .input-box button:hover {
    background: #66b5f8;
  }
  
  .input-box button:disabled {
    background: #ccc;
    cursor: not-allowed;
    transform: none;
  }
  
  .dark-mode .input-box button:disabled {
    background: #404040;
    color: #666;
  }
  
  .stop-button {
    background: #dc3545;
    color: white;
    border: none;
    border-radius: 24px;
    cursor: pointer;
    font-weight: bold;
    transition: all 0.2s ease;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    height: 40px;
    width: 100px;
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }
  
  .stop-button:hover {
    background: #c82333;
  }
  
  .input-box input:disabled {
    background: #f5f5f5;
    cursor: not-allowed;
  }
  
  .dark-mode .input-box input:disabled {
    background: #2d2d2d;
    color: #666;
  }
  
  /* Typing Indicator Styles */
  .typing-indicator {
    display: flex;
    padding: 12px 16px;
    background: #110f0f;
    color: white;
    border-radius: 18px 18px 18px 0;
    box-shadow: 0 1px 2px rgba(0,0,0,0.1);
    max-width: 80px;
    margin-left: 0;
  }
  
  .dark-mode .typing-indicator {
    background: #2d2d2d;
  }
  
  .typing-dot {
    width: 8px;
    height: 8px;
    background-color: #fff;
    border-radius: 50%;
    margin: 0 2px;
    animation: typingAnimation 1.4s infinite ease-in-out;
  }
  
  .typing-dot:nth-child(1) {
    animation-delay: 0s;
  }
  
  .typing-dot:nth-child(2) {
    animation-delay: 0.2s;
  }
  
  .typing-dot:nth-child(3) {
    animation-delay: 0.4s;
  }
  
  @keyframes typingAnimation {
    0%, 60%, 100% {
      transform: translateY(0);
    }
    30% {
      transform: translateY(-5px);
    }
  }
  
  /* Update Source Styles */
  .sources {
    margin-top: 8px;
    font-size: 0.9em;
  }
  
  .source {
    display: inline-block;
    margin-right: 8px;
    padding: 4px 8px;
    background-color: rgba(0, 123, 255, 0.1);
    color: #007bff;
    border-radius: 4px;
    cursor: pointer;
    transition: background-color 0.2s;
    font-weight: 500;
  }
  
  .source:hover {
    background-color: rgba(0, 123, 255, 0.2);
  }
  
  .dark-mode .source {
    background-color: rgba(0, 123, 255, 0.2);
    color: #4dabf7;
  }
  
  .dark-mode .source:hover {
    background-color: rgba(0, 123, 255, 0.3);
  }
  
  /* Modal Styles */
  .modal-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(0, 0, 0, 0.5);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 1000;
  }
  
  .modal-content {
    background-color: white;
    padding: 20px;
    border-radius: 8px;
    width: 90%;
    max-width: 400px;
  }
  
  .dark-mode .modal-content {
    background-color: #2d2d2d;
    color: white;
  }
  
  .modal-content h3 {
    margin-top: 0;
    margin-bottom: 15px;
  }
  
  .modal-content input {
    width: 100%;
    padding: 10px;
    margin-bottom: 15px;
    border: 1px solid #ccc;
    border-radius: 4px;
  }
  
  .dark-mode .modal-content input {
    background-color: #333;
    color: white;
    border-color: #555;
  }
  
  .modal-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
  }
  
  .modal-actions button {
    padding: 8px 16px;
    border: none;
    border-radius: 4px;
    cursor: pointer;
  }
  
  .modal-actions button:first-child {
    background-color: #f0f0f0;
  }
  
  .dark-mode .modal-actions button:first-child {
    background-color: #444;
    color: white;
  }
  
  .modal-actions button.primary {
    background-color: #007bff;
    color: white;
  }
  
  .modal-actions button.primary:hover {
    background-color: #0056b3;
  }
  
  /* Welcome message styles */
  .welcome-message {
    text-align: center;
    padding: 20px;
    position: absolute;
    top: 40%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 90%;
    max-width: 600px;
    margin: 0;
    z-index: 1;
    background-color: transparent;
    opacity: 1;
  }
  
  .dark-mode .welcome-message {
    color: #ffffff;
  }
  
  .welcome-logo {
    width: 80px;
    height: 80px;
    border-radius: 50%;
    object-fit: cover;
    margin-bottom: 20px;
  }
  
  .welcome-message h2 {
    font-size: 1.8rem;
    margin-bottom: 10px;
    color: inherit;
  }
  
  .welcome-message p {
    font-size: 1.2rem;
    color: #666;
    margin-bottom: 30px;
  }
  
  .dark-mode .welcome-message p {
    color: #888;
  }
  
  /* Remove the fadeIn animation */
  @keyframes fadeIn {
    to {
      opacity: 0.9;
      transform: translateY(0);
    }
  }
  
  /* Centered input styles */
  .input-box.centered-input {
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    width: 90%;
    max-width: 800px;
    background: white;
    border-radius: 24px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    height: auto;
    padding: 12px 20px;
    transition: all 0.3s ease;
    z-index: 10;
  }
  
  .dark-mode .input-box.centered-input {
    background: #2d2d2d;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  }
  
  .input-box.centered-input input {
    width: 100%;
    padding: 12px 16px;
    font-size: 1rem;
    background: transparent;
    color: #333;
    border: none;
    outline: none;
  }
  
  .dark-mode .input-box.centered-input input {
    color: white;
  }
  
  .input-box.centered-input input::placeholder {
    color: #666;
  }
  
  .dark-mode .input-box.centered-input input::placeholder {
    color: #888;
  }
  
  .input-box.centered-input button {
    position: absolute;
    right: 8px;
    top: 50%;
    transform: translateY(-50%);
    padding: 8px 16px;
    background: #007bff;
    color: white;
    border: none;
    border-radius: 20px;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  
  .dark-mode .input-box.centered-input button {
    background: #4dabf7;
    color: #1a1a1a;
  }
  
  .input-box.centered-input button:hover {
    background: #0056b3;
    transform: translateY(-50%) translateX(-2px);
  }
  
  .dark-mode .input-box.centered-input button:hover {
    background: #66b5f8;
  }
  
  /* Responsive Styles */
  @media (max-width: 768px) {
    .welcome-message {
      width: 95%;
      padding: 15px;
    }
  
    .welcome-logo {
      width: 60px;
      height: 60px;
      margin-bottom: 15px;
       }
  
    .welcome-message h2 {
      font-size: 1.5rem;
    }
  
    .welcome-message p {
      font-size: 1rem;
      margin-bottom: 20px;
    }
  
    .input-box.centered-input {
      width: 95%;
      padding: 10px 16px;
      bottom: 15px;
    }
  
    .input-box.centered-input input {
      padding: 10px 12px;
      font-size: 0.9rem;
    }
  
    .input-box.centered-input button {
      padding: 6px 12px;
      font-size: 0.9rem;
    }
  
    .messages {
      padding-bottom: 160px; /* Increased from 120px to 160px for mobile */
    }
  }
  
  /* Add these new styles */
  .mode-selector {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 20px;
    margin-left: 5px; /* Add a small margin to create a gap */
    padding-left: 0; /* Remove any padding */
    border-bottom: 1px solid #ddd;
    background-color: white;
    margin-left: 0; /* Remove any gap between chat history and dropdown */
  }
  
  .dark-mode .mode-selector {
    background-color: #1a1a1a;
    border-bottom: 1px solid #333;
  }
  
  .mode-selector select {
    padding: 8px 12px;
    border: 1px solid #ccc;
    border-radius: 4px;
    background-color: white;
    color: #333;
    font-size: 14px;
    cursor: pointer;
    outline: none;
    min-width: 150px;
    appearance: none;
    background-image: url("data:image/svg+xml;charset=UTF-8,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23333'%3e%3cpath d='M7 10l5 5 5-5z'/%3e%3c/svg%3e");
    background-repeat: no-repeat;
    background-position: right 8px center;
    background-size: 16px;
    padding-right: 32px;
  }
  
  .dark-mode .mode-selector select {
    background-color: #2d2d2d;
    color: #ffffff;
    border-color: #404040;
    background-image: url("data:image/svg+xml;charset=UTF-8,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23fff'%3e%3cpath d='M7 10l5 5 5-5z'/%3e%3c/svg%3e");
  }
  
  .mode-selector select:hover {
    border-color: #007bff;
  }
  
  .dark-mode .mode-selector select:hover {
    border-color: #4dabf7;
  }
  
  .mode-selector select:focus {
    border-color: #007bff;
    box-shadow: 0 0 0 2px rgba(0, 123, 255, 0.25);
  }
  
  .dark-mode .mode-selector select:focus {
    border-color: #4dabf7;
    box-shadow: 0 0 0 2px rgba(77, 171, 247, 0.25);
  }
  
  .mode-selector select option {
    background-color: white;
    color: #333;
  }
  
  .dark-mode .mode-selector select option {
    background-color: #2d2d2d;
    color: #ffffff;
  }
  
  /* Chat Header Styles */
  .chat-header {
    position: absolute;
    top: 0;
    left: 0; /* Align to the very left edge */
    right: 0; /* Align to the very right edge */
    width: 100%; /* Ensure it spans the full width */
    z-index: 100;
  }
  
  /* Top Profile Styles */
  .top-profile-section {
    position: absolute;
    top: 10px; /* Adjust to align with the header */
    right: 10px; /* Align to the right side */
    cursor: pointer;
  }
  
  .top-profile-icon {
    width: 32px;
    height: 32px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 4px;
    transition: background-color 0.2s;
  }
  
  .top-profile-icon:hover {
    background-color: rgba(0, 0, 0, 0.1);
  }
  
  .dark-mode .top-profile-icon:hover {
    background-color: rgba(255, 255, 255, 0.1);
  }
  
  .top-profile-icon svg {
    width: 24px;
    height: 24px;
    fill: #666;
  }
  
  .dark-mode .top-profile-icon svg {
    fill: #888;
  }
  
  .top-profile-menu {
    position: absolute;
    top: 100%;
    right: 0;
    margin-top: 8px;
    background-color: white;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    min-width: 200px;
    z-index: 1000;
  }
  
  .dark-mode .top-profile-menu {
    background-color: #2d2d2d;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
  }
  
  .top-profile-menu-item {
    padding: 12px 16px;
    display: flex;
    align-items: center;
    cursor: pointer;
    transition: background-color 0.2s;
  }
  
  .top-profile-menu-item:hover {
    background-color: rgba(0, 0, 0, 0.05);
  }
  
  .dark-mode .top-profile-menu-item:hover {
    background-color: rgba(255, 255, 255, 0.05);
  }
  
  .top-profile-menu-item svg {
    width: 20px;
    height: 20px;
    fill: #666;
    margin-right: 12px;
  }
  
  .dark-mode .top-profile-menu-item svg {
    fill: #888;
  }
  
  .top-profile-menu-item span {
    font-size: 14px;
    color: #333;
  }
  
  .dark-mode .top-profile-menu-item span {
    color: #fff;
  }
  
  .message-part {
    margin-bottom: 1rem;
  }
  
  .theory-text {
    white-space: pre-wrap;
    word-break: break-word;
    color: #212529;
  }
  
  .dark-mode .theory-text {
    color: #ffffff;
  }
  
  .code-block {
    background: #f8f9fa;
    border-radius: 4px;
    margin: 0.5rem 0;
    overflow: hidden;
  }
  
  .dark-mode .code-block {
    background: #2d2d2d;
  }
  
  .code-header {
    background: #e9ecef;
    color: #212529;
    padding: 0.5rem 1rem;
    font-size: 0.9em;
    font-family: monospace;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .dark-mode .code-header {
    background: #404040;
    color: #ffffff;
  }
  
  .language-label {
    text-transform: uppercase;
    font-size: 0.8em;
    opacity: 0.8;
  }
  
  .copy-button {
    background: transparent;
    border: 1px solid rgba(0, 0, 0, 0.2);
    color: #212529;
    padding: 4px 8px;
    border-radius: 4px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 0.8em;
    transition: all 0.2s ease;
  }
  
  .dark-mode .copy-button {
    border-color: rgba(255, 255, 255, 0.3);
    color: #ffffff;
  }
  
  .copy-button:hover {
    background: rgba(0, 0, 0, 0.05);
  }
  
  .dark-mode .copy-button:hover {
    background: rgba(255, 255, 255, 0.15);
  }
  
  .code-block pre {
    margin: 0;
    padding: 1rem;
    overflow-x: auto;
  }
  
  .code-block code {
    font-family: 'Fira Code', monospace;
    color: #212529;
    font-size: 0.9em;
    line-height: 1.5;
  }
  
  .dark-mode .code-block code {
    color: #e0e0e0;
  }
  
  .message-content {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
  }
  
  .edit-button {
    background: transparent;
    border: none;
    padding: 4px;
    cursor: pointer;
    opacity: 0;
    transition: opacity 0.2s ease;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  
  .message:hover .edit-button {
    opacity: 0.7;
  }
  
  .edit-button:hover {
    opacity: 1 !important;
  }
  
  .dark-mode .edit-button {
    background: rgba(255, 255, 255, 0.1);
    border-radius: 4px;
    padding: 6px;
  }
  
  .dark-mode .message:hover .edit-button {
    opacity: 1;
    background: rgba(255, 255, 255, 0.15);
  }
  
  .edit-icon {
    width: 16px;
    height: 16px;
    fill: currentColor;
  }
  
  .dark-mode .edit-icon {
    fill: #4dabf7;
  }
  
  .edit-container {
    display: flex;
    flex-direction: column;
    gap: 8px;
    width: 100%;
    background: rgba(255, 255, 255, 0.05);
    padding: 12px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.1);
  }
  
  .dark-mode .edit-container {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
  }
  
  .edit-input {
    width: 100%;
    padding: 8px 12px;
    border: 1px solid #ccc;
    border-radius: 4px;
    font-size: inherit;
    font-family: inherit;
    background: white;
    color: inherit;
  }
  
  .dark-mode .edit-input {
    background: #2d2d2d;
    border: 1px solid #404040;
    color: white;
    box-shadow: 0 0 0 2px rgba(77, 171, 247, 0.2);
  }
  
  .dark-mode .edit-input:focus {
    border-color: #4dabf7;
    box-shadow: 0 0 0 2px rgba(77, 171, 247, 0.3);
    outline: none;
  }
  
  .edit-actions {
    display: flex;
    gap: 8px;
  }
  
  .edit-send-btn, .edit-cancel-btn {
    padding: 6px 12px;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.9em;
    transition: all 0.2s ease;
  }
  
  .edit-send-btn {
    background: #007bff;
    color: white;
  }
  
  .edit-cancel-btn {
    background: #6c757d;
    color: white;
  }
  
  .dark-mode .edit-send-btn {
    background: #4dabf7;
    color: #1a1a1a;
    font-weight: 500;
  }
  
  .dark-mode .edit-send-btn:hover {
    background: #66b5f8;
    transform: translateY(-1px);
  }
  
  .dark-mode .edit-cancel-btn {
    background: #495057;
    color: #e0e0e0;
  }
  
  .dark-mode .edit-cancel-btn:hover {
    background: #5a6268;
    transform: translateY(-1px);
  }
  
  /* Thought Process Styles */
  .thought-process-container {
    width: 100%;
  }
  
  .thought-process {
    background-color: rgba(255, 255, 255, 0.9);
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    overflow: hidden;
    transition: all 0.3s ease;
    margin-bottom: 10px;
  }
  
  .dark-mode .thought-process {
    background-color: rgba(45, 45, 45, 0.9);
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
  }
  
  .thought-process-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 12px;
    background-color: rgba(245, 245, 245, 0.8);
    border-bottom: 1px solid rgba(221, 221, 221, 0.5);
  }
  
  .dark-mode .thought-process-header {
    background-color: rgba(51, 51, 51, 0.8);
    border-bottom: 1px solid rgba(68, 68, 68, 0.5);
  }
  
  .thought-process-header span {
    font-weight: 500;
    color: #333;
    font-size: 0.85em;
  }
  
  .dark-mode .thought-process-header span {
    color: #fff;
  }
  
  .thought-process-content {
    padding: 12px;
    max-height: 150px;
    overflow-y: auto;
  }
  
  .thought-step {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    margin-bottom: 8px;
    animation: slideIn 0.5s ease forwards;
    opacity: 0;
    transform: translateX(-10px);
  }
  
  @keyframes slideIn {
    from {
      opacity: 0;
      transform: translateX(-10px);
    }
    to {
      opacity: 0.9;
      transform: translateX(0);
    }
  }
  
  .step-icon {
    flex-shrink: 0;
    width: 14px;
    height: 14px;
    margin-top: 2px;
  }
  
  .step-icon svg {
    width: 100%;
    height: 100%;
    fill: #007bff;
  }
  
  .dark-mode .step-icon svg {
    fill: #4dabf7;
  }
  
  .step-text {
    font-size: 0.8em;
    color: #666;
    line-height: 1.4;
  }
  
  .dark-mode .step-text {
    color: #888;
  }
  
  @keyframes fadeIn {
    from {
      opacity: 0;
      transform: translateY(5px);
    }
    to {
      opacity: 0.9;
      transform: translateY(0);
    }
  }
  
  /* Update Loading Container Styles */
  .loading-container {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 20px;
    margin-left: 20px;
    width: calc(100% - 40px);
    max-width: 800px;
  }
  
  /* Update Input Box Styles */
  .input-box {
    display: flex;
    padding: 16px;
    border-top: 1px solid #ddd;
    background: white;
    transition: all 0.3s ease;
    width: 100%;
    margin: 0;
    position: relative;
    height: 80px;
    box-sizing: border-box;
    z-index: 10;
  }
  
  .dark-mode .input-box {
    background: #1a1a1a;
    border-top: 1px solid #333;
  }
  
  /* Update Centered Input Styles */
  .input-box.centered-input {
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    width: 90%;
    max-width: 800px;
    background: white;
    border-radius: 24px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    height: auto;
    padding: 12px 20px;
    transition: all 0.3s ease;
    z-index: 10;
  }
  
  /* New chat input position (centered vertically but below welcome message) */
  .input-box.centered-input:not(.has-messages) {
    top: 60%;
    transform: translate(-50%, -50%);
  }
  
  /* After first message input position (bottom) */
  .input-box.centered-input.has-messages {
    bottom: 40px; /* Increased from 30px to 40px */
    transform: translateX(-50%);
  }
  
  .dark-mode .input-box.centered-input {
    background: #2d2d2d;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  }
  
  .input-box.centered-input input {
    width: 100%;
    padding: 12px 16px;
    font-size: 1rem;
    background: transparent;
    color: #333;
    border: none;
    outline: none;
  }
  
  .dark-mode .input-box.centered-input input {
    color: white;
  }
  
  .input-box.centered-input input::placeholder {
    color: #666;
  }
  
  .dark-mode .input-box.centered-input input::placeholder {
    color: #888;
  }
  
  .input-box.centered-input button {
    position: absolute;
    right: 8px;
    top: 50%;
    transform: translateY(-50%);
    padding: 8px 16px;
    background: #007bff;
    color: white;
    border: none;
    border-radius: 20px;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  
  .dark-mode .input-box.centered-input button {
    background: #4dabf7;
    color: #1a1a1a;
  }
  
  .input-box.centered-input button:hover {
    background: #0056b3;
    transform: translateY(-50%) translateX(-2px);
  }
  
  .dark-mode .input-box.centered-input button:hover {
    background: #66b5f8;
  }
  
  /* Update Messages Container Styles */
  .messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    background-color: #e4e4f3;
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 100vh;
    margin: 0;
    position: relative;
    min-height: 100%;
    padding-bottom: 200px;
    padding-top: 70px; /* Add more top padding */
  }
  
  .dark-mode .messages {
    background-color: #1a1a1a;
  }
  
  /* Update Responsive Styles */
  @media (max-width: 768px) {
    .input-box.centered-input {
      width: 95%;
      padding: 10px 16px;
    }
  
    .input-box.centered-input.has-messages {
      bottom: 35px; /* Increased from 25px to 35px for mobile */
    }
  
    .input-box.centered-input input {
      padding: 10px 12px;
      font-size: 0.9rem;
    }
  
    .input-box.centered-input button {
      padding: 6px 12px;
      font-size: 0.9rem;
    }
  
    .messages {
      padding-bottom: 160px; /* Increased from 120px to 160px for mobile */
    }
  }
  
  /* Add new styles for images and tables */
  .message-images {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 10px;
  }
  
  .message-image {
    max-width: 300px;
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  }
  
  .clickable-image {
    width: 100%;
    height: auto;
    cursor: pointer;
    transition: transform 0.2s ease;
  }
  
  .clickable-image:hover {
    transform: scale(1.02);
  }
  
  .image-caption {
    margin-top: 5px;
    font-size: 0.9em;
    color: #666;
    text-align: center;
  }
  
  .dark-mode .image-caption {
    color: #aaa;
  }
  
  .message-tables {
    margin-top: 10px;
  }
  
  .message-table {
    background: #f8f9fa;
    border-radius: 8px;
    padding: 10px;
    margin-bottom: 10px;
    overflow-x: auto;
  }
  
  .dark-mode .message-table {
    background: #2d2d2d;
  }
  
  .table-content {
    white-space: pre;
    font-family: monospace;
    margin: 0;
    color: #212529;
  }
  
  .dark-mode .table-content {
    color: #ffffff;
  }
  
  /* Image modal styles */
  .image-modal-content {
    position: relative;
    max-width: 90vw;
    max-height: 90vh;
    background: white;
    border-radius: 8px;
    overflow: hidden;
  }
  
  .dark-mode .image-modal-content {
    background: #2d2d2d;
  }
  
  .modal-image {
    max-width: 100%;
    max-height: 90vh;
    object-fit: contain;
  }
  
  .close-modal-btn {
    position: absolute;
    top: 10px;
    right: 10px;
    background: rgba(0, 0, 0, 0.5);
    color: white;
    border: none;
    border-radius: 50%;
    width: 30px;
    height: 30px;
    font-size: 20px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: background-color 0.2s ease;
  }
  
  .close-modal-btn:hover {
    background: rgba(0, 0, 0, 0.7);
  }
  </style>