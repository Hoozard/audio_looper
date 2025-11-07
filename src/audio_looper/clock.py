"""
Clock and timing management for tracks.
Each track has its own clock to handle independent BPM.
"""
from typing import Tuple
from .utils import SAMPLE_RATE, BEATS_PER_LOOP, BEATS_PER_BAR, BARS_PER_LOOP


class TrackClock:
    """
    Manages timing and synchronization for a single track.
    Tracks beat position, bar position, and provides quantization.
    """

    def __init__(self, bpm: float):
        """
        Initialize the track clock.

        Args:
            bpm: Beats per minute (60-240)
        """
        self.bpm = bpm
        self._sample_position = 0  # Current sample position in the loop
        self._is_running = False

    @property
    def samples_per_beat(self) -> float:
        """Get the number of samples per beat."""
        beats_per_second = self.bpm / 60.0
        return SAMPLE_RATE / beats_per_second

    @property
    def samples_per_bar(self) -> float:
        """Get the number of samples per bar (4 beats in 4/4 time)."""
        return self.samples_per_beat * BEATS_PER_BAR

    @property
    def samples_per_loop(self) -> int:
        """Get the total number of samples in a 4-bar loop."""
        return int(self.samples_per_beat * BEATS_PER_LOOP)

    @property
    def current_beat(self) -> float:
        """Get the current beat position (0.0 to 16.0)."""
        return (self._sample_position / self.samples_per_beat) % BEATS_PER_LOOP

    @property
    def current_bar(self) -> int:
        """Get the current bar number (0 to 3)."""
        return int(self.current_beat / BEATS_PER_BAR) % BARS_PER_LOOP

    @property
    def current_beat_in_bar(self) -> float:
        """Get the current beat within the current bar (0.0 to 4.0)."""
        return self.current_beat % BEATS_PER_BAR

    @property
    def sample_position(self) -> int:
        """Get the current sample position in the loop."""
        return self._sample_position

    @property
    def is_running(self) -> bool:
        """Check if the clock is running."""
        return self._is_running

    def start(self):
        """Start the clock."""
        self._is_running = True

    def stop(self):
        """Stop the clock."""
        self._is_running = False

    def reset(self):
        """Reset the clock to the beginning of the loop."""
        self._sample_position = 0

    def advance(self, num_samples: int) -> int:
        """
        Advance the clock by a number of samples.

        Args:
            num_samples: Number of samples to advance

        Returns:
            The new sample position
        """
        if not self._is_running:
            return self._sample_position

        self._sample_position += num_samples
        # Wrap around at loop boundary
        loop_samples = self.samples_per_loop
        if self._sample_position >= loop_samples:
            self._sample_position = self._sample_position % loop_samples

        return self._sample_position

    def set_bpm(self, new_bpm: float):
        """
        Update the BPM and adjust sample position proportionally.

        Args:
            new_bpm: New BPM value (60-240)
        """
        # Calculate the current position as a fraction of the loop
        old_loop_samples = self.samples_per_loop
        position_fraction = self._sample_position / old_loop_samples if old_loop_samples > 0 else 0

        # Update BPM
        self.bpm = new_bpm

        # Adjust sample position to maintain relative position in loop
        new_loop_samples = self.samples_per_loop
        self._sample_position = int(position_fraction * new_loop_samples)

    def samples_until_next_bar(self) -> int:
        """
        Calculate the number of samples until the next bar boundary.

        Returns:
            Number of samples until next bar
        """
        samples_in_current_bar = self._sample_position % self.samples_per_bar
        return int(self.samples_per_bar - samples_in_current_bar)

    def is_at_bar_boundary(self, tolerance: int = 10) -> bool:
        """
        Check if we're at or near a bar boundary.

        Args:
            tolerance: Number of samples tolerance for "at boundary"

        Returns:
            True if at bar boundary
        """
        samples_in_current_bar = self._sample_position % self.samples_per_bar
        return samples_in_current_bar < tolerance

    def get_loop_section(self, start_samples: int, num_samples: int) -> Tuple[int, int]:
        """
        Get the start and end indices for a section of the loop,
        handling wrap-around at loop boundaries.

        Args:
            start_samples: Starting sample position
            num_samples: Number of samples in the section

        Returns:
            Tuple of (start_index, end_index) within loop bounds
        """
        loop_samples = self.samples_per_loop
        start_idx = start_samples % loop_samples
        end_idx = (start_samples + num_samples) % loop_samples
        return start_idx, end_idx

    def quantize_to_next_bar(self) -> int:
        """
        Get the sample position of the next bar boundary.

        Returns:
            Sample position of next bar boundary
        """
        samples_until_bar = self.samples_until_next_bar()
        return (self._sample_position + samples_until_bar) % self.samples_per_loop
