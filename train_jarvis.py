# ============================================================
# JARVIS - Training Script
# Run this to train the real JARVIS brain
# python train_jarvis.py
# ============================================================

import sys
import os
import torch

sys.path.insert(0, os.path.dirname(__file__))

from brain.tokenizer import JarvisTokenizer
from brain.transformer import JarvisTransformer
from brain.trainer import JarvisTrainer


def main():
    print()
    print("=" * 50)
    print("  JARVIS BRAIN TRAINING")
    print("  Building real intelligence from scratch")
    print("=" * 50)
    print()

    # Check device
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"  Device: {device}")
    if device == "cpu":
        print(
            "  Running on CPU. Training will take time."
        )
        print(
            "  This is normal. Be patient."
        )
    print()

    # Step 1 - Create tokenizer
    print("  Step 1: Initializing tokenizer...")
    tokenizer = JarvisTokenizer()

    # Step 2 - Create trainer
    print("\n  Step 2: Initializing trainer...")

    # Temporary model with small vocab to start
    temp_model = JarvisTransformer(
        vocab_size=20000,
        d_model=256,
        num_heads=8,
        num_layers=6,
        d_ff=1024,
        max_length=256,
        dropout=0.1
    )

    trainer = JarvisTrainer(temp_model, tokenizer, device)

    # Step 3 - Load training data
    print("\n  Step 3: Loading training data...")
    training_dir = "data/training"
    text = trainer.load_training_data(training_dir)

    if not text:
        print("  No training data found.")
        print(
            "  Add text files to data/training/ folder"
        )
        return

    # Step 4 - Prepare data
    print("\n  Step 4: Preparing data...")
    dataset = trainer.prepare_data(text, seq_length=128)

    # Step 5 - Rebuild model with correct vocab size
    print("\n  Step 5: Building model...")
    model = JarvisTransformer(
        vocab_size=tokenizer.vocab_size,
        d_model=256,
        num_heads=8,
        num_layers=6,
        d_ff=1024,
        max_length=256,
        dropout=0.1
    )

    trainer.model = model.to(device)

    # Step 6 - Train
    print("\n  Step 6: Training begins...")
    print(
        "  This will take time. Do not close the terminal."
    )
    print()

    trainer.train(
        dataset,
        epochs=5,
        batch_size=16,
        learning_rate=3e-4,
        save_every=1
    )

    print()
    print("=" * 50)
    print("  JARVIS BRAIN TRAINING COMPLETE")
    print(
        "  Model saved to models/jarvis_brain.pt"
    )
    print(
        "  Vocabulary saved to models/vocabulary.json"
    )
    print()
    print(
        "  Now run: python jarvis.py"
    )
    print("=" * 50)
    print()


if __name__ == "__main__":
    main()