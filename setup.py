"""
Setup and verification script for Audio Looper.
Run this to check if all dependencies are properly installed.
"""
import sys


def check_dependencies():
    """Check if all required dependencies are installed."""
    required = {
        'numpy': 'NumPy',
        'sounddevice': 'sounddevice',
        'toga': 'Toga (BeeWare)',
    }

    print("Checking dependencies...\n")

    all_installed = True
    for module, name in required.items():
        try:
            __import__(module)
            print(f"✓ {name} is installed")
        except ImportError:
            print(f"✗ {name} is NOT installed")
            all_installed = False

    print()

    if all_installed:
        print("✓ All dependencies are installed!")
        print("\nYou can now run the application with:")
        print("  python -m audio_looper")
    else:
        print("✗ Some dependencies are missing.")
        print("\nPlease install them with:")
        print("  pip install -r requirements.txt")

    return all_installed


def test_audio_devices():
    """Test audio device detection."""
    try:
        import sounddevice as sd
        print("\n" + "=" * 50)
        print("Available Audio Devices:")
        print("=" * 50)
        devices = sd.query_devices()
        for idx, device in enumerate(devices):
            device_type = []
            if device['max_input_channels'] > 0:
                device_type.append("INPUT")
            if device['max_output_channels'] > 0:
                device_type.append("OUTPUT")

            print(f"{idx}: {device['name']}")
            print(f"   Type: {', '.join(device_type)}")
            print(f"   Sample Rate: {device['default_samplerate']} Hz")
            print()
    except Exception as e:
        print(f"Error querying audio devices: {e}")


def main():
    """Main setup verification function."""
    print("=" * 50)
    print("Audio Looper - Setup Verification")
    print("=" * 50)
    print()

    # Check Python version
    print(f"Python version: {sys.version.split()[0]}")
    if sys.version_info < (3, 8):
        print("✗ Python 3.8 or higher is required!")
        return

    print("✓ Python version is compatible")
    print()

    # Check dependencies
    if check_dependencies():
        # Show audio devices
        test_audio_devices()

        print("\n" + "=" * 50)
        print("Setup verification complete!")
        print("=" * 50)


if __name__ == '__main__':
    main()
