# Quick Start Guide

## Installation

1. **Navigate to project directory**:
```bash
cd audio_looper
```

2. **Install the package** (recommended):
```bash
pip install -e .
```

This will install the package in development mode along with all dependencies.

**Alternative**: If you prefer to run from the `src/` directory without installation:
```bash
pip install -r requirements.txt
```

3. **Verify installation**:
```bash
python setup.py
```
This will check if all dependencies are installed and show available audio devices.

## Running the App

**If you installed with `pip install -e .`**:
```bash
python -m audio_looper
```

**If you installed with `pip install -r requirements.txt`**:
```bash
cd src
python -m audio_looper
```

## First Time Setup

1. **Select Input Device**:
   - Use the dropdown at the top to select your microphone or audio interface
   - "Default" will use your system's default input device

2. **Test with Track 1**:
   - Click "Play" on Track 1 to start the clock
   - Click "Record" - it will wait for the next bar boundary
   - Make some sound! (sing, play an instrument, tap on the mic)
   - Click "Stop Rec" after a few seconds
   - Your loop should now be playing!

## Basic Workflow

### Creating a Simple Loop

**Track 1** (120 BPM):
1. Click "Play"
2. Click "Record"
3. Record a rhythm or melody for one loop (8 seconds at 120 BPM)
4. Click "Stop Rec"
5. Your loop plays continuously

**Track 2** (Different BPM):
1. Adjust BPM slider to 90 (or any other tempo)
2. Click "Record"
3. Add a complementary part
4. Click "Stop Rec"

**Track 3**:
1. Repeat with another part at yet another BPM!

### Using Global Controls

- **Global Play**: Starts all 3 tracks simultaneously
- **Global Stop**: Stops all 3 tracks

### Overdub vs Overwrite

The app automatically decides:
- **Empty section** → New audio is **layered** on top
- **Occupied section** → New audio **replaces** old audio

This means you can:
- Add layers to empty parts of your loop
- Fix mistakes by recording over them

### Other Controls

- **Clear**: Erase everything on a track
- **Undo**: Restore the track to before your last recording

## Tips

1. **Start Simple**: Begin with one track, get comfortable with the record/playback workflow

2. **Experiment with BPM**: Try different BPMs on each track to create polyrhythmic patterns

3. **Use Undo**: Don't worry about mistakes - the Undo button has your back

4. **Recording is Quantized**: When you hit Record, it waits for the next bar boundary. This keeps everything in sync!

5. **Independent Playback**: You can stop/start individual tracks to layer them in gradually

## Troubleshooting

**"No sound when I record"**
- Check input device selection
- Make sure your microphone is connected and not muted
- Test your microphone in another app first

**"Recording doesn't start"**
- Recording is quantized - it waits for the next bar (up to 4 beats)
- Make sure the track is playing (hit Play first)

**"Audio sounds glitchy"**
- Close other audio applications
- Try increasing block size in `src/audio_looper/utils.py` (line 13)

## Advanced Usage

### Polyrhythms
Set each track to a different BPM that's not a multiple of the others:
- Track 1: 120 BPM
- Track 2: 105 BPM
- Track 3: 135 BPM

This creates shifting, evolving patterns!

### Live Performance
Use the Global Play/Stop to perform with your loops:
- Record several tracks
- Use Global Stop/Play to create dynamics
- Use individual track stops to build up sections

## Next Steps

- Read the full README.md for technical details
- Experiment with different BPMs and recording techniques
- Have fun creating loops!

## Need Help?

If you encounter issues:
1. Run `python setup.py` to verify installation
2. Check the README.md for troubleshooting tips
3. Ensure your audio device permissions are enabled for Python
