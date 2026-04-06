# ============================================================
# JARVIS - Reasoning Engine
# Connects memory and knowledge to form real answers
# ============================================================

import datetime
from pathlib import Path


class ReasoningEngine:
    def __init__(self, knowledge_base, memory):
        self.kb = knowledge_base
        self.memory = memory

    def reason(self, perception, thought):
        query = perception["raw"]
        intent = perception["intent"]

        reasoning_result = {
            "query": query,
            "intent": intent,
            "knowledge_found": [],
            "memory_found": thought.get("memory_retrieved", []),
            "confidence": 0.0,
            "knows": False,
            "partially_knows": False,
            "does_not_know": True,
            "response": None,
            "reasoning_steps": [],
        }

        reasoning_result["reasoning_steps"].append(
            "Searching knowledge base..."
        )

        kb_results = self.kb.search(query)

        # Only keep results with score 4 or higher
        quality_results = [
            r for r in kb_results if r["score"] >= 4
        ]
        reasoning_result["knowledge_found"] = quality_results

        if quality_results:
            top = quality_results[0]
            top_score = top["score"]
            top_confidence = top["confidence"]

            if top_score >= 5 and top_confidence >= 0.8:
                reasoning_result["knows"] = True
                reasoning_result["does_not_know"] = False
                reasoning_result["confidence"] = top_confidence
                reasoning_result["reasoning_steps"].append(
                    f"Strong match: '{top['key']}' "
                    f"score {top_score}"
                )
            elif top_score >= 4:
                reasoning_result["partially_knows"] = True
                reasoning_result["does_not_know"] = False
                reasoning_result["confidence"] = (
                    top_confidence * 0.6
                )
                reasoning_result["reasoning_steps"].append(
                    f"Partial match: '{top['key']}' "
                    f"score {top_score}"
                )
        else:
            reasoning_result["reasoning_steps"].append(
                "No strong matches found"
            )

        memory_results = thought.get("memory_retrieved", [])
        if memory_results:
            reasoning_result["reasoning_steps"].append(
                f"Found {len(memory_results)} relevant memories"
            )
            reasoning_result["confidence"] = min(
                1.0, reasoning_result["confidence"] + 0.2
            )

        reasoning_result["reasoning_steps"].append(
            f"Confidence: {reasoning_result['confidence']:.2f}"
        )

        return reasoning_result

    def assess_confidence(self, query):
        results = self.kb.search(query)
        if not results:
            return 0.0
        top = results[0]
        return min(1.0, (top["score"] / 10) * top["confidence"])