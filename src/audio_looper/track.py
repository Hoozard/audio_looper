"""
Track module for audio looper.
Each track manages its own audio buffer, recording, and playback with independent BPM.
"""
from enum import Enum
from typing import Optional
import numpy as np
try:
    from pedalboard import Pedalboard, LowpassFilter, HighpassFilter, Reverb, Gain
    PEDALBOARD_AVAILABLE = True
except ImportError:
    PEDALBOARD_AVAILABLE = False
    print("Warning: pedalboard not available. Effects will be bypassed.")

from .clock import TrackClock
from .utils import (
    SAMPLE_RATE,
    CHANNELS,
    is_silent,
    overdub_audio,
    replace_audio,
    bpm_to_loop_samples,
    calculate_rms,
)


class RecordState(Enum):
    """Recording states for a track."""
    IDLE = "idle"
    WAITING_FOR_BAR = "waiting_for_bar"  # Quantizing to next bar
    RECORDING = "recording"


class Track:
    """
    Represents a single audio track with independent BPM, recording, and playback.
    """

    def __init__(self, track_id: int, bpm: float = 120.0):
        """
        Initialize a track.

        Args:
            track_id: Unique identifier for this track
            bpm: Initial BPM (60-240)
        """
        self.track_id = track_id
        self.clock = TrackClock(bpm)

        # Audio buffers
        self._loop_buffer = self._create_empty_buffer()
        self._undo_buffer = None
        self._record_buffer = []

        # State
        self._record_state = RecordState.IDLE
        self._is_playing = False
        self._record_start_position = 0

        # Audio detection threshold for overdub/overwrite decision
        self._silence_threshold = 0.001

        # Level metering (0.0 to 1.0)
        self._input_level = 0.0
        self._output_level = 0.0

        # Effect parameters
        self._effect_type = "Tempo"  # "Tempo", "Filter", "Reverb", "Gain"
        self._effect_value = 0.0  # Current effect value (meaning depends on effect type)

    def _create_empty_buffer(self) -> np.ndarray:
        """Create an empty audio buffer for the current BPM."""
        samples = bpm_to_loop_samples(self.clock.bpm)
        return np.zeros((samples, CHANNELS), dtype=np.float32)

    @property
    def bpm(self) -> float:
        """Get the current BPM."""
        return self.clock.bpm

    @bpm.setter
    def bpm(self, new_bpm: float):
        """
        Set a new BPM and resize the buffer accordingly.

        Args:
            new_bpm: New BPM value (60-240)
        """
        old_samples = len(self._loop_buffer)
        self.clock.set_bpm(new_bpm)
        new_samples = bpm_to_loop_samples(new_bpm)

        # Resize buffer, preserving audio content proportionally
        if new_samples != old_samples:
            old_buffer = self._loop_buffer
            new_buffer = self._create_empty_buffer()

            # Time-stretch the audio to fit new buffer size
            # Simple approach: resample using linear interpolation
            if old_samples > 0:
                for channel in range(CHANNELS):
                    old_indices = np.linspace(0, old_samples - 1, old_samples)
                    new_indices = np.linspace(0, old_samples - 1, new_samples)
                    new_buffer[:, channel] = np.interp(
                        new_indices,
                        old_indices,
                        old_buffer[:, channel]
                    )

            self._loop_buffer = new_buffer

    @property
    def is_playing(self) -> bool:
        """Check if the track is playing."""
        return self._is_playing

    @property
    def is_recording(self) -> bool:
        """Check if the track is currently recording."""
        return self._record_state == RecordState.RECORDING

    @property
    def is_waiting_to_record(self) -> bool:
        """Check if the track is waiting to start recording."""
        return self._record_state == RecordState.WAITING_FOR_BAR

    @property
    def input_level(self) -> float:
        """Get the current input level (0.0 to 1.0)."""
        return self._input_level

    @property
    def output_level(self) -> float:
        """Get the current output level (0.0 to 1.0)."""
        return self._output_level

    def set_effect_type(self, effect_type: str):
        """
        Set the effect type.

        Args:
            effect_type: Effect type ("Tempo", "Filter", "Reverb", "Gain")
        """
        self._effect_type = effect_type
        # Reset effect value when changing type
        self._effect_value = 0.0

    def set_effect_value(self, value: float):
        """
        Set the effect value.

        Args:
            value: Effect value (meaning depends on effect type)
        """
        self._effect_value = value

    def play(self):
        """Start playing the track."""
        self._is_playing = True
        self.clock.start()

    def stop(self):
        """Stop playing the track."""
        self._is_playing = False
        self.clock.stop()

    def toggle_play(self):
        """Toggle play/stop state."""
        if self._is_playing:
            self.stop()
        else:
            self.play()

    def clear(self):
        """Clear all audio from the track."""
        self._loop_buffer = self._create_empty_buffer()
        self._undo_buffer = None

    def start_recording(self):
        """
        Start recording immediately (unquantized).
        """
        if self._record_state == RecordState.IDLE:
            # Start recording immediately at current position
            self._record_state = RecordState.RECORDING
            self._record_start_position = self.clock.sample_position
            self._record_buffer = []

            # Ensure the track is playing and clock is running
            if not self._is_playing:
                self.play()

    def stop_recording(self):
        """
        Stop recording and commit the recorded audio to the loop buffer.
        """
        if self._record_state == RecordState.RECORDING:
            self._commit_recording()

        self._record_state = RecordState.IDLE
        self._record_buffer = []

    def toggle_recording(self):
        """Toggle recording state."""
        if self._record_state == RecordState.IDLE:
            self.start_recording()
        else:
            self.stop_recording()

    def undo(self):
        """Undo the last recording by restoring the undo buffer."""
        if self._undo_buffer is not None:
            self._loop_buffer = self._undo_buffer.copy()
            self._undo_buffer = None

    def _commit_recording(self):
        """
        Commit recorded audio to the loop buffer.
        Uses smart overdub/overwrite logic based on existing audio content.
        """
        if not self._record_buffer:
            return

        # Save current buffer for undo
        self._undo_buffer = self._loop_buffer.copy()

        # Concatenate recorded chunks
        recorded_audio = np.vstack(self._record_buffer)
        num_recorded_samples = len(recorded_audio)

        # Determine where to place the recorded audio
        start_pos = self._record_start_position
        end_pos = (start_pos + num_recorded_samples) % len(self._loop_buffer)

        # Handle wrap-around
        if end_pos > start_pos:
            # No wrap-around
            self._apply_recording(recorded_audio, start_pos, end_pos)
        else:
            # Wrap-around case: split into two sections
            first_section_length = len(self._loop_buffer) - start_pos
            first_section = recorded_audio[:first_section_length]
            second_section = recorded_audio[first_section_length:]

            self._apply_recording(first_section, start_pos, len(self._loop_buffer))
            self._apply_recording(second_section, 0, end_pos)

    def _apply_recording(self, new_audio: np.ndarray, start_idx: int, end_idx: int):
        """
        Apply recorded audio to the loop buffer using smart overdub/overwrite logic.

        Args:
            new_audio: The recorded audio to apply
            start_idx: Starting index in the loop buffer
            end_idx: Ending index in the loop buffer
        """
        section_length = end_idx - start_idx
        existing_section = self._loop_buffer[start_idx:end_idx]

        # Check if existing section is silent
        if is_silent(existing_section, self._silence_threshold):
            # Overdub: add new audio to existing
            self._loop_buffer[start_idx:end_idx] = overdub_audio(
                existing_section,
                new_audio[:section_length],
                gain=1.0
            )
        else:
            # Overwrite: replace existing audio
            self._loop_buffer[start_idx:end_idx] = new_audio[:section_length]

    def _apply_effects(self, audio: np.ndarray) -> np.ndarray:
        """
        Apply effects to audio output.

        Args:
            audio: Audio buffer to process

        Returns:
            Processed audio buffer
        """
        if not PEDALBOARD_AVAILABLE or self._effect_type == "Tempo":
            return audio

        # Convert to format pedalboard expects
        # Pedalboard expects (channels, samples) while we use (samples, channels)
        audio_transposed = audio.T  # Shape: (channels, samples)

        try:
            if self._effect_type == "Filter":
                # Filter: -100 (low-pass) to +100 (high-pass)
                if self._effect_value < -10:
                    # Low-pass filter
                    # Map -100 to -10 → 20kHz to 500Hz
                    cutoff_freq = 20000 * (1 + self._effect_value / 100.0)
                    cutoff_freq = max(100, cutoff_freq)  # Minimum 100Hz
                    board = Pedalboard([LowpassFilter(cutoff_frequency_hz=cutoff_freq)])
                    audio_transposed = board(audio_transposed, SAMPLE_RATE)
                elif self._effect_value > 10:
                    # High-pass filter
                    # Map 10 to 100 → 20Hz to 2kHz
                    cutoff_freq = 20 * (self._effect_value / 10.0)
                    cutoff_freq = min(cutoff_freq, 5000)  # Maximum 5kHz
                    board = Pedalboard([HighpassFilter(cutoff_frequency_hz=cutoff_freq)])
                    audio_transposed = board(audio_transposed, SAMPLE_RATE)
                # else: bypass (no filter)

            elif self._effect_type == "Reverb":
                # Reverb: 0-100% wet
                if self._effect_value > 0:
                    wet_level = self._effect_value / 100.0
                    board = Pedalboard([Reverb(
                        room_size=0.5 + (wet_level * 0.5),  # 0.5 to 1.0
                        wet_level=wet_level,
                        dry_level=1.0 - wet_level
                    )])
                    audio_transposed = board(audio_transposed, SAMPLE_RATE)

            elif self._effect_type == "Gain":
                # Gain: 0-200% (0 to +6dB)
                if self._effect_value != 100:
                    # Convert percentage to dB
                    if self._effect_value > 0:
                        gain_db = 20 * np.log10(self._effect_value / 100.0)
                    else:
                        gain_db = -60  # Effective silence
                    board = Pedalboard([Gain(gain_db=gain_db)])
                    audio_transposed = board(audio_transposed, SAMPLE_RATE)

        except Exception as e:
            print(f"Error applying effect {self._effect_type}: {e}")

        # Convert back to (samples, channels)
        audio = audio_transposed.T
        return audio.astype(np.float32)

    def process_audio(self, input_audio: Optional[np.ndarray], num_samples: int) -> np.ndarray:
        """
        Process audio for this track: handle recording and return playback audio.

        Args:
            input_audio: Input audio from microphone/input device (or None)
            num_samples: Number of samples to process

        Returns:
            Output audio for this track
        """
        output = np.zeros((num_samples, CHANNELS), dtype=np.float32)

        if not self._is_playing:
            return output

        # Record input audio if recording (recording starts immediately, no quantization)
        if self._record_state == RecordState.RECORDING and input_audio is not None:
            self._record_buffer.append(input_audio.copy())

        # Generate output audio from loop buffer
        current_pos = self.clock.sample_position
        loop_length = len(self._loop_buffer)

        for i in range(num_samples):
            pos = (current_pos + i) % loop_length
            output[i] = self._loop_buffer[pos]

        # Advance the clock
        self.clock.advance(num_samples)

        # Apply effects to output (if not Tempo effect)
        if self._effect_type != "Tempo":
            output = self._apply_effects(output)

        # Calculate input level (when recording)
        if self._record_state == RecordState.RECORDING and input_audio is not None:
            self._input_level = calculate_rms(input_audio)
        else:
            # Decay input level when not recording
            self._input_level *= 0.95

        # Calculate output level (after effects)
        self._output_level = calculate_rms(output)

        return output

    def get_buffer_usage(self) -> float:
        """
        Get the percentage of the buffer that contains audio (not silent).

        Returns:
            Percentage of buffer usage (0.0 to 1.0)
        """
        if len(self._loop_buffer) == 0:
            return 0.0

        # Sample the buffer at regular intervals to check for audio
        sample_points = min(1000, len(self._loop_buffer))
        indices = np.linspace(0, len(self._loop_buffer) - 1, sample_points, dtype=int)

        non_silent_count = 0
        for idx in indices:
            sample = self._loop_buffer[idx]
            if not is_silent(sample, self._silence_threshold):
                non_silent_count += 1

        return non_silent_count / sample_points

    def has_undo(self) -> bool:
        """Check if there's an undo buffer available."""
        return self._undo_buffer is not None
