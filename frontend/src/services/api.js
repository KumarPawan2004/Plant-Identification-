import axios from 'axios'

export const API_BASE_URL =
  import.meta.env.VITE_API_URL?.replace(/\/+$/, '') || 'http://127.0.0.1:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    Accept: 'application/json',
  },
})

export function getApiErrorMessage(error, fallback = 'An unexpected error occurred.') {
  if (axios.isCancel(error) || error?.code === 'ERR_CANCELED') {
    return 'Request was cancelled.'
  }

  if (error?.code === 'ECONNABORTED') {
    return 'The request timed out. Please verify the backend is running and try again.'
  }

  if (!error?.response) {
    return 'Unable to reach the PlantID backend service. Ensure FastAPI is running at ' + API_BASE_URL + '.'
  }

  const { status, data } = error.response
  const detail = typeof data?.detail === 'string' ? data.detail : null

  if (status === 400) {
    return detail || 'Invalid or unsupported image file. Please upload a valid JPEG or PNG image.'
  }
  if (status === 404) {
    return detail || 'The requested plant record could not be found.'
  }
  if (status === 413) {
    return detail || 'Image exceeds the 10 MB maximum file size limit.'
  }
  if (status === 503) {
    return detail || 'Backend database or model service is temporarily unavailable.'
  }
  if (status >= 500) {
    return detail || 'Internal server error while processing your request.'
  }

  return detail || fallback
}

export async function checkHealth({ signal } = {}) {
  const response = await apiClient.get('/health', { signal, timeout: 12000 })
  return response.data
}

export async function getAllPlants({ signal } = {}) {
  const response = await apiClient.get('/plants/', { signal })
  if (!response?.data || !Array.isArray(response.data.plants)) {
    throw new Error('Unexpected response format from /plants/ endpoint.')
  }
  return response.data
}

export async function getPlantByClass(className, { signal } = {}) {
  if (!className) {
    throw new Error('Plant class name is required.')
  }
  const response = await apiClient.get(
    `/plants/${encodeURIComponent(className)}`,
    { signal }
  )
  if (!response?.data || !response.data.class_name) {
    throw new Error('Unexpected response format from plant detail endpoint.')
  }
  return response.data
}

export async function predictPlant(imageFile, { signal, onUploadProgress } = {}) {
  if (!imageFile) {
    throw new Error('Please select an image before running identification.')
  }

  const formData = new FormData()
  formData.append('file', imageFile)

  const response = await apiClient.post('/predict', formData, {
    signal,
    timeout: 60000,
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress,
  })

  if (!response?.data || !response.data.predicted_plant) {
    throw new Error('Received an empty or malformed prediction response from the server.')
  }

  return response.data
}

export default apiClient
