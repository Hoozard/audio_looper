"""
Audio engine for managing audio I/O using sounddevice.
"""
from typing import List, Dict, Optional, Callable
import numpy as np
import sounddevice as sd
from .utils import SAMPLE_RATE, CHANNELS, BLOCK_SIZE
from .track import Track


class AudioEngine:
    """
    Manages audio input/output streams and routing audio to/from tracks.
    """

    def __init__(self, num_tracks: int = 3):
        """
        Initialize the audio engine.

        Args:
            num_tracks: Number of tracks to create
        """
        self.num_tracks = num_tracks
        self.tracks: List[Track] = []
        self._stream: Optional[sd.Stream] = None
        self._is_running = False
        self._global_playing = False

        # Input device selection
        self._input_device = None
        self._output_device = None
        self._input_channels = 1  # Default to mono input
        self._output_channels = CHANNELS  # Stereo output

        # Create tracks
        for i in range(num_tracks):
            self.tracks.append(Track(track_id=i, bpm=120.0))

        # Callback for GUI updates (optional)
        self._update_callback: Optional[Callable] = None

    def set_update_callback(self, callback: Callable):
        """
        Set a callback function that will be called periodically for GUI updates.

        Args:
            callback: Function to call for updates
        """
        self._update_callback = callback

    def get_input_devices(self) -> Dict[int, str]:
        """
        Get a list of available input devices.

        Returns:
            Dictionary mapping device ID to device name
        """
        devices = {}
        try:
            device_list = sd.query_devices()
            for idx, device in enumerate(device_list):
                if device['max_input_channels'] > 0:
                    devices[idx] = device['name']
        except Exception as e:
            print(f"Error querying devices: {e}")
        return devices

    def get_output_devices(self) -> Dict[int, str]:
        """
        Get a list of available output devices.

        Returns:
            Dictionary mapping device ID to device name
        """
        devices = {}
        try:
            device_list = sd.query_devices()
            for idx, device in enumerate(device_list):
                if device['max_output_channels'] > 0:
                    devices[idx] = device['name']
        except Exception as e:
            print(f"Error querying devices: {e}")
        return devices

    def _get_device_channels(self, device_id: Optional[int]) -> tuple:
        """
        Get the input and output channel counts for a device.

        Args:
            device_id: Device ID or None for default

        Returns:
            Tuple of (input_channels, output_channels)
        """
        try:
            if device_id is None:
                # Use default device
                device_info = sd.query_devices(kind='input')
                input_channels = min(device_info['max_input_channels'], 2)
                device_info = sd.query_devices(kind='output')
                output_channels = min(device_info['max_output_channels'], 2)
            else:
                device_info = sd.query_devices(device_id)
                input_channels = min(device_info['max_input_channels'], 2)
                output_channels = min(device_info['max_output_channels'], 2)

            # Default to at least 1 channel each
            input_channels = max(1, input_channels)
            output_channels = max(1, output_channels)

            return input_channels, output_channels
        except Exception as e:
            print(f"Error querying device channels: {e}")
            return 1, 2  # Default: mono input, stereo output

    def set_input_device(self, device_id: Optional[int]):
        """
        Set the input audio device.

        Args:
            device_id: Device ID or None for default
        """
        self._input_device = device_id

        # Update channel configuration for this device
        input_ch, _ = self._get_device_channels(device_id)
        self._input_channels = input_ch

        if self._is_running:
            # Restart stream with new device
            self.stop()
            self.start()

    def set_output_device(self, device_id: Optional[int]):
        """
        Set the output audio device.

        Args:
            device_id: Device ID or None for default
        """
        self._output_device = device_id

        # Update channel configuration for this device
        _, output_ch = self._get_device_channels(device_id)
        self._output_channels = output_ch

        if self._is_running:
            # Restart stream with new device
            self.stop()
            self.start()

    def _audio_callback(self, indata: np.ndarray, outdata: np.ndarray,
                       frames: int, time_info, status):
        """
        Audio callback function called by sounddevice for each audio block.

        Args:
            indata: Input audio data
            outdata: Output audio data buffer to fill
            frames: Number of frames
            time_info: Time information
            status: Stream status
        """
        if status:
            print(f"Audio callback status: {status}")

        # Initialize output to silence
        outdata.fill(0)

        # Convert mono input to stereo if needed
        input_audio_stereo = None
        if indata is not None and indata.size > 0:
            if indata.ndim == 1 or (indata.ndim == 2 and indata.shape[1] == 1):
                # Mono input - duplicate to stereo
                mono = indata.flatten()
                input_audio_stereo = np.column_stack([mono, mono]).astype(np.float32)
            else:
                # Already stereo (or more channels)
                input_audio_stereo = indata[:, :CHANNELS].astype(np.float32)

        # Process each track and mix the outputs
        for track in self.tracks:
            if track.is_playing:
                # Pass input audio only to tracks that are recording
                input_audio = None
                if (track.is_recording or track.is_waiting_to_record) and input_audio_stereo is not None:
                    input_audio = input_audio_stereo.copy()

                # Get track output
                track_output = track.process_audio(input_audio, frames)

                # Handle shape mismatch: convert stereo to mono if needed
                if track_output.shape != outdata.shape:
                    if track_output.shape[1] > outdata.shape[1]:
                        # Stereo to mono: average the channels
                        track_output = track_output.mean(axis=1, keepdims=True).astype(np.float32)
                    elif track_output.shape[1] < outdata.shape[1]:
                        # Mono to stereo: duplicate the channel
                        track_output = np.column_stack([track_output, track_output]).astype(np.float32)

                # Mix into output
                outdata[:] += track_output

        # Soft clipping to prevent digital clipping
        outdata[:] = np.clip(outdata, -1.0, 1.0)

        # Trigger update callback for GUI (if set)
        if self._update_callback is not None:
            self._update_callback()

    def start(self):
        """Start the audio engine and stream."""
        if self._is_running:
            return

        # Query device capabilities to determine channel counts
        input_ch, output_ch = self._get_device_channels(self._input_device)
        self._input_channels = input_ch
        self._output_channels = output_ch

        try:
            print(f"Starting audio stream: {input_ch} input channels, {output_ch} output channels")
            self._stream = sd.Stream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                channels=(input_ch, output_ch),  # Tuple: (input, output)
                dtype=np.float32,
                callback=self._audio_callback,
                device=(self._input_device, self._output_device)
            )
            self._stream.start()
            self._is_running = True
            print("Audio engine started successfully")
        except Exception as e:
            print(f"Error starting audio engine: {e}")
            print(f"Attempted configuration: input_device={self._input_device}, output_device={self._output_device}")
            print(f"Channels: input={input_ch}, output={output_ch}")
            self._stream = None
            self._is_running = False

    def stop(self):
        """Stop the audio engine and stream."""
        if not self._is_running:
            return

        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

        self._is_running = False
        print("Audio engine stopped")

    def global_play(self):
        """Start playing all tracks."""
        self._global_playing = True
        for track in self.tracks:
            track.play()

    def global_stop(self):
        """Stop playing all tracks."""
        self._global_playing = False
        for track in self.tracks:
            track.stop()

    def toggle_global_play(self):
        """Toggle global play/stop."""
        if self._global_playing:
            self.global_stop()
        else:
            self.global_play()

    @property
    def is_global_playing(self) -> bool:
        """Check if global play is active."""
        return self._global_playing

    def get_track(self, track_id: int) -> Optional[Track]:
        """
        Get a track by ID.

        Args:
            track_id: Track ID (0-based)

        Returns:
            Track object or None if not found
        """
        if 0 <= track_id < len(self.tracks):
            return self.tracks[track_id]
        return None

    def shutdown(self):
        """Shutdown the audio engine and cleanup resources."""
        # Stop all tracks
        self.global_stop()

        # Stop the audio stream
        self.stop()

        print("Audio engine shutdown complete")
