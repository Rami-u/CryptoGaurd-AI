"""Start CryptoGuard AI from the project folder.
Report missing desktop dependencies without showing a traceback.
"""


def main() -> int:
    try:
        from tkinter import TclError
    except ImportError:
        print("CryptoGuard AI requires a Python installation with Tkinter.")
        return 1
    try:
        from gui.app import CryptoGuardApp
    except ImportError as error:
        if error.name == "customtkinter":
            print("Install CustomTkinter with: python -m pip install -r requirements.txt")
        else:
            print("A desktop dependency is unavailable. Install requirements.txt and retry.")
        return 1
    try:
        CryptoGuardApp().mainloop()
    except TclError:
        print("CryptoGuard AI needs a working desktop display.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
