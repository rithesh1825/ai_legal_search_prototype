# model.py
# Responsible for loading embedding model, translation and search logic.

import numpy as np
from sentence_transformers import SentenceTransformer, util
from googletrans import Translator
import time

MODEL_NAME = 'all-MiniLM-L6-v2'

class LegalSearchModel:
    def __init__(self, device='cpu'):
        # CPU-friendly model
        print('Loading embedding model... (this may take a moment)')
        self.embed_model = SentenceTransformer(MODEL_NAME, device=device)
        self.translator = Translator()

    def embed(self, texts):
        # texts: list[str]
        # A helper to consistently generate embeddings.
        arr = self.embed_model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return arr

    def _robust_translate(self, text, dest, src='auto'):
        """
        A more robust translation function with retries to handle API flakiness.
        """
        if not text:
            return ""
        retries = 3
        for attempt in range(retries):
            try:
                # Add a short delay to avoid hitting rate limits
                time.sleep(0.5)
                res = self.translator.translate(text, src=src, dest=dest)
                # Check for valid response
                if res and res.text:
                    return res.text
                raise ValueError("Translation returned empty result.")
            except Exception as e:
                print(f"Translation error (attempt {attempt + 1}/{retries}): {e}")
                if attempt == retries - 1:
                    # If all retries fail, return a clear error message
                    return f"[Translation Failed for: {text[:100]}...]"
        return f"[Translation Failed for: {text[:100]}...]"

    def translate_to_en(self, text, src='auto'):
        return self._robust_translate(text, dest='en', src=src)

    def translate_from_en(self, text, dest='hi'):
        return self._robust_translate(text, dest=dest, src='en')

    def search(self, query, cases, top_k=10):
        """
        Performs semantic search on a PRE-FILTERED list of cases.
        The query's language is always auto-detected for consistency.
        """
        if not cases or not query:
            return []

        # --- FIX: Always use auto-detection for the query language ---
        # This prevents the language filter from influencing the core search.
        q_trans = self.translate_to_en(query, src='auto')
        q_emb = self.embed([q_trans])[0]

        case_embeddings = []
        valid_cases = []
        for c in cases:
            emb = c.get_embedding()
            if emb is not None and emb.shape[0] > 0:
                case_embeddings.append(emb)
                valid_cases.append(c)
            else:
                print(f"Warning: Case ID {c.id} is missing a valid embedding. Skipping.")

        if not valid_cases:
            return []

        emb_matrix = np.vstack(case_embeddings)

        sims = util.cos_sim(q_emb, emb_matrix)[0].cpu().tolist()

        scored_results = list(zip(valid_cases, sims))
        scored_results.sort(key=lambda x: x[1], reverse=True)

        return scored_results[:top_k]
