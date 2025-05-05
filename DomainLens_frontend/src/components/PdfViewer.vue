<template>
  <div class="pdf-viewer" :class="{ 'dark-mode': isDarkMode }" :style="{ width: viewerWidth + 'px' }">
    <div class="resize-handle" @mousedown="startResize"></div>
    <div class="pdf-header">
      <h2>{{ pdfData.file_name }}</h2>
      <div class="page-navigation">
        <button @click="prevPage" :disabled="currentPage <= 1">Previous</button>
        <span>Page {{ currentPage }} of {{ totalPages }}</span>
        <button @click="nextPage" :disabled="currentPage >= totalPages">Next</button>
      </div>
      <button class="close-btn" @click="$emit('close')">×</button>
    </div>
    
    <div class="pdf-content" ref="pdfContent">
      <div v-if="loading" class="loading">Loading PDF...</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else class="image-content">
        <div class="image-container" ref="imageContainer">
          <img 
            :src="`http://127.0.0.1:8000/get_pdf_page_image/${pdfData.file_name}/${currentPage}${highlightText ? '?highlight_text=' + encodeURIComponent(highlightText) : ''}`" 
            :alt="`Page ${currentPage} of ${pdfData.file_name}`"
            class="pdf-page-image"
            @load="handleImageLoad"
          />
          <div v-for="(rect, index) in highlightRects" 
               :key="index" 
               class="highlight-rect"
               :style="{
                 left: rect.x1 + 'px',
                 top: rect.y1 + 'px',
                 width: (rect.x2 - rect.x1) + 'px',
                 height: (rect.y2 - rect.y1) + 'px'
               }"
          ></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick, onUnmounted } from 'vue'
import axios from 'axios'

const props = defineProps({
  file_name: {
    type: String,
    required: true
  },
  page_number: {
    type: Number,
    required: true
  },
  isDarkMode: {
    type: Boolean,
    default: false
  },
  highlightText: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['close'])

const pdfData = ref({
  text: '',
  page_number: props.page_number,
  file_name: props.file_name,
  highlighted_text: ''
})
const loading = ref(true)
const error = ref(null)
const currentPage = ref(props.page_number)
const totalPages = ref(1)
const pdfContent = ref(null)
const highlightRects = ref([])
const imageContainer = ref(null)

// Add new refs for resizing
const viewerWidth = ref(600) // Default width
const isResizing = ref(false)
const startX = ref(0)
const startWidth = ref(0)

// Split text into paragraphs for better display
const paragraphs = computed(() => {
  return pdfData.value.text.split('\n\n').filter(p => p.trim())
})

// Load PDF data
const loadPdfData = async () => {
  loading.value = true
  error.value = null
  
  try {
    console.log(`Loading PDF page: ${currentPage.value} of ${props.file_name}`)
    const response = await axios.get(`http://127.0.0.1:8000/get_pdf_page/${props.file_name}/${currentPage.value}`)
    console.log('PDF data loaded:', response.data)
    
    if (!response.data || !response.data.text) {
      throw new Error('Invalid PDF data received')
    }
    
    pdfData.value = response.data
    totalPages.value = response.data.total_pages || 1
  } catch (err) {
    console.error('Error loading PDF:', err)
    error.value = 'Failed to load PDF page. Please try again.'
  } finally {
    loading.value = false
  }
}

// Check if a paragraph contains the highlighted text
const isHighlighted = (paragraph) => {
  if (!pdfData.value.highlighted_text) return false
  
  const highlightedText = pdfData.value.highlighted_text.toLowerCase()
  const paragraphText = paragraph.toLowerCase()
  
  // More sophisticated highlighting - try to find the most relevant part
  if (highlightedText.length > paragraphText.length) {
    return highlightedText.includes(paragraphText)
  }
  
  return paragraphText.includes(highlightedText)
}

// Get the highlighted portion of text
const getHighlightedPortion = (paragraph) => {
  if (!pdfData.value.highlighted_text) return paragraph
  
  const highlightedText = pdfData.value.highlighted_text
  const paragraphText = paragraph
  
  // If the highlighted text is very long, just return the paragraph
  if (highlightedText.length > paragraphText.length) {
    return paragraphText
  }
  
  // Find the position of the highlighted text in the paragraph
  const index = paragraphText.toLowerCase().indexOf(highlightedText.toLowerCase())
  if (index === -1) return paragraphText
  
  // Return the paragraph with the highlighted portion marked
  return paragraphText.substring(0, index) + 
         `<span class="highlighted">${paragraphText.substring(index, index + highlightedText.length)}</span>` + 
         paragraphText.substring(index + highlightedText.length)
}

// Navigation functions
const prevPage = () => {
  if (currentPage.value > 1) {
    currentPage.value--
    loadPdfData()
  }
}

const nextPage = () => {
  if (currentPage.value < totalPages.value) {
    currentPage.value++
    loadPdfData()
  }
}

// Watch for changes in props
watch(() => props.page_number, (newVal) => {
  console.log('Page number changed to:', newVal)
  currentPage.value = newVal
  loadPdfData()
})

watch(() => props.file_name, (newVal) => {
  console.log('File name changed to:', newVal)
  loadPdfData()
})

const handleImageLoad = async (event) => {
  const img = event.target
  const response = await fetch(img.src)
  const highlightRectsHeader = response.headers.get('X-Highlight-Rects')
  
  if (highlightRectsHeader) {
    highlightRects.value = JSON.parse(highlightRectsHeader)
    
    // Scale the highlight rectangles based on the image size
    const scaleX = img.width / img.naturalWidth
    const scaleY = img.height / img.naturalHeight
    
    highlightRects.value = highlightRects.value.map(rect => ({
      x1: rect.x1 * scaleX,
      y1: rect.y1 * scaleY,
      x2: rect.x2 * scaleX,
      y2: rect.y2 * scaleY
    }))
  } else {
    highlightRects.value = []
  }
}

// Add keyboard navigation
const handleKeyDown = (event) => {
  if (event.key === 'ArrowLeft') {
    prevPage()
  } else if (event.key === 'ArrowRight') {
    nextPage()
  }
}

// Add mouse wheel navigation
const handleWheel = (event) => {
  if (event.deltaY > 0) {
    nextPage()
  } else if (event.deltaY < 0) {
    prevPage()
  }
}

// Load data on mount
onMounted(() => {
  console.log('PdfViewer mounted with props:', {
    file_name: props.file_name,
    page_number: props.page_number
  })
  loadPdfData()
  
  // Add event listeners for keyboard and mouse wheel
  window.addEventListener('keydown', handleKeyDown)
  window.addEventListener('wheel', handleWheel)
})

// Clean up event listeners on unmount
onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown)
  window.removeEventListener('wheel', handleWheel)
})

// Add resize handlers
const startResize = (e) => {
  isResizing.value = true
  startX.value = e.clientX
  startWidth.value = viewerWidth.value
  document.addEventListener('mousemove', handleResize)
  document.addEventListener('mouseup', stopResize)
}

const handleResize = (e) => {
  if (!isResizing.value) return
  
  const deltaX = e.clientX - startX.value
  const newWidth = Math.max(300, Math.min(1200, startWidth.value - deltaX))
  viewerWidth.value = newWidth
}

const stopResize = () => {
  isResizing.value = false
  document.removeEventListener('mousemove', handleResize)
  document.removeEventListener('mouseup', stopResize)
}
</script>

<style scoped>
.pdf-viewer {
  position: fixed;
  top: 0;
  right: 0;
  height: 100vh;
  background-color: white;
  box-shadow: -2px 0 10px rgba(0, 0, 0, 0.1);
  z-index: 1000;
  display: flex;
  flex-direction: column;
  transition: all 0.3s ease;
  min-width: 300px;
  max-width: 1200px;
}

.resize-handle {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 8px;
  background-color: rgba(0, 0, 0, 0.1);
  cursor: ew-resize;
  transition: background-color 0.2s;
}

.resize-handle:hover {
  background-color: rgba(0, 0, 0, 0.2);
}

.dark-mode .resize-handle {
  background-color: rgba(255, 255, 255, 0.1);
}

.dark-mode .resize-handle:hover {
  background-color: rgba(255, 255, 255, 0.2);
}

.pdf-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  border-bottom: 1px solid #ddd;
  background-color: #f5f5f5;
}

.dark-mode .pdf-header {
  background-color: #2d2d2d;
  border-bottom: 1px solid #444;
}

.pdf-header h2 {
  margin: 0;
  font-size: 1.2rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 50%;
}

.page-navigation {
  display: flex;
  align-items: center;
  gap: 10px;
}

.page-navigation button {
  padding: 5px 10px;
  background-color: #007bff;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.dark-mode .page-navigation button {
  background-color: #2d2d2d;
}

.page-navigation button:disabled {
  background-color: #ccc;
  cursor: not-allowed;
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

.pdf-content {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  justify-content: center;
  align-items: center;
}

.text-content {
  line-height: 1.6;
}

.paragraph {
  margin-bottom: 16px;
}

.highlighted {
  background-color: rgba(255, 255, 0, 0.3);
  padding: 2px;
  border-radius: 2px;
}

.loading, .error {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
  font-size: 1.2rem;
}

.error {
  color: #dc3545;
}

.dark-mode .error {
  color: #ff6b6b;
}

.image-content {
  width: 100%;
  height: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}

.image-container {
  position: relative;
  display: inline-block;
  max-width: 100%;
  max-height: 100%;
}

.pdf-page-image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.highlight-rect {
  position: absolute;
  background-color: rgba(0, 255, 0, 0.3); /* Green highlight */
  border: 2px solid rgba(0, 200, 0, 0.5); /* Green border */
  pointer-events: none;
  z-index: 1;
}

.dark-mode .highlight-rect {
  background-color: rgba(0, 255, 0, 0.4); /* Brighter green in dark mode */
  border: 2px solid rgba(0, 200, 0, 0.6);
}
</style> 

