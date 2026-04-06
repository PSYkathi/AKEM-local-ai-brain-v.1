 # ============================================================
# JARVIS BRAIN - Tokenizer
# Converts text to numbers and back
# This is how the neural network reads language
# ============================================================

import re
import json
import os
from pathlib import Path
from collections import Counter


class JarvisTokenizer:
    def __init__(self):
        self.root = Path(__file__).parent.parent

        # Special tokens every language model needs
        self.PAD = 0    # Padding - fills empty space
        self.UNK = 1    # Unknown word
        self.BOS = 2    # Beginning of sequence
        self.EOS = 3    # End of sequence

        # Vocabulary - word to number mapping
        self.word_to_id = {
            "<PAD>": self.PAD,
            "<UNK>": self.UNK,
            "<BOS>": self.BOS,
            "<EOS>": self.EOS,
        }

        # Reverse mapping - number to word
        self.id_to_word = {
            v: k for k, v in self.word_to_id.items()
        }

        # Vocabulary size starts at 4 special tokens
        self.vocab_size = 4

        # Load existing vocabulary if available
        self.vocab_file = (
            self.root / "models" / "vocabulary.json"
        )
        self._load()

    def tokenize(self, text):
        # Break text into tokens
        # Lowercase and split on spaces and punctuation
        text = text.lower()

        # Add spaces around punctuation
        text = re.sub(r'([.,!?;:"\(\)\[\]\{\}])', r' \1 ', text)

        # Collapse multiple spaces
        text = re.sub(r'\s+', ' ', text).strip()

        # Split into tokens
        tokens = text.split()
        return tokens

    def build_vocabulary(self, texts, max_vocab=50000):
        # Build vocabulary from list of texts
        # Count every word
        print("  Building vocabulary...")
        counter = Counter()

        for text in texts:
            tokens = self.tokenize(text)
            counter.update(tokens)

        # Keep only most common words
        # Rare words become <UNK>
        most_common = counter.most_common(max_vocab - 4)

        for word, count in most_common:
            if word not in self.word_to_id:
                self.word_to_id[word] = self.vocab_size
                self.id_to_word[self.vocab_size] = word
                self.vocab_size += 1

        print(f"  Vocabulary size: {self.vocab_size} words")
        self._save()
        return self.vocab_size

    def encode(self, text, max_length=None):
        # Convert text to list of numbers
        tokens = self.tokenize(text)

        ids = [self.BOS]
        for token in tokens:
            if token in self.word_to_id:
                ids.append(self.word_to_id[token])
            else:
                ids.append(self.UNK)
        ids.append(self.EOS)

        # Truncate if needed
        if max_length and len(ids) > max_length:
            ids = ids[:max_length - 1] + [self.EOS]

        return ids

    def decode(self, ids, skip_special=True):
        # Convert list of numbers back to text
        special = {self.PAD, self.UNK, self.BOS, self.EOS}
        words = []

        for id in ids:
            if id in self.id_to_word:
                word = self.id_to_word[id]
                if skip_special and id in special:
                    continue
                words.append(word)

        return " ".join(words)

    def pad_sequence(self, ids, max_length):
        # Pad sequence to fixed length
        if len(ids) >= max_length:
            return ids[:max_length]
        return ids + [self.PAD] * (max_length - len(ids))

    def _save(self):
        self.vocab_file.parent.mkdir(exist_ok=True)
        data = {
            "word_to_id": self.word_to_id,
            "vocab_size": self.vocab_size,
        }
        with open(self.vocab_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"  Vocabulary saved to {self.vocab_file}")

    def _load(self):
        if self.vocab_file.exists():
            with open(
                self.vocab_file, "r", encoding="utf-8"
            ) as f:
                data = json.load(f)
            self.word_to_id = data["word_to_id"]
            self.vocab_size = data["vocab_size"]
            self.id_to_word = {
                int(k): v
                for k, v in {
                    v: k
                    for k, v in self.word_to_id.items()
                }.items()
            }
            print(
                f"  Loaded vocabulary: "
                f"{self.vocab_size} words"
            )
        else:
            print("  Fresh vocabulary - needs training")