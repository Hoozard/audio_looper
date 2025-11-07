"""
Main entry point for running the Audio Looper as a module.
Usage: python -m audio_looper
"""
from .app import main

if __name__ == '__main__':
    app = main()
    app.main_loop()
