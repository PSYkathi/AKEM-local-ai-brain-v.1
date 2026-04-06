 # ============================================================
# JARVIS BRAIN - Transformer
# The actual neural network
# This is the same architecture that powers modern AI
# Built from scratch using PyTorch
# ============================================================

import torch
import torch.nn as nn
import torch.nn.functional as F
import math
from pathlib import Path


class MultiHeadAttention(nn.Module):
    # Attention is how the model focuses on relevant parts
    # of the input when generating each word
    # This is the core mechanism of all modern language models

    def __init__(self, d_model, num_heads, dropout=0.1):
        super().__init__()

        assert d_model % num_heads == 0

        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads

        # Linear projections for queries keys and values
        self.W_q = nn.Linear(d_model, d_model, bias=False)
        self.W_k = nn.Linear(d_model, d_model, bias=False)
        self.W_v = nn.Linear(d_model, d_model, bias=False)
        self.W_o = nn.Linear(d_model, d_model, bias=False)

        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

    def forward(self, query, key, value, mask=None):
        batch_size = query.size(0)

        # Project inputs to queries keys and values
        Q = self.W_q(query)
        K = self.W_k(key)
        V = self.W_v(value)

        # Split into multiple heads
        Q = Q.view(
            batch_size, -1, self.num_heads, self.d_k
        ).transpose(1, 2)
        K = K.view(
            batch_size, -1, self.num_heads, self.d_k
        ).transpose(1, 2)
        V = V.view(
            batch_size, -1, self.num_heads, self.d_k
        ).transpose(1, 2)

        # Scaled dot product attention
        scores = torch.matmul(Q, K.transpose(-2, -1))
        scores = scores / self.scale

        # Apply mask if provided
        if mask is not None:
            scores = scores.masked_fill(mask == 0, -1e9)

        # Softmax to get attention weights
        attention_weights = F.softmax(scores, dim=-1)
        attention_weights = self.dropout(attention_weights)

        # Apply attention to values
        context = torch.matmul(attention_weights, V)

        # Concatenate heads
        context = context.transpose(1, 2).contiguous()
        context = context.view(
            batch_size, -1, self.d_model
        )

        # Final projection
        output = self.W_o(context)
        return output


class FeedForward(nn.Module):
    # Feed forward network applied after attention
    # Adds non-linear transformation capacity

    def __init__(self, d_model, d_ff, dropout=0.1):
        super().__init__()

        self.linear1 = nn.Linear(d_model, d_ff)
        self.linear2 = nn.Linear(d_ff, d_model)
        self.dropout = nn.Dropout(dropout)
        self.activation = nn.GELU()

    def forward(self, x):
        x = self.linear1(x)
        x = self.activation(x)
        x = self.dropout(x)
        x = self.linear2(x)
        return x


class TransformerBlock(nn.Module):
    # One complete transformer layer
    # JARVIS will have multiple of these stacked

    def __init__(self, d_model, num_heads, d_ff, dropout=0.1):
        super().__init__()

        self.attention = MultiHeadAttention(
            d_model, num_heads, dropout
        )
        self.feed_forward = FeedForward(
            d_model, d_ff, dropout
        )

        # Layer normalization - stabilizes training
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x, mask=None):
        # Self attention with residual connection
        attended = self.attention(x, x, x, mask)
        x = self.norm1(x + self.dropout(attended))

        # Feed forward with residual connection
        fed = self.feed_forward(x)
        x = self.norm2(x + self.dropout(fed))

        return x


class PositionalEncoding(nn.Module):
    # Tells the model where each word is in the sequence
    # Without this the model cannot understand word order

    def __init__(self, d_model, max_length=2048, dropout=0.1):
        super().__init__()

        self.dropout = nn.Dropout(dropout)

        # Create positional encoding matrix
        pe = torch.zeros(max_length, d_model)
        position = torch.arange(
            0, max_length, dtype=torch.float
        ).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2).float() *
            (-math.log(10000.0) / d_model)
        )

        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)

        # Register as buffer not parameter
        self.register_buffer('pe', pe)

    def forward(self, x):
        x = x + self.pe[:, :x.size(1), :]
        return self.dropout(x)


class JarvisTransformer(nn.Module):
    # The complete JARVIS neural network
    # This is what does the actual thinking

    def __init__(
        self,
        vocab_size,
        d_model=256,
        num_heads=8,
        num_layers=6,
        d_ff=1024,
        max_length=512,
        dropout=0.1
    ):
        super().__init__()

        self.d_model = d_model
        self.vocab_size = vocab_size
        self.max_length = max_length

        # Token embedding - converts word IDs to vectors
        self.token_embedding = nn.Embedding(
            vocab_size, d_model, padding_idx=0
        )

        # Positional encoding
        self.positional_encoding = PositionalEncoding(
            d_model, max_length, dropout
        )

        # Stack of transformer blocks
        self.transformer_blocks = nn.ModuleList([
            TransformerBlock(d_model, num_heads, d_ff, dropout)
            for _ in range(num_layers)
        ])

        # Final layer norm
        self.final_norm = nn.LayerNorm(d_model)

        # Output projection - converts back to vocabulary
        self.output_projection = nn.Linear(
            d_model, vocab_size, bias=False
        )

        # Tie weights between embedding and output
        self.output_projection.weight = (
            self.token_embedding.weight
        )

        # Initialize weights properly
        self._init_weights()

        # Count parameters
        total_params = sum(
            p.numel() for p in self.parameters()
        )
        print(
            f"  JARVIS Transformer initialized"
        )
        print(
            f"  Parameters: {total_params:,}"
        )
        print(
            f"  Layers: {num_layers}"
        )
        print(
            f"  Model dimension: {d_model}"
        )
        print(
            f"  Attention heads: {num_heads}"
        )

    def _init_weights(self):
        # Proper weight initialization for stable training
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.normal_(
                    module.weight, mean=0.0, std=0.02
                )
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.Embedding):
                nn.init.normal_(
                    module.weight, mean=0.0, std=0.02
                )

    def forward(self, input_ids, mask=None):
        # Convert token IDs to embeddings
        x = self.token_embedding(input_ids)
        x = x * math.sqrt(self.d_model)

        # Add positional encoding
        x = self.positional_encoding(x)

        # Create causal mask if not provided
        if mask is None:
            mask = self._causal_mask(
                input_ids.size(1), input_ids.device
            )

        # Pass through transformer blocks
        for block in self.transformer_blocks:
            x = block(x, mask)

        # Final normalization
        x = self.final_norm(x)

        # Project to vocabulary
        logits = self.output_projection(x)

        return logits

    def _causal_mask(self, size, device):
        # Causal mask prevents attending to future tokens
        # This is how language models learn to predict
        # the next word
        mask = torch.tril(
            torch.ones(size, size, device=device)
        ).unsqueeze(0).unsqueeze(0)
        return mask

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(exist_ok=True)
        torch.save({
            "model_state": self.state_dict(),
            "config": {
                "vocab_size": self.vocab_size,
                "d_model": self.d_model,
                "max_length": self.max_length,
            }
        }, path)
        print(f"  Model saved to {path}")

    @classmethod
    def load(cls, path, vocab_size):
        checkpoint = torch.load(
            path, map_location="cpu"
        )
        config = checkpoint["config"]
        model = cls(
            vocab_size=vocab_size,
            d_model=config["d_model"],
            max_length=config["max_length"],
        )
        model.load_state_dict(checkpoint["model_state"])
        print(f"  Model loaded from {path}")
        return model