import { useEffect, useRef, useState } from 'react'
import { Camera, FileImage, UploadCloud, X } from 'lucide-react'
import Button from '../common/Button'

const MAX_FILE_SIZE = 10 * 1024 * 1024
const ACCEPTED_TYPES = ['image/jpeg', 'image/png']

export function validateImageFile(file) {
  if (!file) {
    return 'No file selected.'
  }

  const nameLower = (file.name || '').toLowerCase()
  const hasValidExtension =
    nameLower.endsWith('.jpg') ||
    nameLower.endsWith('.jpeg') ||
    nameLower.endsWith('.png')

  if (!ACCEPTED_TYPES.includes(file.type) && !hasValidExtension) {
    return 'Unsupported file format. Please upload a JPEG or PNG image.'
  }

  if (file.size === 0) {
    return 'The selected image file is empty.'
  }

  if (file.size > MAX_FILE_SIZE) {
    return 'File size exceeds the 10 MB maximum limit.'
  }

  return null
}

export default function ImageUpload({ onFileSelect, onValidationError, disabled = false }) {
  const fileInputRef = useRef(null)
  const cameraInputRef = useRef(null)
  const videoRef = useRef(null)
  const streamRef = useRef(null)

  const [isDragging, setIsDragging] = useState(false)
  const [cameraOpen, setCameraOpen] = useState(false)
  const [cameraReady, setCameraReady] = useState(false)
  const [cameraError, setCameraError] = useState(null)

  const stopCameraStream = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    setCameraReady(false)
  }

  useEffect(() => {
    return () => {
      stopCameraStream()
    }
  }, [])

  useEffect(() => {
    if (cameraOpen && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current
    }
  }, [cameraOpen])

  const handleFiles = (files) => {
    if (disabled || !files || files.length === 0) return
    const file = files[0]
    const error = validateImageFile(file)
    if (error) {
      onValidationError?.(error)
      return
    }
    onFileSelect?.(file)
  }

  const handleOpenCamera = async () => {
    if (disabled) return
    setCameraError(null)

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      cameraInputRef.current?.click()
      return
    }

    try {
      let stream
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' } },
          audio: false,
        })
      } catch {
        stream = await navigator.mediaDevices.getUserMedia({
          video: true,
          audio: false,
        })
      }

      streamRef.current = stream
      setCameraOpen(true)
      if (videoRef.current) {
        videoRef.current.srcObject = stream
      }
    } catch {
      setCameraError(
        'Camera access was denied or no camera device was found. You can still select an image file.'
      )
      cameraInputRef.current?.click()
    }
  }

  const handleCloseCamera = () => {
    stopCameraStream()
    setCameraOpen(false)
  }

  const handleCapturePhoto = () => {
    const video = videoRef.current
    if (!video || !video.videoWidth || !video.videoHeight) return

    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight

    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)

    canvas.toBlob(
      (blob) => {
        if (!blob) {
          onValidationError?.('Failed to capture image from camera.')
          return
        }
        const capturedFile = new File([blob], `plant-capture-${Date.now()}.jpg`, {
          type: 'image/jpeg',
        })
        handleCloseCamera()
        onFileSelect?.(capturedFile)
      },
      'image/jpeg',
      0.92
    )
  }

  const handleDrop = (event) => {
    event.preventDefault()
    event.stopPropagation()
    setIsDragging(false)
    handleFiles(event.dataTransfer?.files)
  }

  const handleDragOver = (event) => {
    event.preventDefault()
    event.stopPropagation()
    if (!disabled) {
      setIsDragging(true)
    }
  }

  const handleDragLeave = (event) => {
    event.preventDefault()
    event.stopPropagation()
    setIsDragging(false)
  }

  return (
    <div className="space-y-4">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        role="region"
        aria-label="Plant image upload"
        className={`relative rounded-2xl border-2 border-dashed p-8 text-center transition-all sm:p-10 ${
          isDragging
            ? 'border-[#16A34A] bg-[#dcfce7]/50'
            : 'border-[#c8d8c3] bg-white hover:border-[#16A34A]/70'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          disabled={disabled}
          className="sr-only"
          onChange={(e) => {
            handleFiles(e.target.files)
            e.target.value = ''
          }}
        />

        <input
          ref={cameraInputRef}
          type="file"
          accept="image/jpeg,image/png"
          capture="environment"
          disabled={disabled}
          className="sr-only"
          onChange={(e) => {
            handleFiles(e.target.files)
            e.target.value = ''
          }}
        />

        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#dcfce7] text-[#166534]">
          <UploadCloud className="h-7 w-7" />
        </div>

        <h2 className="mt-4 font-sans text-lg font-semibold text-[#172B20]">
          Drag and drop a leaf or plant photograph
        </h2>
        <p className="mx-auto mt-1.5 max-w-md text-sm text-[#64748B]">
          Use a clear, well-lit image centered on the leaves. Supports JPEG and PNG
          files up to 10 MB.
        </p>

        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <Button
            variant="primary"
            disabled={disabled}
            onClick={() => fileInputRef.current?.click()}
          >
            <FileImage className="h-4 w-4" />
            Browse Image
          </Button>

          <Button
            variant="secondary"
            disabled={disabled}
            onClick={handleOpenCamera}
          >
            <Camera className="h-4 w-4" />
            Use Camera
          </Button>
        </div>

        {cameraError && (
          <p className="mt-3 text-xs font-medium text-amber-700">{cameraError}</p>
        )}

        <p className="mt-4 text-xs text-[#64748B]">
          Uploaded images are processed in memory and temporarily deleted immediately
          after inference.
        </p>
      </div>

      {cameraOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Camera capture"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4"
        >
          <div className="w-full max-w-lg overflow-hidden rounded-2xl border border-[#e2e8de] bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#e2e8de] px-5 py-3.5">
              <div className="flex items-center gap-2 text-sm font-semibold text-[#172B20]">
                <Camera className="h-4 w-4 text-[#166534]" />
                Capture Plant Photograph
              </div>
              <button
                type="button"
                onClick={handleCloseCamera}
                aria-label="Close camera"
                className="rounded-lg p-1 text-[#64748B] hover:bg-[#f1f5ed] hover:text-[#172B20] cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="relative bg-black">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                onLoadedMetadata={() => setCameraReady(true)}
                className="max-h-[380px] w-full object-contain"
              />
              {!cameraReady && (
                <div className="absolute inset-0 flex items-center justify-center text-xs text-white/80">
                  Initializing camera stream...
                </div>
              )}
            </div>

            <div className="flex items-center justify-end gap-2.5 border-t border-[#e2e8de] px-5 py-4">
              <Button variant="secondary" size="sm" onClick={handleCloseCamera}>
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                disabled={!cameraReady}
                onClick={handleCapturePhoto}
              >
                <Camera className="h-4 w-4" />
                Capture Photo
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
