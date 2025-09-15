# src/apps/quality_qc_desktop.py
from imageqc_gui.app import create_app


def main():
    qt_app, main_win = create_app()
    main_win.show()
    qt_app.exec()


if __name__ == "__main__":
    main()
