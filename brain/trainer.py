 # ============================================================
# JARVIS BRAIN - Trainer
# This is how JARVIS learns from text
# Real gradient descent. Real backpropagation.
# Real learning from real data.
# ============================================================

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from pathlib import Path
import json
import time
import math


class TextDataset(Dataset):
    # Converts raw text into training examples
    # Each example is a sequence of tokens
    # The model learns to predict the next token

    def __init__(self, token_ids, seq_length=128):
        self.seq_length = seq_length
        self.data = token_ids

        # Create overlapping sequences
        self.sequences = []
        for i in range(0, len(self.data) - seq_length, seq_length // 2):
            seq = self.data[i:i + seq_length + 1]
            if len(seq) == seq_length + 1:
                self.sequences.append(seq)

        print(f"  Created {len(self.sequences)} training sequences")

    def __len__(self):
        return len(self.sequences)

    def __getitem__(self, idx):
        seq = self.sequences[idx]
        # Input is all tokens except last
        # Target is all tokens except first
        # This teaches the model to predict next token
        x = torch.tensor(seq[:-1], dtype=torch.long)
        y = torch.tensor(seq[1:], dtype=torch.long)
        return x, y


class JarvisTrainer:
    def __init__(self, model, tokenizer, device="cpu"):
        self.model = model
        self.tokenizer = tokenizer
        self.device = device
        self.model = self.model.to(device)

        # Training history
        self.losses = []
        self.best_loss = float("inf")

        self.model_path = (
            Path(__file__).parent.parent /
            "models" / "jarvis_brain.pt"
        )

    def load_training_data(self, data_dir):
        # Load all text files from training directory
        data_dir = Path(data_dir)
        all_text = []

        print(f"\n  Loading training data from {data_dir}")

        txt_files = list(data_dir.glob("*.txt"))
        if not txt_files:
            print("  No text files found")
            return None

        for file in txt_files:
            print(f"  Reading: {file.name}")
            try:
                with open(
                    file, "r",
                    encoding="utf-8",
                    errors="ignore"
                ) as f:
                    text = f.read()
                all_text.append(text)
                print(
                    f"  Characters: {len(text):,}"
                )
            except Exception as e:
                print(f"  Error reading {file.name}: {e}")

        combined = "\n\n".join(all_text)
        print(
            f"\n  Total text: {len(combined):,} characters"
        )
        return combined

    def prepare_data(self, text, seq_length=128):
        # Build vocabulary from text
        # Split into chunks for memory efficiency
        print("\n  Preparing training data...")

        chunk_size = 100000
        chunks = [
            text[i:i+chunk_size]
            for i in range(0, len(text), chunk_size)
        ]

        # Build vocabulary
        self.tokenizer.build_vocabulary(
            chunks, max_vocab=20000
        )

        # Encode all text
        print("  Encoding text...")
        all_ids = []

        for i, chunk in enumerate(chunks):
            ids = self.tokenizer.encode(chunk)
            all_ids.extend(ids)
            if i % 10 == 0:
                print(
                    f"  Encoded chunk {i+1}/{len(chunks)}"
                )

        print(f"  Total tokens: {len(all_ids):,}")

        # Create dataset
        dataset = TextDataset(all_ids, seq_length)
        return dataset

    def train(
        self,
        dataset,
        epochs=10,
        batch_size=16,
        learning_rate=3e-4,
        save_every=1
    ):
        print("\n" + "="*50)
        print("  JARVIS TRAINING BEGINS")
        print("="*50)

        dataloader = DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=0
        )

        # Optimizer - AdamW works best for transformers
        optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=learning_rate,
            weight_decay=0.01
        )

        # Learning rate scheduler
        # Warmup then cosine decay
        total_steps = len(dataloader) * epochs
        warmup_steps = total_steps // 10

        scheduler = torch.optim.lr_scheduler.OneCycleLR(
            optimizer,
            max_lr=learning_rate,
            total_steps=total_steps,
            pct_start=0.1
        )

        # Loss function
        criterion = nn.CrossEntropyLoss(ignore_index=0)

        print(f"\n  Epochs: {epochs}")
        print(f"  Batch size: {batch_size}")
        print(f"  Batches per epoch: {len(dataloader)}")
        print(
            f"  Total steps: {total_steps:,}"
        )
        print(f"  Device: {self.device}")
        print()

        self.model.train()

        for epoch in range(epochs):
            epoch_loss = 0.0
            epoch_start = time.time()
            batches = 0

            for batch_idx, (x, y) in enumerate(dataloader):
                x = x.to(self.device)
                y = y.to(self.device)

                # Forward pass
                optimizer.zero_grad()
                logits = self.model(x)

                # Calculate loss
                loss = criterion(
                    logits.view(-1, self.tokenizer.vocab_size),
                    y.view(-1)
                )

                # Backward pass
                loss.backward()

                # Clip gradients for stability
                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(), 1.0
                )

                optimizer.step()
                scheduler.step()

                epoch_loss += loss.item()
                batches += 1

                # Progress update every 50 batches
                if batch_idx % 50 == 0:
                    avg_loss = epoch_loss / batches
                    lr = optimizer.param_groups[0]["lr"]
                    print(
                        f"  Epoch {epoch+1}/{epochs} "
                        f"| Batch {batch_idx}/{len(dataloader)} "
                        f"| Loss: {avg_loss:.4f} "
                        f"| LR: {lr:.6f}"
                    )

            # Epoch complete
            avg_epoch_loss = epoch_loss / batches
            elapsed = time.time() - epoch_start
            self.losses.append(avg_epoch_loss)

            print()
            print(f"  Epoch {epoch+1} complete")
            print(f"  Average loss: {avg_epoch_loss:.4f}")
            print(f"  Time: {elapsed:.1f}s")

            # Perplexity - how confused the model is
            # Lower is better
            perplexity = math.exp(
                min(avg_epoch_loss, 100)
            )
            print(f"  Perplexity: {perplexity:.1f}")

            # Save if best so far
            if avg_epoch_loss < self.best_loss:
                self.best_loss = avg_epoch_loss
                if epoch % save_every == 0:
                    self.model.save(self.model_path)
                    print(
                        f"  New best model saved!"
                    )

            print()

        print("="*50)
        print("  TRAINING COMPLETE")
        print(f"  Best loss: {self.best_loss:.4f}")
        print("="*50)

        # Save training history
        self._save_history()

    def _save_history(self):
        history_path = (
            Path(__file__).parent.parent /
            "models" / "training_history.json"
        )
        history_path.parent.mkdir(exist_ok=True)
        with open(history_path, "w") as f:
            json.dump({
                "losses": self.losses,
                "best_loss": self.best_loss,
            }, f, indent=2)