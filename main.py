"""Application entry point."""

from dashboard import LogViewerDashboard


def main():
    app = LogViewerDashboard()
    app.run()


if __name__ == "__main__":
    main()

