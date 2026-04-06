# ============================================================
# JARVIS - Responder
# Constructs responses from knowledge
# Combines facts, reasons across them, builds natural answers
# ============================================================

import datetime
import random
import re


class Responder:
    def __init__(self, knowledge_base):
        self.kb = knowledge_base

        self.confidence_phrases = {
            "high": [
                "Based on what I know,",
                "From my knowledge,",
                "I can tell you that",
                "Here is what I know:",
            ],
            "medium": [
                "From what I understand,",
                "Based on what I have learned,",
                "To the best of my knowledge,",
                "Here is what I have on this:",
            ],
            "low": [
                "I have some information on this:",
                "My knowledge on this is limited, but:",
                "I have partial information:",
            ],
            "none": [
                "I don't have information on that yet.",
                "That is outside my current knowledge.",
                "I haven't learned about that yet.",
            ]
        }

        self.connection_phrases = [
            "Additionally",
            "Furthermore",
            "Related to this",
            "Worth noting",
            "On the same topic",
        ]

        self.learning_phrases = [
            "If you have more details I would like to learn.",
            "You can teach me by saying 'Remember that'.",
            "I will remember anything you tell me.",
            "My knowledge grows with every conversation.",
        ]

    # --------------------------------------------------------
    # MAIN RESPONSE BUILDER
    # --------------------------------------------------------

    def build_response(self, query, kb_results,
                       memory_results, intent, user_name=""):

        # Filter to only strong results
        strong_results = [
            r for r in kb_results if r["score"] >= 4
        ]

        has_strong = len(strong_results) > 0
        has_memory = len(memory_results) > 0

        confidence = self._calculate_confidence(
            strong_results, memory_results
        )

        if confidence >= 0.8 and has_strong:
            return self._build_confident_response(
                query, strong_results,
                memory_results, confidence, user_name
            )
        elif confidence >= 0.4 and has_strong:
            return self._build_partial_response(
                query, strong_results,
                memory_results, confidence, user_name
            )
        elif has_memory and not has_strong:
            return self._build_memory_only_response(
                query, memory_results, user_name
            )
        else:
            return self._build_unknown_response(
                query, user_name
            )

    # --------------------------------------------------------
    # RESPONSE BUILDERS
    # --------------------------------------------------------

    def _build_confident_response(self, query, kb_results,
                                   memory_results, confidence,
                                   user_name):
        parts = []
        primary = kb_results[0]

        opener = random.choice(self.confidence_phrases["high"])
        parts.append(f"{opener}\n")
        parts.append(f"\n  {primary['value']}")

        # Only connect facts from same domain with high score
        connected = [
            r for r in kb_results[1:]
            if r["score"] >= 6 and
            r["key"] != primary["key"] and
            r["domain"] == primary["domain"]
        ]

        if connected:
            connector = random.choice(self.connection_phrases)
            parts.append(f"\n\n  {connector}:")
            for fact in connected[:2]:
                parts.append(f"\n  {fact['value']}")

        if memory_results:
            parts.append(f"\n\n  From our conversations:")
            for m in memory_results[:1]:
                parts.append(f"\n  - {m['content']}")

        return "".join(parts)

    def _build_partial_response(self, query, kb_results,
                                 memory_results, confidence,
                                 user_name):
        parts = []

        opener = random.choice(self.confidence_phrases["medium"])
        parts.append(f"{opener}\n")

        for r in kb_results[:2]:
            parts.append(f"\n  {r['value']}")

        parts.append(
            f"\n\n  My knowledge on this may be incomplete."
        )

        if memory_results:
            parts.append(f"\n  From our conversations:")
            for m in memory_results[:1]:
                parts.append(f"\n  - {m['content']}")

        invite = random.choice(self.learning_phrases)
        parts.append(f"\n\n  {invite}")

        return "".join(parts)

    def _build_memory_only_response(self, query,
                                     memory_results,
                                     user_name):
        parts = []
        parts.append(
            "I don't have this in my knowledge base, "
            "but from our conversations:\n"
        )

        # Deduplicate memories
        seen = set()
        unique_memories = []
        for m in memory_results:
            content = m["content"].lower().strip()
            for trigger in [
                "remember that", "remember this",
                "note that", "save this"
            ]:
                content = content.replace(trigger, "").strip()
            if content not in seen and len(content) > 3:
                seen.add(content)
                unique_memories.append(m)

        for m in unique_memories[:3]:
            parts.append(f"\n  - {m['content']}")

        parts.append(
            "\n\n  Would you like me to store more "
            "detailed knowledge on this topic?"
        )

        return "".join(parts)

    def _build_unknown_response(self, query, user_name):
        parts = []

        unknown = random.choice(self.confidence_phrases["none"])
        parts.append(f"{unknown}\n")

        topic = self._extract_topic(query)
        parts.append(
            f"\n  Topic: '{topic}'\n"
            f"  Status: Not in my knowledge base yet\n"
            f"  Action: Ready to learn\n"
        )

        invite = random.choice(self.learning_phrases)
        parts.append(f"\n  {invite}")

        return "".join(parts)

    def _extract_topic(self, query):
        query = query.strip()
        removals = [
            "what is", "what are", "what was", "what were",
            "who is", "who was", "who were",
            "where is", "where was",
            "when is", "when was",
            "how does", "how do", "how did",
            "tell me about", "tell me everything about",
            "what do you know about",
            "explain", "describe",
            "can you explain", "can you tell me about",
        ]

        result = query.lower()
        for r in removals:
            if result.startswith(r):
                result = result[len(r):].strip()
                break

        if result:
            result = result[0].upper() + result[1:]

        return result if result else query

    # --------------------------------------------------------
    # SPECIALIZED BUILDERS
    # --------------------------------------------------------

    def build_comparison_response(self, topic1, topic2):
        results1 = [
            r for r in self.kb.search(topic1)
            if r["score"] >= 4
        ]
        results2 = [
            r for r in self.kb.search(topic2)
            if r["score"] >= 4
        ]

        parts = []
        parts.append(
            f"Comparing {topic1.title()} and "
            f"{topic2.title()}:\n"
        )

        if results1:
            parts.append(f"\n  {topic1.title()}:")
            parts.append(f"\n  {results1[0]['value']}")
        else:
            parts.append(
                f"\n  {topic1.title()}: "
                f"Not enough knowledge on this yet."
            )

        if results2:
            parts.append(f"\n\n  {topic2.title()}:")
            parts.append(f"\n  {results2[0]['value']}")
        else:
            parts.append(
                f"\n\n  {topic2.title()}: "
                f"Not enough knowledge on this yet."
            )

        return "".join(parts)

    def build_deep_response(self, topic):
        results = [
            r for r in self.kb.search(topic)
            if r["score"] >= 3
        ]

        if not results:
            return (
                f"I don't have enough knowledge "
                f"about '{topic}' yet.\n\n"
                f"  You can teach me by saying "
                f"'Remember that [information about {topic}]'."
            )

        parts = []
        topic_title = self._extract_topic(topic)
        parts.append(
            f"Everything I know about {topic_title}:\n"
        )

        for i, r in enumerate(results[:6]):
            parts.append(f"\n  {i+1}. {r['value']}")

        return "".join(parts)

    def build_teach_confirmation(self, what_was_learned, domain):
        confirmations = [
            f"Understood. Stored in my {domain} knowledge.",
            f"Learned. That is now part of my permanent memory.",
            f"Stored permanently. I will never forget that.",
            f"Got it. My {domain} knowledge has been updated.",
        ]
        return random.choice(confirmations)

    # --------------------------------------------------------
    # INTENT SPECIFIC BUILDERS
    # --------------------------------------------------------

    def handle_explain(self, query, kb_results,
                        memory_results, user_name):
        strong = [r for r in kb_results if r["score"] >= 4]

        if not strong:
            return self._build_unknown_response(query, user_name)

        parts = []
        parts.append("Let me explain:\n")

        primary = strong[0]
        parts.append(f"\n  {primary['value']}")

        related = [
            r for r in strong[1:]
            if r["score"] >= 4
        ]
        if related:
            parts.append("\n\n  Going deeper:")
            for r in related[:2]:
                parts.append(f"\n  {r['value']}")

        if memory_results:
            parts.append("\n\n  From our conversations:")
            for m in memory_results[:1]:
                parts.append(f"\n  - {m['content']}")

        return "".join(parts)

    def handle_how(self, query, kb_results,
                    memory_results, user_name):
        strong = [r for r in kb_results if r["score"] >= 4]

        if not strong:
            return self._build_unknown_response(query, user_name)

        parts = []
        parts.append("Here is how it works:\n")

        primary = strong[0]
        parts.append(f"\n  {primary['value']}")

        # Only add context from same domain
        related = [
            r for r in strong[1:]
            if r["score"] >= 4 and
            r["domain"] == primary["domain"]
        ]
        if related:
            parts.append("\n\n  Additional context:")
            for r in related[:2]:
                parts.append(f"\n  {r['value']}")

        return "".join(parts)

    # --------------------------------------------------------
    # CONFIDENCE CALCULATION
    # --------------------------------------------------------

    def _calculate_confidence(self, kb_results, memory_results):
        if not kb_results and not memory_results:
            return 0.0

        confidence = 0.0

        if kb_results:
            top_score = kb_results[0]["score"]
            top_confidence = kb_results[0]["confidence"]

            if top_score >= 10:
                confidence = 0.95
            elif top_score >= 6:
                confidence = 0.8
            elif top_score >= 4:
                confidence = 0.6
            elif top_score >= 2:
                confidence = 0.3
            else:
                confidence = 0.1

            confidence *= top_confidence

        if memory_results:
            confidence = min(1.0, confidence + 0.1)

        return confidence