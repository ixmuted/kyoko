from app.cli.entrypoint import run

if __name__ == "__main__" or "google.colab" in __import__("sys").modules:
    run()
