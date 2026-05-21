import React from 'react'
import VoiceRecorder from './components/VoiceRecorder'
import './App.css'

function App() {
  return (
    <div className="app">
      <div className="container">
        <header className="header">
          <h1>🗺️ 智能相遇地点推荐</h1>
          <p className="subtitle">描述你和朋友的位置，AI 帮你找到最佳相遇地点</p>
        </header>
        <VoiceRecorder />
      </div>
    </div>
  )
}

export default App
