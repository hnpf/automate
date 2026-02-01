import sys
from .gui import App

APP_ID = "lol.virex.automate"

def main():
    app = App(application_id=APP_ID)
    app.run(sys.argv)

if __name__ == "__main__":
    main()
