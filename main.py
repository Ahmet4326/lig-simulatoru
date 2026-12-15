# =============================================================================
# main.py
# Programın giriş noktası:   python main.py
# =============================================================================

import tkinter as tk

from arayuz.uygulama import Uygulama


def main():
    pencere = tk.Tk()
    Uygulama(pencere)
    pencere.mainloop()


if __name__ == "__main__":
    main()
