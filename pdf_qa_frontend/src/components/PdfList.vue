<template>
  <div class="pdf-list" :class="{ 'dark-mode': isDarkMode }">
    <div class="pdf-list-header">
      <h2>Available PDFs</h2>
      <button class="close-btn" @click="$emit('close')">×</button>
    </div>
    
    <div class="pdf-list-content">
      <div v-if="loading" class="loading">Loading PDFs...</div>
      <div v-else-if="pdfs.length === 0" class="no-pdfs">
        No PDFs available in the database.
      </div>
      <div v-else class="pdf-items">
        <div 
          v-for="(pdf, index) in pdfs" 
          :key="index" 
          class="pdf-item"
          @click="viewPdf(pdf)"
        >
          <div class="pdf-name">{{ pdf.file_name }}</div>
          <div class="pdf-pages">{{ pdf.pages.length }} pages</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const props = defineProps({
  isDarkMode: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['close', 'view-pdf'])

const pdfs = ref([])
const loading = ref(true)

// Load PDFs from the database
const loadPdfs = async () => {
  loading.value = true
  try {
    const response = await axios.get('http://127.0.0.1:8000/list_pdfs/')
    pdfs.value = response.data.pdfs
  } catch (error) {
    console.error('Error loading PDFs:', error)
  } finally {
    loading.value = false
  }
}

// View a specific PDF
const viewPdf = (pdf) => {
  emit('view-pdf', {
    file_name: pdf.file_name,
    page_number: 1
  })
}

// Load PDFs on mount
onMounted(() => {
  loadPdfs()
})
</script>

<style scoped>
.pdf-list {
  position: fixed;
  top: 0;
  right: 0;
  width: 50%;
  height: 100vh;
  background-color: white;
  box-shadow: -2px 0 10px rgba(0, 0, 0, 0.1);
  z-index: 1000;
  display: flex;
  flex-direction: column;
  transition: all 0.3s ease;
}

.dark-mode.pdf-list {
  background-color: #1a1a1a;
  color: #ffffff;
}

.pdf-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  border-bottom: 1px solid #ddd;
  background-color: #f5f5f5;
}

.dark-mode .pdf-list-header {
  background-color: #2d2d2d;
  border-bottom: 1px solid #444;
}

.pdf-list-header h2 {
  margin: 0;
  font-size: 1.2rem;
}

.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: #666;
}

.dark-mode .close-btn {
  color: #aaa;
}

.pdf-list-content {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.loading, .no-pdfs {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
  font-size: 1.2rem;
  color: #666;
}

.dark-mode .loading, .dark-mode .no-pdfs {
  color: #aaa;
}

.pdf-items {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.pdf-item {
  padding: 15px;
  border: 1px solid #ddd;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.dark-mode .pdf-item {
  border-color: #444;
}

.pdf-item:hover {
  background-color: #f5f5f5;
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.dark-mode .pdf-item:hover {
  background-color: #2d2d2d;
}

.pdf-name {
  font-weight: bold;
  margin-bottom: 5px;
}

.pdf-pages {
  font-size: 0.9rem;
  color: #666;
}

.dark-mode .pdf-pages {
  color: #aaa;
}
</style> 