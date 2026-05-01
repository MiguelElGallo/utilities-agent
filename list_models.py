from dotenv import load_dotenv
import anthropic
from pathlib import Path


def main():
    load_dotenv(dotenv_path=Path.cwd() / ".env")
    load_dotenv()

    client = anthropic.Anthropic()
    for model in client.models.list():
        print(model.id)


if __name__ == "__main__":
    main()
