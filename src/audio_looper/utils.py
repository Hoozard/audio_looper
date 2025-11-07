"""
Utility functions for audio processing and calculations.
"""
import numpy as np


# Audio configuration constants
SAMPLE_RATE = 44100  # Hz
CHANNELS = 2  # Stereo
BLOCK_SIZE = 512  # Audio buffer block size
BARS_PER_LOOP = 4  # 4-bar loops
BEATS_PER_BAR = 4  # 4/4 time signature
BEATS_PER_LOOP = BARS_PER_LOOP * BEATS_PER_BAR  # 16 beats


def bpm_to_loop_duration(bpm: float) -> float:
    """
    Calculate the duration of a 4-bar loop in seconds based on BPM.

    Args:
        bpm: Beats per minute (60-240)

    Returns:
        Loop duration in seconds
    """
    beats_per_second = bpm / 60.0
    duration = BEATS_PER_LOOP / beats_per_second
    return duration


def bpm_to_loop_samples(bpm: float) -> int:
    """
    Calculate the number of audio samples in a 4-bar loop based on BPM.

    Args:
        bpm: Beats per minute (60-240)

    Returns:
        Number of samples in the loop
    """
    duration = bpm_to_loop_duration(bpm)
    samples = int(duration * SAMPLE_RATE)
    return samples


def calculate_rms(audio_data: np.ndarray) -> float:
    """
    Calculate the Root Mean Square (RMS) energy of audio data.

    Args:
        audio_data: Audio samples as numpy array

    Returns:
        RMS energy value
    """
    if audio_data.size == 0:
        return 0.0
    return np.sqrt(np.mean(audio_data ** 2))


def is_silent(audio_data: np.ndarray, threshold: float = 0.001) -> bool:
    """
    Check if audio data is silent (below threshold).

    Args:
        audio_data: Audio samples as numpy array
        threshold: RMS threshold below which audio is considered silent

    Returns:
        True if audio is silent, False otherwise
    """
    rms = calculate_rms(audio_data)
    return rms < threshold


def mix_audio(audio1: np.ndarray, audio2: np.ndarray, gain1: float = 1.0, gain2: float = 1.0) -> np.ndarray:
    """
    Mix two audio buffers together with optional gain adjustment.

    Args:
        audio1: First audio buffer
        audio2: Second audio buffer
        gain1: Gain multiplier for first buffer
        gain2: Gain multiplier for second buffer

    Returns:
        Mixed audio buffer
    """
    # Ensure both buffers have the same shape
    min_len = min(len(audio1), len(audio2))
    mixed = audio1[:min_len] * gain1 + audio2[:min_len] * gain2
    return mixed


def overdub_audio(existing: np.ndarray, new: np.ndarray, gain: float = 1.0) -> np.ndarray:
    """
    Overdub (layer) new audio on top of existing audio.

    Args:
        existing: Existing audio buffer
        new: New audio to layer
        gain: Gain multiplier for new audio

    Returns:
        Combined audio buffer
    """
    return mix_audio(existing, new, 1.0, gain)


def replace_audio(existing: np.ndarray, new: np.ndarray, start_idx: int, end_idx: int) -> np.ndarray:
    """
    Replace a section of audio with new audio.

    Args:
        existing: Existing audio buffer
        new: New audio to insert
        start_idx: Starting index for replacement
        end_idx: Ending index for replacement

    Returns:
        Audio buffer with replaced section
    """
    result = existing.copy()
    length = min(end_idx - start_idx, len(new))
    result[start_idx:start_idx + length] = new[:length]
    return result


def normalize_audio(audio: np.ndarray, target_level: float = 0.9) -> np.ndarray:
    """
    Normalize audio to a target peak level.

    Args:
        audio: Audio buffer to normalize
        target_level: Target peak level (0.0 to 1.0)

    Returns:
        Normalized audio buffer
    """
    if audio.size == 0:
        return audio

    max_val = np.abs(audio).max()
    if max_val > 0:
        return audio * (target_level / max_val)
    return audio


def clamp(value: float, min_value: float, max_value: float) -> float:
    """
    Clamp a value between min and max.

    Args:
        value: Value to clamp
        min_value: Minimum value
        max_value: Maximum value

    Returns:
        Clamped value
    """
    return max(min_value, min(value, max_value))
