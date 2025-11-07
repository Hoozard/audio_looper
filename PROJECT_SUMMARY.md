# Audio Looper - Project Summary

## Project Goal

Create a **Python-based GUI-equipped audio looper** with independent BPM control per track, featuring:
- Multi-track recording and playback (3 tracks)
- 4-bar loop operation in 4/4 time
- Real-time audio effects processing
- Professional-grade DSP using Spotify Pedalboard
- Cross-platform GUI using BeeWare/Toga

**Inspiration**: CHOMPI's Multi-FX engine - single knob/slider to access different effects

## Completed Features

### Core Looping Functionality

1. **3 Independent Tracks**
   - Each track has independent BPM control (60-240 BPM, default 120)
   - Tracks can run at different tempos simultaneously (polyrhythmic capability)
   - 4-bar loops (16 beats in 4/4 time)
   - Each track maintains its own clock and buffer

2. **Smart Recording System**
   - **Unquantized recording** - starts immediately when button pressed
   - **Smart overdub/overwrite logic**:
     - Empty sections → Overdub (layer audio on top)
     - Occupied sections → Overwrite (replace existing audio)
   - Uses RMS threshold detection (0.001) for silence detection
   - Undo functionality per track

3. **Audio Input Configuration**
   - Device selection dropdown (similar to Ableton)
   - Automatic mono-to-stereo conversion
   - Dynamic channel configuration (queries device capabilities)
   - Handles 1-channel (mono) and 2-channel (stereo) devices

### Visual Feedback & Metering

4. **Real-Time Audio Level Meters**
   - Input meter: Shows recording level
   - Output meter: Shows playback level
   - Updates at 10 Hz using Toga's async task system
   - Square-root scaling for better visual response

5. **Bar/Beat Timing Visualization**
   - Bar indicator: "Bar: 2/4" (current bar in 4-bar loop)
   - Beat indicator: "Beat: 3/4" (current beat within bar)
   - Progress bar: Visual representation of loop position (0-100%)
   - Real-time updates help with recording timing decisions

### Multi-FX Engine (CHOMPI-Inspired)

6. **Effect Selector + Universal Slider**
   - Single slider controls different effects based on selection
   - Four effect types:
     - **Tempo** (60-240 BPM): Adjusts track playback speed
     - **Filter** (-100 to +100):
       - Left side: Low-pass filter (cuts highs)
       - Center: Bypass
       - Right side: High-pass filter (cuts lows)
     - **Reverb** (0-100%): Wet/dry mix control
     - **Gain** (0-200%): Volume control (100% = unity)
   - Dynamic slider reconfiguration when switching effects
   - Real-time DSP processing using Spotify Pedalboard

7. **Global Controls**
   - **Global Play/Stop**: Start/stop all tracks simultaneously
   - **Global Align**: Reset all tracks to position 0 (perfect sync)

## Technical Architecture

### Project Structure

```
audio_looper/
├── README.md              # User documentation
├── PROJECT_SUMMARY.md     # This file - technical overview
├── QUICKSTART.md          # Quick start guide
├── setup.py               # Installation verification
├── requirements.txt       # Python dependencies
├── pyproject.toml         # BeeWare/setuptools configuration
└── src/audio_looper/
    ├── __init__.py        # Package initialization
    ├── __main__.py        # Entry point (python -m audio_looper)
    ├── app.py             # BeeWare/Toga GUI application
    ├── audio_engine.py    # Audio I/O management (sounddevice)
    ├── track.py           # Track class (recording, playback, effects)
    ├── clock.py           # Timing & synchronization per track
    └── utils.py           # Audio processing utilities
```

### Core Components

#### 1. AudioEngine (audio_engine.py)
- Manages sounddevice I/O streams
- Routes audio to/from tracks
- Handles device selection and channel configuration
- Mixes all track outputs
- Converts mono input to stereo

**Key Features**:
- Dynamic channel configuration (queries device capabilities)
- Shape compatibility handling (mono/stereo conversion)
- Real-time audio callback (512-sample blocks)

#### 2. Track (track.py)
- Self-contained track with independent BPM
- Loop buffer management (dynamically resized on BPM change)
- Recording state machine (IDLE → RECORDING)
- Smart overdub/overwrite logic (RMS-based silence detection)
- Effect processing integration (Pedalboard)
- Level metering (input/output RMS calculation)

**Key Features**:
- Independent clock per track (polyrhythmic capability)
- Undo buffer for last recording
- Real-time effect processing
- 4-bar loop buffer (size depends on BPM)

#### 3. TrackClock (clock.py)
- Beat/bar tracking for each track
- Sample position management
- Loop wrap-around handling
- BPM adjustment with position preservation

**Key Features**:
- Current bar (0-3), beat (0-16), beat-in-bar (0-4) tracking
- Samples per beat/bar/loop calculation
- Reset to position 0 (used by Global Align)

#### 4. AudioLooperApp (app.py)
- BeeWare/Toga GUI implementation
- Async background task for meter updates (10 Hz)
- Event handlers for all controls
- Widget management and state updates

**Key Features**:
- Cross-platform GUI (macOS, Windows, Linux)
- Real-time UI updates via async tasks
- Multi-FX slider dynamic reconfiguration

### Audio Processing Pipeline

```
Input Device (Mono/Stereo)
    ↓
[Audio Engine - Input Processing]
    ↓ (converts mono → stereo if needed)
[Track - Recording Buffer] (if recording)
    ↓
[Track - Loop Buffer Playback]
    ↓
[Track - Effect Processing] (Pedalboard)
    ↓ (Filter/Reverb/Gain)
[Audio Engine - Mixing] (sum all tracks)
    ↓ (clip to prevent digital clipping)
[Audio Engine - Shape Conversion] (stereo/mono for output)
    ↓
Output Device (Mono/Stereo)
```

### Effect Processing Details

**Pedalboard Integration**:
- Uses Spotify's Pedalboard library (C++ backend, highly optimized)
- Format conversion: (samples, channels) ↔ (channels, samples)
- Effects applied per-track before mixing
- Bypass when effect at neutral position (optimization)

**Effect Implementations**:

1. **Filter** (track.py:290-306)
   - Low-pass: `cutoff = 20kHz * (1 + value/100)`, range: 500Hz-20kHz
   - High-pass: `cutoff = 20Hz * (value/10)`, range: 20Hz-2kHz
   - Bypass zone: -10 to +10

2. **Reverb** (track.py:308-317)
   - Room size: 0.5 + (wet_level * 0.5)
   - Wet/dry mix based on slider value
   - 0% = completely dry, 100% = completely wet

3. **Gain** (track.py:319-328)
   - Convert percentage to dB: `gain_db = 20 * log10(value/100)`
   - 0% = -60dB (effectively silent)
   - 100% = 0dB (unity gain)
   - 200% = +6dB (2x volume)

## Technical Specifications

### Audio Configuration
- **Sample Rate**: 44.1 kHz
- **Channels**: Stereo (2 channels)
- **Block Size**: 512 samples (~11ms latency)
- **Format**: 32-bit float
- **Loop Length**: 4 bars = 16 beats in 4/4 time

### Loop Duration by BPM
- 60 BPM: 16 seconds per loop
- 120 BPM: 8 seconds per loop (default)
- 240 BPM: 4 seconds per loop

### Dependencies
```
sounddevice>=0.4.6   # Audio I/O
numpy>=1.24.0        # Audio processing
toga>=0.4.0          # Cross-platform GUI
pedalboard>=0.7.0    # Real-time audio effects
```

## Key Implementation Decisions

### 1. Independent BPM Per Track
**Rationale**: Allows polyrhythmic experimentation (unusual for loopers)
**Implementation**: Each track has its own TrackClock that advances at its own rate
**Challenge**: Different loop lengths mean tracks drift in/out of sync
**Solution**: Global Align button to resynchronize when needed

### 2. Unquantized Recording
**Rationale**: More intuitive and responsive (user requested change)
**Implementation**: Recording starts immediately at current sample position
**Trade-off**: Less precise than quantized, but more flexible

### 3. Smart Overdub/Overwrite
**Rationale**: Automatic mode is more intuitive than manual toggle
**Implementation**: RMS threshold detection (0.001) determines if section is silent
**Behavior**:
- RMS < threshold → Overdub (layer)
- RMS ≥ threshold → Overwrite (replace)

### 4. Mono-to-Stereo Conversion
**Rationale**: Many microphones are mono, but tracks process stereo
**Implementation**: Duplicate mono channel to both L/R channels
**Location**: Audio engine callback (audio_engine.py:172-179)

### 5. Toga Async for GUI Updates
**Rationale**: Background threads can't update Toga widgets safely
**Implementation**: Use `add_background_task()` with async/await
**Benefit**: Proper thread-safe GUI updates at 10 Hz

## Installation & Usage

### Installation
```bash
cd audio_looper
pip install -e .  # Installs package in editable mode
```

### Running
```bash
python -m audio_looper
```

### Basic Workflow
1. Select input device from dropdown
2. Verify "Audio Status: Running" appears
3. Click "Play" on Track 1 to start the clock
4. Click "Record" to start recording (immediate start)
5. Make sound (sing, play instrument, etc.)
6. Click "Record" again to stop
7. Loop plays continuously
8. Adjust effect selector and slider to apply effects
9. Use "Global Align" to sync all tracks to position 0

## Known Limitations & Design Choices

### Current Limitations
1. **Fixed loop length**: Always 4 bars (could be extended to 1/2/4/8 bars)
2. **No save/load**: Loops are not persisted (future enhancement)
3. **No waveform display**: Only meters, no visual waveform
4. **3 tracks only**: Hard-coded (could be configurable)

### Performance Considerations
- Pedalboard is very efficient (Spotify production-grade)
- 512-sample blocks = ~11ms processing time
- No noticeable latency with effects enabled
- Can run 3 tracks with effects on typical laptop

## Bug Fixes & Iterations

### Major Bugs Fixed
1. **Toga Slider API**: Changed `range=(60,240)` to `min=60, max=240`
2. **Pack properties**: Deprecated `padding` → `margin`
3. **Channel mismatch**: Stereo track output vs mono device output
4. **Selection widget error**: ListSource index lookup failure
5. **Background thread GUI updates**: Threading → Toga async tasks

### Feature Iterations
1. **Recording timing**: Quantized → Unquantized (user preference)
2. **BPM control**: Simple slider → Multi-FX selector + universal slider
3. **Level meters**: Added after user couldn't verify audio input/output

## Future Enhancement Ideas

### Suggested Features
1. **Save/Load Sessions**: Export/import loop projects
2. **Waveform Display**: Visual representation of loop buffer
3. **Variable Loop Length**: 1, 2, 4, or 8 bar options
4. **More Effects**: Delay, Chorus, Distortion, Compression
5. **MIDI Sync**: Sync with external MIDI clock
6. **Export Audio**: Render loops to WAV/MP3
7. **More Tracks**: Configurable number of tracks (3-8)
8. **Volume Faders**: Per-track volume control separate from gain effect
9. **Pan Control**: Stereo positioning per track
10. **Metronome**: Click track for timing reference

### Technical Improvements
1. **Buffer Size Configuration**: Allow user to adjust latency vs stability
2. **Performance Monitoring**: CPU usage display
3. **Effect Presets**: Save/recall effect configurations
4. **Hot-swappable Effects**: Chain multiple effects per track
5. **Keyboard Shortcuts**: Record/play with keyboard keys

## Development Notes

### Design Philosophy
- **Simplicity**: One-knob approach inspired by CHOMPI
- **Flexibility**: Independent BPM enables creative experimentation
- **Responsiveness**: Real-time feedback via meters and timing displays
- **Professional Quality**: Spotify Pedalboard for production-grade DSP

### Code Quality
- **Modular Architecture**: Clean separation of concerns
- **Type Hints**: Python type annotations throughout
- **Error Handling**: Graceful degradation (e.g., pedalboard fallback)
- **Documentation**: Comprehensive docstrings and comments

### Testing Approach
- **Manual Testing**: Interactive GUI testing during development
- **Audio Verification**: Real-time monitoring of input/output
- **Device Compatibility**: Tested with various input devices
- **Performance Testing**: Verified low-latency operation

## Credits & Technologies

### Technologies Used
- **Python 3.8+**: Core language
- **BeeWare/Toga**: Cross-platform GUI framework
- **sounddevice**: Audio I/O library
- **NumPy**: Audio buffer processing
- **Spotify Pedalboard**: Real-time audio effects (C++ backend)

### Inspiration
- **CHOMPI**: Multi-FX single-knob design philosophy
- **Ableton Live**: Input device selection UX
- **Boss RC-505**: Loop station functionality

## Project Timeline

This project was developed in a single session with the following progression:

1. **Initial Implementation**:
   - Basic looper structure with 3 tracks
   - BPM control and quantized recording
   - Audio engine with sounddevice

2. **Bug Fixes & Refinements**:
   - Fixed Toga API compatibility issues
   - Resolved audio channel mismatch problems
   - Implemented proper async GUI updates

3. **Feature Enhancements**:
   - Added level meters and timing visualization
   - Changed to unquantized recording
   - Implemented Multi-FX engine with Pedalboard

4. **Final Features**:
   - Global Align functionality
   - Complete Multi-FX integration (Filter/Reverb/Gain)
   - Documentation and polish

## Conclusion

This project successfully delivers a **professional-grade audio looper** with unique features:
- **Polyrhythmic capability** (independent BPM per track)
- **CHOMPI-inspired Multi-FX engine** (one slider, multiple effects)
- **Smart recording logic** (automatic overdub/overwrite)
- **Real-time visual feedback** (meters and timing displays)
- **Production-quality DSP** (Spotify Pedalboard)

The looper is fully functional and ready for creative experimentation!

---

*Last Updated: 2025-01-07*
*Project Status: ✅ Complete*
