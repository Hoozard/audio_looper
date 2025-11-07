"""
Main BeeWare/Toga GUI application for the Audio Looper.
"""
import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW
import asyncio
from .audio_engine import AudioEngine
from .utils import clamp


class AudioLooperApp(toga.App):
    """Main application class for the Audio Looper."""

    def startup(self):
        """Initialize and display the main application window."""
        # Initialize audio engine
        self.audio_engine = AudioEngine(num_tracks=3)

        # Create the main window
        self.main_window = toga.MainWindow(title=self.formal_name)

        # Create the main UI
        main_box = self.build_ui()

        # Set the main window content
        self.main_window.content = main_box

        # Show the main window
        self.main_window.show()

        # Start the audio engine (after window is shown)
        self.audio_engine.start()

        # Update status label
        self.update_audio_status()

        # Start the meter update background task
        self.add_background_task(self.meter_update_task)

    def build_ui(self) -> toga.Box:
        """
        Build the main user interface.

        Returns:
            Main UI container
        """
        main_box = toga.Box(style=Pack(direction=COLUMN, margin=10))

        # Title
        title_label = toga.Label(
            "Audio Looper",
            style=Pack(margin=5, font_size=18, font_weight='bold')
        )
        main_box.add(title_label)

        # Input device selector
        input_selector_box = self.build_input_selector()
        main_box.add(input_selector_box)

        # Audio status label
        self.audio_status_label = toga.Label(
            "Audio Status: Initializing...",
            style=Pack(margin=5, font_size=10)
        )
        main_box.add(self.audio_status_label)

        # Divider
        main_box.add(toga.Divider(style=Pack(margin=(10, 0))))

        # Track controls
        self.track_widgets = []
        for i in range(3):
            track_box = self.build_track_ui(i)
            main_box.add(track_box)
            main_box.add(toga.Divider(style=Pack(margin=(5, 0))))

        # Global controls
        global_box = self.build_global_controls()
        main_box.add(global_box)

        return main_box

    def build_input_selector(self) -> toga.Box:
        """
        Build the input device selector.

        Returns:
            Input selector container
        """
        box = toga.Box(style=Pack(direction=ROW, margin=5))

        label = toga.Label("Input Device:", style=Pack(margin_right=10))
        box.add(label)

        # Get available input devices
        input_devices = self.audio_engine.get_input_devices()

        # Create selection items and mapping
        device_items = ["Default"]
        self.device_map = {"Default": None}  # Maps display string to device ID

        for device_id, device_name in input_devices.items():
            display_string = f"{device_id}: {device_name}"
            device_items.append(display_string)
            self.device_map[display_string] = device_id

        # Create selection dropdown
        self.input_selector = toga.Selection(
            items=device_items,
            on_change=self.on_input_device_change,
            style=Pack(flex=1)
        )
        box.add(self.input_selector)

        return box

    def build_track_ui(self, track_id: int) -> toga.Box:
        """
        Build the UI for a single track.

        Args:
            track_id: Track ID (0-based)

        Returns:
            Track UI container
        """
        track = self.audio_engine.get_track(track_id)

        # Main track container
        track_box = toga.Box(style=Pack(direction=COLUMN, margin=10))

        # Track header row with label and meters
        header_box = toga.Box(style=Pack(direction=ROW, margin_bottom=5))

        # Track label
        track_label = toga.Label(
            f"Track {track_id + 1}",
            style=Pack(font_weight='bold', width=80)
        )
        header_box.add(track_label)

        # Input level meter
        input_meter_label = toga.Label("In:", style=Pack(margin_left=10, margin_right=5))
        header_box.add(input_meter_label)

        input_meter = toga.ProgressBar(
            max=100,
            value=0,
            style=Pack(width=80, margin_right=10)
        )
        header_box.add(input_meter)

        # Output level meter
        output_meter_label = toga.Label("Out:", style=Pack(margin_right=5))
        header_box.add(output_meter_label)

        output_meter = toga.ProgressBar(
            max=100,
            value=0,
            style=Pack(width=80)
        )
        header_box.add(output_meter)

        track_box.add(header_box)

        # Timing visualization row
        timing_box = toga.Box(style=Pack(direction=ROW, margin_bottom=5))

        # Bar indicator
        bar_label = toga.Label(
            "Bar: 1/4",
            style=Pack(width=70, margin_right=10)
        )
        timing_box.add(bar_label)

        # Beat indicator
        beat_label = toga.Label(
            "Beat: 1/4",
            style=Pack(width=70, margin_right=10)
        )
        timing_box.add(beat_label)

        # Loop progress bar
        progress_bar = toga.ProgressBar(
            max=100,
            value=0,
            style=Pack(flex=1)
        )
        timing_box.add(progress_bar)

        track_box.add(timing_box)

        # Multi-FX control row
        fx_box = toga.Box(style=Pack(direction=ROW, margin=5))

        fx_label = toga.Label("Effect:", style=Pack(margin_right=10, width=50))
        fx_box.add(fx_label)

        # Effect type selector
        effect_selector = toga.Selection(
            items=["Tempo", "Filter", "Reverb", "Gain"],
            on_change=lambda widget: self.on_effect_type_change(track_id, widget),
            style=Pack(width=100, margin_right=10)
        )
        fx_box.add(effect_selector)

        # Effect value slider (starts as Tempo/BPM slider)
        effect_slider = toga.Slider(
            min=60,
            max=240,
            value=120,
            on_change=lambda widget: self.on_effect_value_change(track_id, widget),
            style=Pack(flex=1, margin_right=10)
        )
        fx_box.add(effect_slider)

        # Effect value display
        effect_value_label = toga.Label("120 BPM", style=Pack(width=80))
        fx_box.add(effect_value_label)

        track_box.add(fx_box)

        # Button row
        button_box = toga.Box(style=Pack(direction=ROW, margin=5))

        # Record button
        record_button = toga.Button(
            "Record",
            on_press=lambda widget: self.on_record(track_id),
            style=Pack(margin_right=5, flex=1)
        )
        button_box.add(record_button)

        # Play/Stop button
        play_button = toga.Button(
            "Play",
            on_press=lambda widget: self.on_play_stop(track_id),
            style=Pack(margin_right=5, flex=1)
        )
        button_box.add(play_button)

        # Clear button
        clear_button = toga.Button(
            "Clear",
            on_press=lambda widget: self.on_clear(track_id),
            style=Pack(margin_right=5, flex=1)
        )
        button_box.add(clear_button)

        # Undo button
        undo_button = toga.Button(
            "Undo",
            on_press=lambda widget: self.on_undo(track_id),
            style=Pack(flex=1)
        )
        button_box.add(undo_button)

        track_box.add(button_box)

        # Store references to widgets for later updates
        track_widgets = {
            'effect_selector': effect_selector,
            'effect_slider': effect_slider,
            'effect_value_label': effect_value_label,
            'record_button': record_button,
            'play_button': play_button,
            'clear_button': clear_button,
            'undo_button': undo_button,
            'input_meter': input_meter,
            'output_meter': output_meter,
            'bar_label': bar_label,
            'beat_label': beat_label,
            'progress_bar': progress_bar,
        }
        self.track_widgets.append(track_widgets)

        return track_box

    def build_global_controls(self) -> toga.Box:
        """
        Build global control buttons.

        Returns:
            Global controls container
        """
        box = toga.Box(style=Pack(direction=COLUMN, margin=10))

        title = toga.Label(
            "Global Controls",
            style=Pack(margin_bottom=5, font_weight='bold')
        )
        box.add(title)

        button_box = toga.Box(style=Pack(direction=ROW, margin=5))

        # Global Play/Stop button
        self.global_play_button = toga.Button(
            "Global Play",
            on_press=self.on_global_play_stop,
            style=Pack(flex=1, margin_right=5)
        )
        button_box.add(self.global_play_button)

        # Global Align button
        global_align_button = toga.Button(
            "Global Align",
            on_press=self.on_global_align,
            style=Pack(flex=1)
        )
        button_box.add(global_align_button)

        box.add(button_box)

        return box

    # Event Handlers

    def on_input_device_change(self, widget):
        """Handle input device selection change."""
        try:
            selected_value = self.input_selector.value
            if selected_value is None:
                return

            # Look up device ID from the mapping
            device_id = self.device_map.get(selected_value)
            self.audio_engine.set_input_device(device_id)
            print(f"Input device changed to: {selected_value}")

            # Update audio status
            self.update_audio_status()
        except Exception as e:
            print(f"Error changing input device: {e}")
            self.update_audio_status()

    def on_effect_type_change(self, track_id: int, widget):
        """
        Handle effect type selection change.

        Args:
            track_id: Track ID
            widget: Selection widget
        """
        track = self.audio_engine.get_track(track_id)
        widgets = self.track_widgets[track_id]

        if track and hasattr(widget, 'value'):
            effect_type = widget.value
            if effect_type is None:
                effect_type = "Tempo"

            # Update track effect type
            track.set_effect_type(effect_type)

            # Reconfigure slider based on effect type
            slider = widgets['effect_slider']
            if effect_type == "Tempo":
                slider.min = 60
                slider.max = 240
                slider.value = int(track.bpm)
                widgets['effect_value_label'].text = f"{int(track.bpm)} BPM"
            elif effect_type == "Filter":
                slider.min = -100
                slider.max = 100
                slider.value = 0
                widgets['effect_value_label'].text = "Bypass"
            elif effect_type == "Reverb":
                slider.min = 0
                slider.max = 100
                slider.value = 0
                widgets['effect_value_label'].text = "0% Wet"
            elif effect_type == "Gain":
                slider.min = 0
                slider.max = 200
                slider.value = 100
                widgets['effect_value_label'].text = "100%"

    def on_effect_value_change(self, track_id: int, widget):
        """
        Handle effect value slider change.

        Args:
            track_id: Track ID
            widget: Slider widget
        """
        track = self.audio_engine.get_track(track_id)
        widgets = self.track_widgets[track_id]

        if track:
            effect_type = widgets['effect_selector'].value
            if effect_type is None:
                effect_type = "Tempo"

            value = widget.value

            if effect_type == "Tempo":
                # Update BPM
                new_bpm = int(clamp(value, 60, 240))
                track.bpm = new_bpm
                widgets['effect_value_label'].text = f"{new_bpm} BPM"
            elif effect_type == "Filter":
                # Update filter value
                track.set_effect_value(value)
                if value < -10:
                    widgets['effect_value_label'].text = f"LPF {int(abs(value))}%"
                elif value > 10:
                    widgets['effect_value_label'].text = f"HPF {int(value)}%"
                else:
                    widgets['effect_value_label'].text = "Bypass"
            elif effect_type == "Reverb":
                # Update reverb value
                track.set_effect_value(value)
                widgets['effect_value_label'].text = f"{int(value)}% Wet"
            elif effect_type == "Gain":
                # Update gain value
                track.set_effect_value(value)
                widgets['effect_value_label'].text = f"{int(value)}%"

    def on_record(self, track_id: int):
        """
        Handle record button press.

        Args:
            track_id: Track ID
        """
        track = self.audio_engine.get_track(track_id)
        if track:
            track.toggle_recording()

            # Update button text
            widgets = self.track_widgets[track_id]
            if track.is_recording or track.is_waiting_to_record:
                widgets['record_button'].text = "Stop Rec"
            else:
                widgets['record_button'].text = "Record"

    def on_play_stop(self, track_id: int):
        """
        Handle play/stop button press.

        Args:
            track_id: Track ID
        """
        track = self.audio_engine.get_track(track_id)
        if track:
            track.toggle_play()

            # Update button text
            widgets = self.track_widgets[track_id]
            if track.is_playing:
                widgets['play_button'].text = "Stop"
            else:
                widgets['play_button'].text = "Play"

    def on_clear(self, track_id: int):
        """
        Handle clear button press.

        Args:
            track_id: Track ID
        """
        track = self.audio_engine.get_track(track_id)
        if track:
            track.clear()
            print(f"Track {track_id + 1} cleared")

    def on_undo(self, track_id: int):
        """
        Handle undo button press.

        Args:
            track_id: Track ID
        """
        track = self.audio_engine.get_track(track_id)
        if track:
            if track.has_undo():
                track.undo()
                print(f"Track {track_id + 1} undone")
            else:
                print(f"Track {track_id + 1} has no undo history")

    def on_global_play_stop(self, widget):
        """Handle global play/stop button press."""
        self.audio_engine.toggle_global_play()

        # Update button text
        if self.audio_engine.is_global_playing:
            self.global_play_button.text = "Global Stop"
            # Update all track play buttons
            for i, widgets in enumerate(self.track_widgets):
                widgets['play_button'].text = "Stop"
        else:
            self.global_play_button.text = "Global Play"
            # Update all track play buttons
            for i, widgets in enumerate(self.track_widgets):
                widgets['play_button'].text = "Play"

    def on_global_align(self, widget):
        """Align all tracks to start position (sample position 0)."""
        for track in self.audio_engine.tracks:
            track.clock.reset()
        print("All tracks aligned to start position")

    def update_ui(self):
        """
        Update UI elements (called periodically if needed).
        This is a placeholder for real-time UI updates.
        """
        # In a real implementation, you might update level meters,
        # recording indicators, etc.
        pass

    async def meter_update_task(self, widget, **kwargs):
        """Background task for updating level meters and timing displays."""
        while True:
            try:
                # Update meters and timing displays
                self.update_meters()
                await asyncio.sleep(0.1)  # Update every 100ms (10 Hz)
            except Exception as e:
                print(f"Error updating meters: {e}")
                await asyncio.sleep(0.5)  # Back off on error

    def update_meters(self):
        """Update all track level meters and timing displays based on current audio state."""
        for i, widgets in enumerate(self.track_widgets):
            track = self.audio_engine.get_track(i)
            if track:
                # Convert RMS (0.0-1.0) to percentage (0-100)
                # Apply logarithmic scaling for better visual representation
                input_level = track.input_level
                output_level = track.output_level

                # Convert to dB-like scale for better visual response
                # Scale: sqrt to make lower levels more visible
                input_percent = min(100, int(input_level ** 0.5 * 100))
                output_percent = min(100, int(output_level ** 0.5 * 100))

                # Get timing information from track clock
                bar = track.clock.current_bar + 1  # 1-indexed for display (1-4)
                beat = int(track.clock.current_beat_in_bar) + 1  # 1-indexed for display (1-4)

                # Calculate loop progress percentage
                if track.clock.samples_per_loop > 0:
                    progress = int((track.clock.sample_position / track.clock.samples_per_loop) * 100)
                else:
                    progress = 0

                # Update all widgets
                try:
                    widgets['input_meter'].value = input_percent
                    widgets['output_meter'].value = output_percent
                    widgets['bar_label'].text = f"Bar: {bar}/4"
                    widgets['beat_label'].text = f"Beat: {beat}/4"
                    widgets['progress_bar'].value = progress
                except Exception as e:
                    # Widget might not be ready yet
                    pass

    def update_audio_status(self):
        """Update the audio status label based on engine state."""
        if self.audio_engine._is_running:
            self.audio_status_label.text = f"Audio Status: Running ({self.audio_engine._input_channels} ch in, {self.audio_engine._output_channels} ch out)"
        else:
            self.audio_status_label.text = "Audio Status: ERROR - Failed to start. Try selecting a different input device."

    def shutdown(self):
        """Clean up resources on application shutdown."""
        # Shutdown audio engine
        self.audio_engine.shutdown()


def main():
    """Main entry point for the application."""
    return AudioLooperApp(
        'Audio Looper',
        'com.audiolooper.app'
    )
