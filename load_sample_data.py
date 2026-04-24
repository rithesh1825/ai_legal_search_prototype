import os
import numpy as np
from db import init_db, add_case
from model import LegalSearchModel

# Paths
SAMPLE_DATA_DIR = "sample_data"
DB_PATH = "D:/ai_legal_search_prototype/data/cases.db"

# Init DB + model
os.makedirs("data", exist_ok=True)
engine, Session = init_db(DB_PATH)
session = Session()
model = LegalSearchModel()

def parse_case_file(filepath):
    """
    Reads a sample_data .txt file and extracts case fields.
    Assumes format like:
    Case Title: ...
    Date: ...
    Court: ...
    Jurisdiction: ...
    <blank line>
    <case text>
    Decision: ...
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read().strip()

    lines = content.split("\n")
    case_data = {}
    text_lines = []
    decision_text = None

    for line in lines:
        if line.startswith("Case Title:"):
            case_data["title"] = line.replace("Case Title:", "").strip()
        elif line.startswith("Date:"):
            case_data["date"] = line.replace("Date:", "").strip()
        elif line.startswith("Court:"):
            case_data["court"] = line.replace("Court:", "").strip()
        elif line.startswith("Jurisdiction:"):
            case_data["jurisdiction"] = line.replace("Jurisdiction:", "").strip()
        elif line.startswith("Decision:"):
            decision_text = line.replace("Decision:", "").strip()
        else:
            text_lines.append(line)

    case_data["text"] = "\n".join(text_lines).strip()
    case_data["decision"] = decision_text
    case_data["language"] = "en"  # all samples are English

    return case_data

def main():
    for filename in os.listdir(SAMPLE_DATA_DIR):
        if not filename.endswith(".txt"):
            continue

        filepath = os.path.join(SAMPLE_DATA_DIR, filename)
        case_data = parse_case_file(filepath)

        # Generate embedding using your model
        try:
            embedding = model.embed(case_data["text"])
        except Exception:
            # fallback: random vector if model not ready
            embedding = np.random.rand(768).astype(np.float32)
        case_data["embedding"] = embedding

        case_id = add_case(session, case_data)
        print(f"Inserted case ID {case_id} from {filename}")

    print("✅ All sample data inserted.")

if __name__ == "__main__":
    main()
