# HODOS Voice AI Control System

## Overview

The HODOS Voice AI Control System provides comprehensive voice control for the marketing platform with "Hey HODOS" wake word detection, natural language processing, and real-time audio streaming.

## Features

- ✅ **Hey HODOS Wake Word Detection** - Responds to "Hey HODOS" commands
- ✅ **Whisper API Integration** - High-accuracy speech-to-text 
- ✅ **Natural Language Processing** - Understands marketing commands naturally
- ✅ **Multi-Language Support** - 9 languages supported
- ✅ **Real-Time Streaming** - WebSocket-based audio streaming
- ✅ **Voice Feedback** - Text-to-speech responses
- ✅ **Command Execution** - Direct integration with marketing operations

## Quick Start

### 1. Installation

```bash
# Install voice processing dependencies
pip install openai pydub webrtcvad pvporcupine speechrecognition gtts

# Set API keys
export OPENAI_API_KEY='your-openai-api-key'
export PORCUPINE_ACCESS_KEY='your-porcupine-key'  # Optional
```

### 2. API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/voice-control/process-audio` | POST | Process voice command from audio file |
| `/api/v1/voice-control/process-text` | POST | Process text-based command (testing) |
| `/api/v1/voice-control/stream/{session_id}` | WebSocket | Real-time voice streaming |
| `/api/v1/voice-control/status` | GET | System status and capabilities |
| `/api/v1/voice-control/session/start` | POST | Start voice session |
| `/api/v1/voice-control/session/{id}/end` | POST | End voice session |

### 3. Voice Commands

All commands start with "Hey HODOS" followed by your request:

#### Campaign Management
- `"Hey HODOS, launch campaign for [product name]"`
- `"Hey HODOS, optimize all running campaigns"`
- `"Hey HODOS, pause Facebook ads"`
- `"Hey HODOS, set budget to $5000 for Google campaign"`

#### Analytics & Reporting  
- `"Hey HODOS, what's my ROI today?"`
- `"Hey HODOS, show me analytics"`
- `"Hey HODOS, generate report for last week"`

#### Help & Support
- `"Hey HODOS, help"`
- `"Hey HODOS, what can you do?"`

## Usage Examples

### File Upload Example
```bash
curl -X POST "http://localhost:8000/api/v1/voice-control/process-audio" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "audio=@voice_command.wav" \
  -F "language=en"
```

### WebSocket Streaming Example
```javascript
// Connect to voice streaming
const ws = new WebSocket('ws://localhost:8000/api/v1/voice-control/stream/session123');

// Send audio chunks
ws.onopen = () => {
    // Send audio data as binary
    ws.send(audioChunkBuffer);
};

// Receive responses
ws.onmessage = (event) => {
    const response = JSON.parse(event.data);
    if (response.type === 'voice_response') {
        console.log('Command result:', response.message);
        
        // Play audio response if available
        if (response.audio_response) {
            const audioData = base64ToArrayBuffer(response.audio_response);
            playAudio(audioData);
        }
    }
};
```

### Text Command Example
```bash
curl -X POST "http://localhost:8000/api/v1/voice-control/process-text" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -G \
  --data-urlencode "text=Hey HODOS, show me today's analytics" \
  --data-urlencode "language=en"
```

## Supported Languages

| Code | Language | Native Name |
|------|----------|-------------|
| en | English | English |
| es | Spanish | Español |
| fr | French | Français |
| de | German | Deutsch |
| it | Italian | Italiano |
| pt | Portuguese | Português |
| ja | Japanese | 日本語 |
| ko | Korean | 한국어 |
| zh | Chinese | 中文 |

## Configuration

### Environment Variables

```bash
# Required for speech-to-text
OPENAI_API_KEY=your_openai_api_key

# Optional for enhanced wake word detection
PORCUPINE_ACCESS_KEY=your_porcupine_access_key

# Optional audio processing settings
VOICE_SAMPLE_RATE=16000
VOICE_CHUNK_DURATION=0.5
VOICE_COMMAND_TIMEOUT=10
```

### Audio Requirements

- **Format**: WAV, MP3, M4A, FLAC
- **Sample Rate**: 16kHz (recommended)
- **Channels**: Mono or Stereo
- **Max Size**: 25MB per file
- **Duration**: Up to 30 seconds per command

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Audio Input   │───▶│  Wake Word      │───▶│  Speech-to-Text │
│  (Microphone/   │    │  Detection      │    │  (Whisper API)  │
│   File Upload)  │    │  (Hey HODOS)    │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                        │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Voice Response │◀───│  Command        │◀───│  Intent         │
│  (Text-to-      │    │  Execution      │    │  Recognition    │
│   Speech)       │    │  System         │    │  (NLP/AI)       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Error Handling

The system includes comprehensive error handling:

- **Audio Format Errors**: Invalid file formats are rejected
- **Transcription Failures**: Fallback mechanisms for audio processing
- **Command Parsing Errors**: Suggestions for similar valid commands
- **Execution Failures**: Detailed error messages with context
- **Session Timeouts**: Automatic cleanup of expired sessions

## Security Features

- **Input Validation**: All audio files validated for size and format
- **Rate Limiting**: Prevents abuse with tiered limits
- **Authentication**: All endpoints require valid user tokens
- **Audio Sanitization**: Audio data is processed securely
- **Session Management**: Secure session handling with timeouts

## Performance

- **Real-Time Processing**: < 2 second response time
- **Concurrent Sessions**: Supports multiple simultaneous users
- **Efficient Buffering**: Optimized audio chunk processing
- **Resource Management**: Automatic cleanup of temporary files
- **Caching**: Session data cached for performance

## Testing

Run the test suite to verify functionality:

```bash
# Test core functionality (no dependencies required)
python3 test_voice_control_standalone.py

# Test full system (requires dependencies)
python3 test_voice_control.py
```

## Troubleshooting

### Common Issues

1. **"Wake word not detected"**
   - Ensure clear pronunciation of "Hey HODOS"
   - Check audio quality and background noise
   - Verify microphone permissions

2. **"Transcription failed"**
   - Check OPENAI_API_KEY is set correctly
   - Verify audio format is supported
   - Ensure internet connectivity

3. **"Command not understood"**
   - Use exact command patterns from documentation
   - Try the help command: "Hey HODOS, help"
   - Check for typos in voice commands

4. **"WebSocket connection failed"**
   - Verify session is started first
   - Check authentication token
   - Ensure WebSocket support in client

### Debug Mode

Enable debug logging:
```python
import logging
logging.getLogger("voice_control").setLevel(logging.DEBUG)
```

## Integration Examples

### Frontend Integration
```typescript
// Initialize voice control
const voiceControl = new HodosVoiceControl({
    apiBase: 'http://localhost:8000',
    token: userToken,
    language: 'en'
});

// Start listening
await voiceControl.startListening();

// Handle responses
voiceControl.onResponse((response) => {
    console.log('Voice command result:', response);
    displayResult(response.data);
});
```

### Mobile Integration
```swift
// iOS Swift example
import Speech
import AVFoundation

class HodosVoiceController {
    func startVoiceRecognition() {
        // Connect to WebSocket
        // Send audio chunks
        // Handle responses
    }
}
```

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the test results for functionality verification
3. Consult the API documentation for detailed endpoint specs

---

**Voice AI Control System v1.0** - HODOS Marketing Platform