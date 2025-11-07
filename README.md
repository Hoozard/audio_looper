# Audio Looper

A Python-based multi-track audio looper with independent BPM control and BeeWare GUI.

## Features

- **3 Independent Tracks** - Each with its own BPM control (60-240 BPM, default 120)
- **4-Bar Loops** - Operates in 4-bar loops with 4/4 time signature (16 beats per loop)
- **Smart Recording** - Automatic overdub on empty sections, overwrite on occupied sections
- **Quantized Recording** - Recording starts at the next bar boundary for perfect timing
- **Comprehensive Controls**:
  - Play/Stop per track
  - Clear button per track
  - Undo last recording per track
  - Global play/stop for all tracks
- **Audio Input Selection** - Choose your input device (microphone, interface, etc.)
- **Cross-Platform** - Built with BeeWare for macOS, Windows, and Linux support

## Installation

### Prerequisites

- Python 3.8 or higher
- pip

### Setup

1. Navigate to the project directory:
```bash
cd audio_looper
```

2. Install the package in development mode (this will also install all dependencies):
```bash
pip install -e .
```

Alternatively, if you want to run from the `src/` directory without installation:
```bash
pip install -r requirements.txt
```

## Running the Application

### Option 1: Run as a Python module (after pip install -e .)
```bash
python -m audio_looper
```

### Option 2: Run from src directory (without installation)
```bash
cd src
python -m audio_looper
```

### Option 3: Run with Briefcase (BeeWare)
```bash
briefcase dev
```

### Option 3: Build a native app (optional)
```bash
briefcase create
briefcase build
briefcase run
```

## Usage Guide

### Audio Setup

1. **Select Input Device**: Use the dropdown at the top to select your audio input device (microphone, audio interface, etc.)

### Recording Workflow

For each track:

1. **Set BPM**: Adjust the BPM slider (60-240). Each track can have a different tempo.

2. **Start Recording**:
   - Click the "Record" button
   - Recording will automatically start at the next bar boundary (quantized)
   - The button will change to "Stop Rec"

3. **Stop Recording**:
   - Click "Stop Rec" to finish recording
   - The audio will be committed to the track's loop buffer

4. **Smart Overdub/Overwrite**:
   - If you record over an **empty section** → Audio is **overdubbed** (layered)
   - If you record over an **occupied section** → Audio is **overwritten** (replaced)

### Playback Controls

**Per-Track Controls**:
- **Play/Stop** - Start or stop playback for that track
- **Clear** - Erase all audio from the track
- **Undo** - Undo the last recording on the track

**Global Controls**:
- **Global Play** - Start all tracks simultaneously
- **Global Stop** - Stop all tracks simultaneously

### Independent BPM

Each track can run at a different BPM:
- Track 1: 120 BPM (8-second loop)
- Track 2: 90 BPM (10.67-second loop)
- Track 3: 150 BPM (6.4-second loop)

The tracks will naturally drift in and out of sync, creating interesting polyrhythmic patterns!

## Technical Details

### Architecture

- **Audio Engine** (`audio_engine.py`): Manages audio I/O using sounddevice
- **Track** (`track.py`): Individual track with recording, playback, and buffer management
- **Clock** (`clock.py`): Timing and synchronization for each track's independent BPM
- **Utils** (`utils.py`): Audio processing utilities (RMS calculation, mixing, etc.)
- **App** (`app.py`): BeeWare/Toga GUI application

### Audio Specifications

- **Sample Rate**: 44.1 kHz
- **Channels**: Stereo (2 channels)
- **Block Size**: 512 samples
- **Format**: 32-bit float

### Recording Logic

1. **Quantization**: When you press Record, the system waits for the next bar boundary
2. **Silence Detection**: Uses RMS energy threshold (0.001) to detect silent sections
3. **Overdub**: If RMS < threshold → Add new audio to existing
4. **Overwrite**: If RMS ≥ threshold → Replace existing audio

## Troubleshooting

### No Audio Input/Output

- Check that your audio device is properly connected
- Try selecting a different input device from the dropdown
- Ensure your system audio permissions allow the app to access the microphone

### Audio Glitches or Dropouts

- Try adjusting the block size in `utils.py` (increase for stability, decrease for lower latency)
- Close other audio-intensive applications
- Check CPU usage

### Recording Not Starting

- Ensure the track is playing (click Play button)
- Recording is quantized - it waits for the next bar boundary (up to 4 beats)
- Check that an input device is selected

## Development

### Project Structure

```
audio_looper/
├── README.md
├── requirements.txt
├── pyproject.toml
└── src/
    └── audio_looper/
        ├── __init__.py
        ├── __main__.py
        ├── app.py
        ├── audio_engine.py
        ├── track.py
        ├── clock.py
        └── utils.py
```

### Key Components

- **AudioEngine**: Central audio routing and device management
- **Track**: Self-contained track with independent BPM, recording state, and audio buffers
- **TrackClock**: Beat/bar tracking and quantization logic
- **AudioLooperApp**: Toga-based GUI application

## License

MIT

## Credits

Built with:
- [BeeWare/Toga](https://beeware.org/) - Cross-platform GUI framework
- [sounddevice](https://python-sounddevice.readthedocs.io/) - Audio I/O
- [NumPy](https://numpy.org/) - Audio processing

## Future Enhancements

Potential features for future versions:
- Level meters for each track
- Visual waveform display
- Save/load loop sessions
- Export to audio files
- MIDI sync
- Effects (reverb, delay, filters)
- More than 3 tracks
- Variable loop length (1, 2, 4, 8 bars)
