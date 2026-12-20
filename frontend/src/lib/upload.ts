/**
 * Chunked upload of inspection evidence (photos and walkthrough videos).
 *
 * 1. Declare the file  2. send it in chunks (each retried a few times)  3. ask the server to check and store it.
 * XMLHttpRequest is used for the chunks because fetch can't report upload progress.
 */
import { API_URL, ApiError, api, del, post, tokenStore } from '@/lib/api'
import type { Media, MediaKind } from '@/lib/types'

interface UploadSession {
  media_id: number
  kind: MediaKind
  chunk_size: number
  chunk_count: number
}

export interface UploadOptions {
  roomId: number | null
  onProgress: (fraction: number) => void
  signal: AbortSignal
}

const RETRIES = 3

function sendChunk(url: string, blob: Blob, onProgress: (loaded: number) => void, signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('PUT', url)
    const token = tokenStore.get()
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`)
    xhr.setRequestHeader('Content-Type', 'application/octet-stream')
    xhr.upload.onprogress = (e) => onProgress(e.loaded)
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) return resolve()
      let message = `Upload failed (${xhr.status})`
      try {
        message = JSON.parse(xhr.responseText).detail ?? message
      } catch {
        /* no JSON body */
      }
      reject(new ApiError(xhr.status, message))
    }
    xhr.onerror = () => reject(new ApiError(0, 'Connection lost while uploading'))
    xhr.onabort = () => reject(new DOMException('Upload cancelled', 'AbortError'))
    signal.addEventListener('abort', () => xhr.abort(), { once: true })
    xhr.send(blob)
  })
}

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms))

export async function uploadEvidence(inspectionId: number, file: File, { roomId, onProgress, signal }: UploadOptions) {
  const session = await post<UploadSession>(`/inspections/${inspectionId}/uploads`, {
    filename: file.name,
    size: file.size,
    content_type: file.type,
    room_id: roomId,
  })
  try {
    let done = 0
    for (let i = 0; i < session.chunk_count; i++) {
      const blob = file.slice(i * session.chunk_size, (i + 1) * session.chunk_size)
      for (let attempt = 1; ; attempt++) {
        try {
          await sendChunk(
            `${API_URL}/uploads/${session.media_id}/chunks/${i}`,
            blob,
            (loaded) => onProgress((done + loaded) / file.size),
            signal,
          )
          break
        } catch (err) {
          // Retry network hiccups and server errors; give up on cancel or a rejected chunk.
          const retryable = err instanceof ApiError && (err.status === 0 || err.status >= 500)
          if (!retryable || attempt >= RETRIES) throw err
          await wait(1000 * attempt)
        }
      }
      done += blob.size
      onProgress(done / file.size)
    }
    // The server now checks the file (videos take a moment).
    return await api<Media>(`/uploads/${session.media_id}/complete`, { method: 'POST', signal })
  } catch (err) {
    // Throw away the unfinished upload (ignore errors: the server also clears stale ones).
    del(`/inspection-media/${session.media_id}`).catch(() => {})
    throw err
  }
}

/** Read a video's length in the browser, so too-long videos are caught before uploading. */
export function videoDuration(file: File): Promise<number | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const video = document.createElement('video')
    video.preload = 'metadata'
    const finish = (value: number | null) => {
      URL.revokeObjectURL(url)
      resolve(value)
    }
    video.onloadedmetadata = () => finish(Number.isFinite(video.duration) ? video.duration : null)
    video.onerror = () => finish(null) // e.g. a codec this browser can't read: the server checks it
    setTimeout(() => finish(null), 8000)
    video.src = url
  })
}
