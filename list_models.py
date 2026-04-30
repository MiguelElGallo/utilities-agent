from dotenv import load_dotenv
import anthropic

load_dotenv()

client = anthropic.Anthropic()
for model in client.models.list():
    print(model.id)
