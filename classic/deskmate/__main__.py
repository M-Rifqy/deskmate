"""Jalankan dengan:  pythonw -m deskmate   (atau pythonw deskmate.py)"""
from . import winapi


def main():
    if winapi.already_running():
        return
    from .ui.app import App
    App()


if __name__ == "__main__":
    main()
