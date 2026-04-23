import json
import os

def load_knowledge_base():
    """Loads the local JSON knowledge base for RAG."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    file_path = os.path.join(base_dir, 'data', 'knowledge_base.json')
    
    try:
        with open(file_path, 'r') as f:
            return json.dumps(json.load(f), indent=2)
    except FileNotFoundError:
        return "Knowledge base not found."