import React, { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import './VoiceRecorder.css'

const VoiceRecorder = () => {
  const [isRecording, setIsRecording] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [recordingTime, setRecordingTime] = useState(0)
  const [error, setError] = useState('')
  const [statusMessage, setStatusMessage] = useState('')
  const [playbackUrl, setPlaybackUrl] = useState(null)
  const [playbackLabel, setPlaybackLabel] = useState('')

  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const timerRef = useRef(null)
  const audioRef = useRef(null)
  const playbackObjectUrlRef = useRef(null)

  const API_BASE_URL = 'http://localhost:8013'

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
      if (playbackObjectUrlRef.current) {
        URL.revokeObjectURL(playbackObjectUrlRef.current)
      }
    }
  }, [])

  const startRecording = async () => {
    try {
      setError('')
      setStatusMessage('')
      if (playbackObjectUrlRef.current) {
        URL.revokeObjectURL(playbackObjectUrlRef.current)
        playbackObjectUrlRef.current = null
      }
      setPlaybackUrl(null)
      setPlaybackLabel('')
      
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm'
      })
      
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        await uploadAudio(audioBlob)
        
        stream.getTracks().forEach(track => track.stop())
      }

      mediaRecorder.start()
      setIsRecording(true)
      setRecordingTime(0)

      timerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 1)
      }, 1000)

    } catch (err) {
      console.error('录音失败:', err)
      setError('无法访问麦克风，请检查浏览器权限设置')
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      setIsRecording(false)
      
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
    }
  }

  const uploadAudio = async (audioBlob) => {
    try {
      setIsProcessing(true)
      setStatusMessage('正在处理您的语音...')
      if (playbackObjectUrlRef.current) {
        URL.revokeObjectURL(playbackObjectUrlRef.current)
        playbackObjectUrlRef.current = null
      }
      setPlaybackUrl(null)
      setPlaybackLabel('')

      const formData = new FormData()
      formData.append('audio', audioBlob, 'recording.webm')

      const response = await axios.post(`${API_BASE_URL}/api/process-voice`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        responseType: 'blob',
        timeout: 120000
      })

      const rawCt = response.headers['content-type'] || ''
      const mime = rawCt.split(';')[0].trim().toLowerCase()

      // 后端在「部分成功」时仍返回 JSON，此时 body 是 blob 需按文本解析
      if (mime.includes('application/json')) {
        const text = await response.data.text()
        let data
        try {
          data = JSON.parse(text)
        } catch {
          setError('服务器返回了非 JSON 数据')
          return
        }
        setStatusMessage(data.message || '处理完成（无语音）')
        if (data.recognized_text) {
          setPlaybackLabel(`识别：${data.recognized_text}`)
        }
        setTimeout(() => setStatusMessage(''), 5000)
        return
      }

      let effectiveMime = mime.startsWith('audio/') ? mime : ''
      if (
        !effectiveMime &&
        response.data &&
        typeof response.data.type === 'string' &&
        response.data.type.startsWith('audio/')
      ) {
        effectiveMime = response.data.type.toLowerCase()
      }
      if (!effectiveMime && (mime === '' || mime === 'application/octet-stream')) {
        effectiveMime = 'audio/wav'
      }
      if (!effectiveMime || !effectiveMime.startsWith('audio/')) {
        setError(`预期音频响应，实际 Content-Type: ${rawCt || '(空)'}`)
        return
      }

      setStatusMessage('正在播放推荐结果...')

      const audioBlobOut = new Blob([response.data], { type: effectiveMime })
      const audioUrl = URL.createObjectURL(audioBlobOut)
      playbackObjectUrlRef.current = audioUrl
      setPlaybackUrl(audioUrl)
      setPlaybackLabel('推荐结果语音（可手动重播）')

      const el = audioRef.current
      if (el) {
        el.src = audioUrl
        el.load()
        try {
          await el.play()
          setStatusMessage('播放中…（下方也可手动控制）')
        } catch (playErr) {
          console.warn('自动播放被拦截或失败:', playErr)
          setStatusMessage('无法自动播放：请点下方播放条上的播放按钮')
        }
      }

      setTimeout(() => setStatusMessage(''), 8000)

    } catch (err) {
      console.error('处理失败:', err)
      if (err.code === 'ECONNABORTED') {
        setError('请求超时，请稍后重试')
      } else if (err.response && err.response.data instanceof Blob) {
        try {
          const t = await err.response.data.text()
          const j = JSON.parse(t)
          setError(j.detail || j.message || `服务器错误: ${err.response.status}`)
        } catch {
          setError(`服务器错误: ${err.response.status}`)
        }
      } else if (err.response) {
        setError(`服务器错误: ${err.response.status}`)
      } else if (err.request) {
        setError('无法连接到服务器，请检查后端是否已启动')
      } else {
        setError('处理失败，请重试')
      }
    } finally {
      setIsProcessing(false)
    }
  }

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  return (
    <div className="voice-recorder">
      <div className="recorder-card">
        {error && (
          <div className="message error-message">
            ⚠️ {error}
          </div>
        )}

        {statusMessage && !error && (
          <div className="message status-message">
            ℹ️ {statusMessage}
          </div>
        )}

        <div className="recorder-controls">
          {!isRecording && !isProcessing && (
            <button
              className="btn btn-primary btn-large"
              onClick={startRecording}
            >
              🎤 开始录音
            </button>
          )}

          {isRecording && (
            <div className="recording-active">
              <div className="recording-indicator">
                <span className="pulse"></span>
                <span className="recording-text">正在录音...</span>
              </div>
              <div className="recording-time">{formatTime(recordingTime)}</div>
              <button
                className="btn btn-danger btn-large"
                onClick={stopRecording}
              >
                ⏹️ 停止录音
              </button>
            </div>
          )}

          {isProcessing && (
            <div className="processing">
              <div className="spinner"></div>
              <p>AI 正在为您分析...</p>
            </div>
          )}
        </div>

        {playbackUrl && (
          <div className="playback-panel">
            <p className="playback-hint">{playbackLabel}</p>
            <audio
              className="playback-controls"
              controls
              src={playbackUrl}
              preload="metadata"
            >
              您的浏览器不支持音频播放
            </audio>
          </div>
        )}

        <div className="instructions">
          <h3>📝 使用说明</h3>
          <ol>
            <li>点击"开始录音"按钮</li>
            <li>清晰描述你和朋友的位置，例如：<br/>
                <em>"我在西湖文化广场，我朋友在滨江区网易大厦"</em>
            </li>
            <li>点击"停止录音"</li>
            <li>等待 AI 为您推荐最佳相遇地点</li>
          </ol>
        </div>
      </div>

      <audio ref={audioRef} style={{ display: 'none' }} preload="auto" />
    </div>
  )
}

export default VoiceRecorder
