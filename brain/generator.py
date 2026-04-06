 # ============================================================
# JARVIS BRAIN - Generator
# This is how JARVIS produces responses
# Takes input, thinks about it, generates words one by one
# This is real language generation not template retrieval
# ============================================================

import torch
import torch.nn.functional as F
from pathlib import Path


class JarvisGenerator:
    def __init__(self, model, tokenizer, device="cpu"):
        self.model = model
        self.tokenizer = tokenizer
        self.device = device
        self.model = self.model.to(device)
        self.model.eval()

    def generate(
        self,
        prompt,
        max_new_tokens=200,
        temperature=0.8,
        top_k=50,
        top_p=0.9,
        repetition_penalty=1.2
    ):
        # Generate a response to the given prompt
        # This is the real generation process

        # Encode the prompt
        input_ids = self.tokenizer.encode(
            prompt, max_length=256
        )
        input_tensor = torch.tensor(
            [input_ids], dtype=torch.long
        ).to(self.device)

        generated = list(input_ids)

        with torch.no_grad():
            for step in range(max_new_tokens):
                # Use only last max_length tokens
                context = torch.tensor(
                    [generated[-self.model.max_length:]],
                    dtype=torch.long
                ).to(self.device)

                # Get model predictions
                logits = self.model(context)

                # Focus on last token prediction
                next_logits = logits[0, -1, :]

                # Apply repetition penalty
                if repetition_penalty != 1.0:
                    for token_id in set(generated):
                        if token_id < len(next_logits):
                            next_logits[token_id] /= repetition_penalty

                # Apply temperature
                # Higher temperature = more creative
                # Lower temperature = more focused
                next_logits = next_logits / temperature

                # Apply top-k filtering
                if top_k > 0:
                    top_k_actual = min(
                        top_k, next_logits.size(-1)
                    )
                    values, _ = torch.topk(
                        next_logits, top_k_actual
                    )
                    min_value = values[-1]
                    next_logits = next_logits.masked_fill(
                        next_logits < min_value,
                        float('-inf')
                    )

                # Apply top-p (nucleus) filtering
                if top_p < 1.0:
                    sorted_logits, sorted_indices = (
                        torch.sort(
                            next_logits, descending=True
                        )
                    )
                    cumulative_probs = torch.cumsum(
                        F.softmax(sorted_logits, dim=-1),
                        dim=-1
                    )

                    # Remove tokens above threshold
                    sorted_indices_to_remove = (
                        cumulative_probs - F.softmax(
                            sorted_logits, dim=-1
                        ) > top_p
                    )
                    sorted_logits[
                        sorted_indices_to_remove
                    ] = float('-inf')
                    next_logits = torch.zeros_like(
                        next_logits
                    ).scatter_(
                        0,
                        sorted_indices,
                        sorted_logits
                    )

                # Sample from distribution
                probs = F.softmax(next_logits, dim=-1)
                next_token = torch.multinomial(probs, 1)
                next_token_id = next_token.item()

                # Stop at end of sequence token
                if next_token_id == self.tokenizer.EOS:
                    break

                generated.append(next_token_id)

        # Decode only the generated part
        generated_ids = generated[len(input_ids):]
        response = self.tokenizer.decode(generated_ids)

        return response

    def generate_with_context(
        self,
        conversation_history,
        max_new_tokens=150,
        temperature=0.7
    ):
        # Generate response aware of conversation history
        # Format the conversation as a prompt

        prompt_parts = []
        for turn in conversation_history[-5:]:
            if turn["role"] == "user":
                prompt_parts.append(
                    f"Human: {turn['content']}"
                )
            else:
                prompt_parts.append(
                    f"JARVIS: {turn['content']}"
                )

        prompt_parts.append("JARVIS:")
        prompt = "\n".join(prompt_parts)

        return self.generate(
            prompt,
            max_new_tokens=max_new_tokens,
            temperature=temperature
        )