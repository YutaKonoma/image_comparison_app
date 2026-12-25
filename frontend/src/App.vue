<script setup>
import { ref } from 'vue'
import axios from 'axios'
const API_BASE_URL = 'http://localhost:8080/api'

const folderPath = ref('/data') // デフォルトパス
const threshold = ref(8)
const results = ref([])
const isLoading = ref(false)
const message = ref('')
// const searchMode = ref('pairs')
// const sourceImagePath = ref('')
// const selectedImage = ref(null)
// const selectedFilePreview = ref(null)

// const onFileSelected = async (event) => {
//   const file = event.target.files[0]
//   if (!file) return

//   // 1. 画面にプレビューを表示（ブラウザ内での処理）
//   selectedFilePreview.value = URL.createObjectURL(file)

//   // 2. 検索実行
//   isLoading.value = true
//   const formData = new FormData()
//   formData.append('image', file)
//   formData.append('folder_path', folderPath.value)
//   formData.append('threshold', threshold.value)

//   try {
//     const response = await axios.post(`${API_BASE_URL}/scan-upload`, formData, {
//       headers: { 'Content-Type': 'multipart/form-data' }
//     })
//     results.value = response.data.data
//   } finally {
//     isLoading.value = false
//   }
// }
const scanImages = async () => {
  isLoading.value = true
  results.value = []
  message.value = 'スキャン中...（時間がかかる場合があります）'

  try {
    const response = await axios.post(`${API_BASE_URL}/scan`, {
      path: folderPath.value,
      threshold: threshold.value
    })
    results.value = response.data.data
    message.value = results.value.length > 0 ? `${results.value.length}件見つかりました` : '重複は見つかりませんでした'
  } catch (error) {
    message.value = 'エラーが発生しました'
    console.error(error)
  } finally {
    isLoading.value = false
  }
}

// const findSimilarToSelected = async (path) => {
//   searchMode.value = 'single'
//   sourceImagePath.value = path
//   isLoading.value = true

//   try {
//     const response = await axios.post(`${API_BASE_URL}/find-similar`, {
//       source_path: Path,
//       foler_path: folderPath.value,
//       threshold: threshold.value
//     })
//     results.value = response.data.data
//   } catch(error){
//     console.error(error);
//   } finally {
//     isLoading.value = false
//   }
// }

const getImageUrl = (path) => {
  return `${API_BASE_URL}/image/view?path=${encodeURIComponent(path)}`
}

const openModal = (url) => {
  selectedImage.value = url
}

const closeModal = () => {
  selectedImage.value = null
}

const deleteImage = async (path, index, pairIndex) => {
  if (!confirm('この画像を削除してもよろしいですか？')) return

  try {
    const response = await axios.post(`${API_BASE_URL}/image/delete`, { path })

    if (response.data.status === 'success') {
      alert('削除しました')
      results.value.splice(pairIndex, 1)
    }
  } catch (error) {
    alert('削除に失敗しました')
  }
}
</script>

<template>
  <div class="app-container">
    <header>
      <h1>🖼 Image Cleaner Pro</h1>
    </header>

    <main>
      <!-- <section class="upload-section">
        <h3>🔍 ローカル画像を選択して検索</h3>
        <div class="upload-controls">
          <input type="file" @change="onFileSelected" accept="image/*" id="file-input" hidden />
          <label for="file-input" class="custom-file-upload">📁 画像ファイルを選択</label>

          <div v-if="selectedFilePreview" class="source-preview">
            <span>検索元:</span>
            <img :src="selectedFilePreview" />
          </div>
        </div>
      </section> -->


      <section class="controls">
        <div class="input-group">
          <label>フォルダパス</label>
          <input v-model="folderPath" type="text" placeholder="/data/my_images" />
        </div>
        <div class="input-group">
          <label>類似度しきい値: {{ threshold }}</label>
          <input v-model="threshold" type="range" min="0" max="32" />
        </div>
        <button @click="scanImages" :disabled="isLoading">
          {{ isLoading ? '分析中...' : 'スキャン開始' }}
        </button>
      </section>

      <div class="status-bar">{{ message }}</div>

      <!-- 結果表示エリア -->
      <section class="results-grid">
        <div v-for="(pair, pIdx) in results" :key="pIdx" class="pair-card">
          <div class="pair-container">
            <div v-for="(img_path, idx) in pair" :key="idx" class="image-item">
              <div class="img-wrapper" @click="openModal(getImageUrl(img_path))">
                <img :src="getImageUrl(img_path)" alt="preview" class="zoomable" />
                <div class="zoom-hint">🔍 クリックで拡大</div>
              </div>
              <p class="file-name">{{ img_path.split('/').pop() }}</p>
              <div class="actions">
                <button class="btn-delete" @click="deleteImage(img_path, pIdx)">🗑 削除</button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  </div>
  <Transition name="fade">
    <div v-if="selectedImage" class="modal-overlay" @click.self="closeModal">
      <div class="modal-content">
        <img :src="selectedImage" alt="Zoomed" />
        <button class="close-button" @click="closeModal">✕</button>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
/*
.custom-file-upload {
  display: inline-block;
  padding: 12px 24px;
  cursor: pointer;
  background: #007aff;
  color: white;
  border-radius: 8px;
  font-weight: bold;
}
.source-preview img {
  width: 100px;
  height: 100px;
  object-fit: contain;
  border: 2px solid #007aff;
  border-radius: 8px;
  margin-left: 15px;
} */

.app-container { max-width: 1200px; margin: 0 auto; padding: 2rem; font-family: sans-serif; background: #f8f9fa; min-height: 100vh; }
header h1 { color: #333; text-align: center; margin-bottom: 2rem; }

.controls { background: white; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); display: flex; gap: 1.5rem; align-items: flex-end; margin-bottom: 2rem; }
.input-group { display: flex; flex-direction: column; gap: 0.5rem; flex: 1; }
input[type="text"] { padding: 0.6rem; border: 1px solid #ddd; border-radius: 6px; }
button { padding: 0.7rem 1.5rem; background: #007aff; color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
button:disabled { background: #ccc; }

.status-bar { margin-bottom: 1rem; color: #666; font-weight: bold; }

.results-grid { display: flex; flex-direction: column; gap: 1.5rem; }
.pair-card { background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.05); border: 1px solid #eee; }
.pair-container { display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; }

.image-item { text-align: center; }
.img-wrapper { height: 250px; display: flex; align-items: center; justify-content: center; background: #f0f0f0; border-radius: 8px; overflow: hidden; }
img { max-width: 100%; max-height: 100%; object-fit: contain; }
.file-name { font-size: 0.8rem; color: #777; margin: 0.5rem 0; word-break: break-all; }
.zoomable {
  cursor: zoom-in;
  transition: transform 0.3s ease;
}
.img-wrapper:hover .zoomable {
  transform: scale(1.05);
}
.img-wrapper {
  position: relative;
  cursor: pointer;
}
.zoom-hint {
  position: absolute;
  bottom: 10px;
  background: rgba(0,0,0,0.5);
  color: white;
  font-size: 0.7rem;
  padding: 2px 8px;
  border-radius: 10px;
  opacity: 0;
  transition: 0.3s;
}
.img-wrapper:hover .zoom-hint {
  opacity: 1;
}

/* モーダル（拡大画面）のスタイル */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0, 0, 0, 0.85); /* 暗めの背景 */
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
  cursor: zoom-out;
}

.modal-content {
  position: relative;
  max-width: 90%;
  max-height: 90%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-content img {
  max-width: 100%;
  max-height: 90vh;
  box-shadow: 0 10px 30px rgba(0,0,0,0.5);
  border-radius: 4px;
  cursor: default; /* 画像の上ではカーソルを戻す */
}

.close-button {
  position: absolute;
  top: -40px;
  right: -40px;
  background: none;
  border: none;
  color: white;
  font-size: 2rem;
  cursor: pointer;
}

/* アニメーション（Transition） */
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}

.btn-delete { background: #ff3b30; font-size: 0.8rem; padding: 0.4rem 1rem; }
</style>
