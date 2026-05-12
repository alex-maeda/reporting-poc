# Medical Report UI

A real-time medical transcription and report generation interface built with React, TypeScript, and WebSocket technology. This application provides healthcare professionals with an efficient voice-to-text solution for creating medical reports.

## 🎯 Features

- **Real-time Voice Transcription**: Live audio streaming with WebSocket-based transcription
- **Dual Dictation Modes**:
  - **Agentic Mode**: Free-form dictation with AI-powered report generation
  - **Field-by-Field Mode**: Guided dictation through structured report fields
- **Dynamic Template System**: Support for multiple medical report templates
- **Audio Visualization**: Real-time waveform visualization during recording
- **Session Management**: Pause, resume, and reset recording sessions
- **Manual Editing**: Edit transcripts with automatic report regeneration
- **Responsive Design**: Mobile-friendly interface with adaptive layouts

## 🚀 Tech Stack

- **Frontend Framework**: React 18 with TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Icons**: Lucide React
- **Notifications**: Sonner (toast notifications)
- **Audio Processing**: Web Audio API
- **Real-time Communication**: WebSocket
- **Hosting**: AWS Amplify

## 📋 Prerequisites

Before running this project, ensure you have:

- Node.js (v16 or higher)
- npm or yarn package manager
- Access to the backend API endpoints
- WebSocket server URL
- Modern browser with MediaRecorder API support

## 🛠️ Installation

1. **Clone the repository**

```bash
git clone YOUR_REPO_URL
```

2. **Install dependencies**

```bash
npm install
# or
yarn install
```

3. **Configure environment variables**

Create a `.env` file in the root directory:

```env
VITE_API_BASE_URL=https://your-api-endpoint.com
VITE_WS_URL=wss://your-websocket-endpoint.com
```

4. **Start development server**

```bash
npm run dev
# or
yarn dev
```

The application will be available at `http://localhost:80`

## 🔧 Configuration

### Environment Variables

| Variable            | Description                              | Required |
| ------------------- | ---------------------------------------- | -------- |
| `VITE_API_BASE_URL` | Base URL for REST API endpoints          | Yes      |
| `VITE_WS_URL`       | WebSocket server URL for audio streaming | Yes      |

### API Endpoints

The application expects the following API endpoints:

- `GET /api/v1/templates` - Fetch available report templates
- `POST /api/v1/session/initialize` - Initialize a dictation session
- `POST /api/v1/process` - Process transcript and generate report
- `POST /api/v1/session/{id}/pause` - Pause recording session
- `POST /api/v1/session/{id}/resume` - Resume recording session
- `POST /api/v1/session/{id}/reset` - Reset current session
- `GET /api/v1/session/{id}/field-prompt` - Get current field prompt
- `POST /api/v1/session/{id}/next-field` - Progress to next field

### WebSocket Protocol

**Audio Streaming:**

- Sample Rate: 16,000 Hz
- Format: 16-bit PCM (Int16Array)
- Chunk Size: 4096 samples

## 🎮 Usage

### Starting a Recording Session

1. **Select Template**: Choose a report template from the dropdown
2. **Choose Mode**: Toggle between Agentic or Field-by-Field mode
3. **Start Recording**: Click the microphone button to begin
4. **Grant Permissions**: Allow microphone access when prompted
5. **Dictate**: Speak clearly into your microphone
6. **View Results**: Watch real-time transcription and report generation

### Controlling Recording

- **Pause**: Click the pause button to temporarily stop recording
- **Resume**: Click the play button to continue recording
- **Stop**: Click the stop button to end the session
- **Refresh**: Click the refresh button to reset and start over

### Editing Transcripts

1. **Expand Panel**: Click the chevron to expand the transcript area
2. **Manual Edit**: Edit the transcript text directly
3. **Process**: Click the send button to regenerate the report

## 🔐 Security Considerations

### HTTPS Required

This application **requires HTTPS** for:

- Microphone access via MediaRecorder API
- Secure WebSocket connections (WSS)
- Cookie security and session management

### Permissions

Required browser permissions:

- **Microphone**: For audio recording
- **Clipboard**: For copy/paste functionality (optional)

## 🐛 Troubleshooting

### Microphone Not Working

**Issue**: Cannot start recording or microphone access denied.

**Solutions**:

- Ensure site is served over HTTPS
- Check browser permissions settings
- Verify microphone is not in use by another application
- Try a different browser

### WebSocket Connection Fails

**Issue**: Real-time transcription not working.

**Solutions**:

- Verify `VITE_WS_URL` is correct
- Check network/firewall settings
- Ensure WebSocket server is running
- Check browser console for error messages

### Report Not Generating

**Issue**: Transcript appears but report doesn't generate.

**Solutions**:

- Check `VITE_API_BASE_URL` configuration
- Verify API endpoints are accessible
- Check network tab for failed requests
- Ensure transcript has sufficient content (>5 characters)

### Build Errors

**Issue**: Build fails with TypeScript errors.

**Solutions**:

```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Vite cache
rm -rf node_modules/.vite

# Rebuild
npm run build
```
