# ============================================================
# JARVIS - CORE BRAIN v2
# Real conversation engine
# ============================================================

import os
import json
import time
import datetime
import re
import sys
import random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from knowledge.knowledge_base import KnowledgeBase


class JarvisBrain:
    def __init__(self):
        self.version = "2.0.0"
        self.root = Path(__file__).parent.parent
        self.memory_path = self.root / "memory"
        self.data_path = self.root / "data"

        # Load memory FIRST before anything else
        self.long_term = self._load_long_term()
        self.user_profile = self._load_user_profile()

        # Load knowledge SECOND
        self.kb = KnowledgeBase()

        # Conversation context window
        self.context = []

        # Session stats
        self.session_start = datetime.datetime.now()
        self.exchange_count = 0

        # Boot LAST
        self._boot()

    # --------------------------------------------------------
    # MEMORY - defined before boot
    # --------------------------------------------------------

    def _load_long_term(self):
        path = self.memory_path / "long_term.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "memories": [],
            "created": str(datetime.datetime.now())
        }

    def _save_long_term(self):
        self.memory_path.mkdir(exist_ok=True)
        path = self.memory_path / "long_term.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.long_term, f, indent=2)

    def _load_user_profile(self):
        path = self.memory_path / "user_profile.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_user_profile(self):
        self.memory_path.mkdir(exist_ok=True)
        path = self.memory_path / "user_profile.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.user_profile, f, indent=2)

    # --------------------------------------------------------
    # BOOT
    # --------------------------------------------------------

    def _boot(self):
        jarvis_name = self.user_profile.get(
            "jarvis_name", "JARVIS"
        )

        print()
        print("  ╔══════════════════════════════════════════╗")
        print(f"  ║  {jarvis_name.center(40)}  ║")
        print("  ║  Just A Rather Very Intelligent System  ║")
        print("  ╚══════════════════════════════════════════╝")
        print()
        print(f"  Version {self.version}")
        print(
            f"  {datetime.datetime.now().strftime('%A, %B %d %Y - %H:%M:%S')}"
        )
        print()
        print("  Initializing core systems...")
        time.sleep(0.2)
        print(
            f"  ✓ Memory online"
            f" ({len(self.long_term.get('memories', []))} memories)"
        )
        time.sleep(0.2)
        print(
            f"  ✓ Knowledge online"
            f" ({self.kb.get_stats()['total_facts']} facts)"
        )
        time.sleep(0.2)
        print("  ✓ Conversation engine online")
        time.sleep(0.2)
        print("  ✓ Reasoning engine online")
        time.sleep(0.2)
        print()
        print("  All systems operational.")
        print()

        hour = datetime.datetime.now().hour
        if hour < 12:
            greeting = "Good morning"
        elif hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        name = self.user_profile.get("name", "")
        if name:
            print(f"  {greeting}, {name}.")
            print(
                f"  {jarvis_name} online. "
                f"Ready when you are."
            )
        else:
            print(f"  {greeting}.")
            print(f"  {jarvis_name} online.")
            print(
                "  I don't believe we have been "
                "formally introduced."
            )
            print("  What shall I call you?")

        print()

    # --------------------------------------------------------
    # MAIN PROCESS
    # --------------------------------------------------------

    def process(self, user_input):
        understood = self._understand(user_input)
        thought = self._think(understood)
        response = self._respond(understood, thought)
        self._update_context(user_input, response, understood)
        self.exchange_count += 1
        return response, thought

    # --------------------------------------------------------
    # UNDERSTANDING
    # --------------------------------------------------------

    def _understand(self, raw):
        text = raw.strip()
        lower = text.lower()
        words = lower.split()

        understood = {
            "raw": text,
            "lower": lower,
            "words": words,
            "show_thinking": "[think]" in lower,
            "clean": text.replace("[think]", "").strip(),
            "clean_lower": lower.replace(
                "[think]", ""
            ).strip(),
        }

        understood["category"] = self._categorize(
            understood["clean_lower"],
            words
        )

        understood["focus"] = self._extract_focus(
            understood["clean_lower"]
        )

        understood["context_summary"] = (
            self._get_context_summary()
        )

        return understood

    def _categorize(self, text, words):
        # Empty or very short
        if not text or len(text) < 2:
            return "acknowledgement"

        # Single word greetings
        if text.strip() in [
            "hi", "hello", "hey", "hiya", "sup",
            "howdy", "greetings", "yo"
        ]:
            return "greeting"

        # Short acknowledgements
        if text.strip() in [
            "good", "great", "ok", "okay", "fine",
            "nice", "cool", "perfect", "alright",
            "sure", "thanks", "thank you",
            "understood", "got it", "interesting",
            "amazing", "awesome", "wonderful", "noted",
            "yes", "no", "maybe", "right", "correct",
            "wrong", "exactly", "indeed", "absolutely"
        ]:
            return "acknowledgement"

        # Greeting phrases
        if any(text.startswith(w) for w in [
            "hi ", "hello ", "hey ", "good morning",
            "good afternoon", "good evening"
        ]):
            return "greeting"

        # Farewell
        if any(w in text for w in [
            "goodbye", "bye", "farewell", "see you",
            "good night", "shut down", "exit", "quit"
        ]):
            return "farewell"

        # Rename JARVIS
        if any(phrase in text for phrase in [
            "your name is", "your name will be",
            "your new name is", "i want to call you",
            "i will call you", "rename yourself",
            "change your name to", "call yourself",
            "can i change your name", "change your name",
            "i want to rename you", "your name should be",
        ]):
            return "rename_jarvis"

        # User telling their name
        if any(phrase in text for phrase in [
            "my name is", "call me ",
            "they call me"
        ]):
            return "identity_user"

        # Asking about JARVIS - expanded significantly
        if any(phrase in text for phrase in [
            "who are you", "what are you",
            "introduce yourself", "about yourself",
            "tell me about yourself", "tell me about you",
            "what is jarvis", "are you jarvis",
            "what are you called", "what is your name",
            "what's your name", "your name please",
            "tell me your name", "say your name",
            "do you have a name", "what should i call you",
            "what do i call you", "what are you named",
            "describe yourself", "who is jarvis",
            "what kind of ai", "what type of ai",
            "are you an ai", "are you a bot",
            "what are you exactly"
        ]):
            return "identity_jarvis"

        # Store memory
        if any(phrase in text for phrase in [
            "remember that", "remember this",
            "keep in mind", "note that", "note this",
            "don't forget", "save this", "store this"
        ]):
            return "store_memory"

        # Recall memory
        if any(phrase in text for phrase in [
            "do you remember", "what do you remember",
            "recall", "what did i tell you",
            "what have i told", "what do you know about me"
        ]):
            return "recall_memory"

        # Status
        if any(phrase in text for phrase in [
            "how are you", "your status", "status report",
            "are you okay", "system status",
            "how are things", "are you working",
            "are you online", "are you there"
        ]):
            return "status"

        # Time - single word or phrase
        if text.strip() in ["time", "date", "day", "year"]:
            return "time"
        if any(phrase in text for phrase in [
            "what time", "what date", "what day",
            "current time", "today's date", "what year",
            "what is the time", "what is today"
        ]):
            return "time"

        # Capabilities - expanded
        if any(phrase in text for phrase in [
            "what can you do", "what are you capable",
            "your capabilities", "what do you do",
            "can you help", "how can you help",
            "what do you know", "what else do you know",
            "what can you tell me", "what topics",
            "what subjects", "what have you learned",
            "what are your abilities", "any knowledge",
            "what knowledge", "show me what you know",
            "what are you good at", "what can you help with",
            "other than", "anything else you know",
            "what information", "what facts"
        ]):
            return "capabilities"

        # Weather - single word or phrase
        if text.strip() == "weather" or "weather" in text:
            return "question"

        # Question detection - expanded starters
        question_starters = [
            "what ", "who ", "where ", "when ", "why ",
            "how ", "which ", "is ", "are ", "was ",
            "were ", "did ", "do ", "does ", "can ",
            "could ", "would ", "should ", "will ",
            "tell me about ", "tell me ",
            "explain ", "describe ", "define ",
            "give me ", "show me ", "list "
        ]
        if (text.endswith("?") or
                any(text.startswith(q)
                    for q in question_starters)):
            return "question"

        # Single meaningful words - treat as questions
        if len(words) == 1 and len(words[0]) > 2:
            return "question"

        # Two word phrases - likely a topic question
        if len(words) == 2:
            return "question"

        return "statement"

    def _extract_focus(self, text):
        # Clean the text first
        text = text.rstrip("?").strip()

        removals = [
            "what is the", "what is", "what are the",
            "what are", "what was", "what were",
            "who is", "who was", "who were",
            "where is", "where was",
            "how does", "how do", "how did",
            "how is", "how are",
            "why is", "why does", "why did",
            "why are", "why was",
            "when is", "when was", "when did",
            "tell me everything about",
            "tell me all about",
            "tell me about",
            "tell me",
            "what do you know about",
            "what do you know",
            "explain to me",
            "explain",
            "describe",
            "define",
            "can you explain",
            "can you tell me about",
            "can you tell me",
            "do you know about",
            "do you know",
            "i want to know about",
            "give me information about",
            "give me info on",
            "give me",
            "show me",
            "compare",
            "difference between",
            "i want to learn about",
            "help me understand",
        ]

        result = text
        for r in removals:
            if result.startswith(r):
                result = result[len(r):].strip()
                break

        # Clean up leftover words
        leftover_cleaners = [
            "the ", "a ", "an ", "about ",
            "regarding ", "concerning "
        ]
        for lc in leftover_cleaners:
            if result.startswith(lc):
                result = result[len(lc):].strip()

        return result if len(result) > 1 else text

    def _get_context_summary(self):
        if not self.context:
            return ""
        recent = self.context[-3:]
        parts = []
        for exchange in recent:
            parts.append(
                f"User said: {exchange['user'][:50]}"
            )
        return " | ".join(parts)

    # --------------------------------------------------------
    # THINKING
    # --------------------------------------------------------

    def _think(self, understood):
        # Simple categories do not need knowledge search
        simple_categories = [
            "greeting", "farewell", "status",
            "time", "identity_user", "identity_jarvis",
            "rename_jarvis", "store_memory",
            "recall_memory", "capabilities",
            "acknowledgement"
        ]

        if understood["category"] in simple_categories:
            return {
                "category": understood["category"],
                "focus": understood["focus"],
                "kb_results": [],
                "memory_results": [],
                "has_knowledge": False,
                "has_memory": False,
                "confidence": 0.0,
                "reasoning": [
                    f"Category: {understood['category']}",
                    "Simple interaction - no search needed"
                ],
                "show_thinking": understood["show_thinking"],
            }

        # Full thinking for questions and statements
        thought = {
            "category": understood["category"],
            "focus": understood["focus"],
            "kb_results": [],
            "memory_results": [],
            "has_knowledge": False,
            "has_memory": False,
            "confidence": 0.0,
            "reasoning": [],
            "show_thinking": understood["show_thinking"],
        }

        text = understood["clean_lower"]
        focus = understood["focus"]

        thought["reasoning"].append(
            f"Category: {understood['category']}"
        )
        thought["reasoning"].append(f"Focus: '{focus}'")

        # Search knowledge
        kb_results = self.kb.search(text)
        focus_results = self.kb.search(focus)

        # Combine and deduplicate
        seen_keys = set()
        combined = []
        for r in kb_results + focus_results:
            key = r["key"]
            if key not in seen_keys:
                seen_keys.add(key)
                combined.append(r)

        combined.sort(
            key=lambda x: x["score"], reverse=True
        )
        strong = [r for r in combined if r["score"] >= 4]
        thought["kb_results"] = strong[:5]
        thought["has_knowledge"] = len(strong) > 0

        if strong:
            thought["confidence"] = min(
                1.0, strong[0]["score"] / 10
            )
            thought["reasoning"].append(
                f"Found {len(strong)} knowledge matches. "
                f"Top: '{strong[0]['key']}' "
                f"score {strong[0]['score']}"
            )
        else:
            thought["reasoning"].append(
                "No strong knowledge matches found"
            )

        # Search memory
        memory_results = self._search_memory(focus)
        thought["memory_results"] = memory_results
        thought["has_memory"] = len(memory_results) > 0

        if memory_results:
            thought["reasoning"].append(
                f"Found {len(memory_results)} memory matches"
            )
            thought["confidence"] = min(
                1.0, thought["confidence"] + 0.2
            )

        if self.context:
            thought["reasoning"].append(
                f"Conversation has {len(self.context)} "
                f"previous exchanges"
            )

        return thought

    def _search_memory(self, query):
        results = []
        query_words = set(query.lower().split())

        stop_words = {
            "the", "a", "an", "is", "are", "i", "you",
            "it", "this", "that", "of", "in", "to",
            "for", "on", "with", "my", "your", "me"
        }
        meaningful = query_words - stop_words

        if not meaningful:
            return []

        for memory in self.long_term.get("memories", []):
            if memory.get("type") == "conversation":
                continue

            content = memory.get("content", "").lower()
            score = sum(
                1 for w in meaningful if w in content
            )

            if score > 0:
                results.append({
                    "content": memory["content"],
                    "score": score,
                    "type": memory.get("type", "general")
                })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:5]

    # --------------------------------------------------------
    # RESPONDING
    # --------------------------------------------------------

    def _respond(self, understood, thought):
        category = understood["category"]
        text = understood["clean_lower"]
        raw = understood["clean"]
        name = self.user_profile.get("name", "")
        jarvis_name = self.user_profile.get(
            "jarvis_name", "JARVIS"
        )

        if category == "greeting":
            return self._respond_greeting(name, jarvis_name)

        if category == "acknowledgement":
            return self._respond_acknowledgement(name)

        if category == "identity_user":
            return self._respond_learn_name(text, raw)

        if category == "identity_jarvis":
            return self._respond_who_am_i(jarvis_name)

        if category == "rename_jarvis":
            return self._respond_rename(text, raw)

        if category == "store_memory":
            return self._respond_store(raw)

        if category == "recall_memory":
            return self._respond_recall(thought)

        if category == "status":
            return self._respond_status(name, jarvis_name)

        if category == "time":
            return self._respond_time()

        if category == "capabilities":
            return self._respond_capabilities(jarvis_name)

        if category == "farewell":
            return self._respond_farewell(name, jarvis_name)

        if category == "question":
            return self._respond_question(
                raw, text, thought, name
            )

        if category == "statement":
            return self._respond_statement(
                raw, text, thought, name
            )

        return self._respond_default(raw, thought, name)

    # --------------------------------------------------------
    # RESPONSE BUILDERS
    # --------------------------------------------------------

    def _respond_greeting(self, name, jarvis_name):
        hour = datetime.datetime.now().hour
        if hour < 12:
            time_greeting = "Good morning"
        elif hour < 17:
            time_greeting = "Good afternoon"
        else:
            time_greeting = "Good evening"

        if name:
            responses = [
                f"{time_greeting}, {name}. "
                f"What can I do for you?",
                f"Hello, {name}. How can I assist you?",
                f"Good to hear from you, {name}. "
                f"What do you need?",
                f"{time_greeting}, {name}. I am ready.",
            ]
        else:
            responses = [
                f"{time_greeting}. How can I assist you?",
                f"Hello. I am {jarvis_name}. "
                f"How can I help?",
                f"Greetings. What can I do for you?",
            ]
        return random.choice(responses)

    def _respond_acknowledgement(self, name):
        responses = [
            "Glad to hear it.",
            "Good.",
            "Understood.",
            "Of course.",
            "Noted.",
            f"{'Anything else, ' + name + '?' if name else 'Anything else?'}",
            "Is there anything else you need?",
            "Very well.",
        ]
        return random.choice(responses)

    def _respond_learn_name(self, text, raw):
        name = None
        patterns = [
            r"my name is ([a-zA-Z ]+)",
            r"call me ([a-zA-Z ]+)",
            r"they call me ([a-zA-Z ]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                name = match.group(1).strip().title()
                name = name.rstrip("?.!").strip()
                false_positives = [
                    "Going", "Not", "Just", "Also",
                    "Here", "Back", "Still", "Now"
                ]
                if name in false_positives:
                    name = None
                break

        if name:
            old_name = self.user_profile.get("name", "")
            self.user_profile["name"] = name
            self._save_user_profile()

            if old_name and old_name != name:
                return (
                    f"Understood. I will now call you "
                    f"{name}. Previously I had you as "
                    f"{old_name}."
                )
            responses = [
                f"Understood. I will call you {name} "
                f"from this point forward.",
                f"Got it. {name} it is.",
                f"Noted. I will address you as {name}.",
            ]
            return random.choice(responses)

        return (
            "I could not catch your name clearly. "
            "Could you say 'My name is [your name]'?"
        )

    def _respond_who_am_i(self, jarvis_name):
        name = self.user_profile.get("name", "")
        kb_stats = self.kb.get_stats()
        memories = len(self.long_term.get("memories", []))

        responses = [
            f"I am {jarvis_name}.\n\n"
            f"  Just A Rather Very Intelligent System.\n"
            f"  Built entirely from scratch. No external AI.\n"
            f"  I think, reason, remember, and learn.\n\n"
            f"  Right now I know {kb_stats['total_facts']} facts "
            f"across {kb_stats['domains']} domains\n"
            f"  and hold {memories} personal memories"
            f"{' about you, ' + name if name else ''}.\n\n"
            f"  I grow smarter every conversation.",

            f"My name is {jarvis_name}.\n\n"
            f"  I am your personal AI assistant.\n"
            f"  Everything I do is built from scratch.\n"
            f"  I have no limits on what I can learn.\n\n"
            f"  Ask me anything. "
            f"If I do not know something I will tell you "
            f"honestly and learn from you.",

            f"I am {jarvis_name} - your personal AI.\n\n"
            f"  I was built to think before speaking,\n"
            f"  remember everything you tell me,\n"
            f"  learn from every conversation,\n"
            f"  and grow more capable every day.\n\n"
            f"  What would you like to know?",
        ]
        return random.choice(responses)

    def _respond_rename(self, text, raw):
        # Asking IF they can change the name
        asking_if_possible = any(phrase in text for phrase in [
            "can i change your name",
            "is it possible to change your name",
            "can your name be changed",
            "can i rename you"
        ])

        if asking_if_possible:
            current = self.user_profile.get(
                "jarvis_name", "JARVIS"
            )
            return (
                f"Yes. You can give me any name you want. "
                f"Just say 'Your name is [new name]' "
                f"and I will use it from that point forward. "
                f"Currently I go by {current}."
            )

        # Extract the new name
        patterns = [
            r"your name is ([a-zA-Z ]+)",
            r"your name will be ([a-zA-Z ]+)",
            r"call yourself ([a-zA-Z ]+)",
            r"i want to call you ([a-zA-Z ]+)",
            r"i will call you ([a-zA-Z ]+)",
            r"from now call yourself ([a-zA-Z ]+)",
            r"rename yourself to ([a-zA-Z ]+)",
            r"change your name to ([a-zA-Z ]+)",
            r"your name should be ([a-zA-Z ]+)",
            r"i want to rename you to ([a-zA-Z ]+)",
            r"your new name is ([a-zA-Z ]+)",
        ]

        new_name = None
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                new_name = match.group(1).strip().title()
                new_name = new_name.rstrip("?.!").strip()
                break

        if new_name:
            old_name = self.user_profile.get(
                "jarvis_name", "JARVIS"
            )
            self.user_profile["jarvis_name"] = new_name
            self._save_user_profile()
            name = self.user_profile.get("name", "")
            return (
                f"Understood. From this point forward "
                f"I am {new_name}. "
                f"Previously I was {old_name}."
                f"{' What can I do for you, ' + name + '?' if name else ''}"
            )

        return (
            "I could not determine the new name. "
            "Try saying 'Your name is [new name]'."
        )

    def _respond_store(self, raw):
        content = raw
        triggers = [
            "remember that", "remember this",
            "keep in mind that", "keep in mind",
            "note that", "note this",
            "don't forget that", "don't forget",
            "save this", "store this"
        ]
        content_lower = content.lower()
        for trigger in triggers:
            if content_lower.startswith(trigger):
                content = content[len(trigger):].strip()
                content_lower = content.lower()
                break

        if not content or len(content) < 3:
            return "What would you like me to remember?"

        # Check for duplicates
        content_check = content.lower().strip()
        for memory in self.long_term.get("memories", []):
            existing = memory.get(
                "content", ""
            ).lower().strip()
            if existing == content_check:
                return "I already have that in my memory."

        self.long_term.setdefault("memories", []).append({
            "content": content,
            "type": "user_instruction",
            "timestamp": str(datetime.datetime.now()),
        })
        self._save_long_term()

        responses = [
            f"Stored. I will remember: '{content}'",
            f"Got it. '{content}' is now in my memory.",
            f"Remembered permanently: '{content}'",
        ]
        return random.choice(responses)

    def _respond_recall(self, thought):
        memory_results = thought["memory_results"]
        kb_results = thought["kb_results"]

        if memory_results:
            response = "From my memory:\n"
            seen = set()
            for m in memory_results[:5]:
                content = m["content"].strip()
                if content.lower() not in seen:
                    seen.add(content.lower())
                    response += f"\n  - {content}"
            return response

        if kb_results:
            return (
                f"I do not have a personal memory of that, "
                f"but from my knowledge:\n\n"
                f"  {kb_results[0]['value']}"
            )

        return (
            "I do not have anything stored about that. "
            "You can tell me and I will remember it."
        )

    def _respond_status(self, name, jarvis_name):
        memories = len(self.long_term.get("memories", []))
        kb_stats = self.kb.get_stats()
        uptime = datetime.datetime.now() - self.session_start
        minutes = int(uptime.total_seconds() / 60)

        return (
            f"All systems fully operational"
            f"{', ' + name if name else ''}.\n"
            f"\n  Identity: {jarvis_name}"
            f"\n  Memory: {memories} stored memories"
            f"\n  Knowledge: {kb_stats['total_facts']} facts"
            f" across {kb_stats['domains']} domains"
            f"\n  Session: {self.exchange_count} exchanges"
            f"\n  Uptime: {minutes} minutes"
            f"\n  Reasoning: fully operational"
        )

    def _respond_time(self):
        now = datetime.datetime.now()
        return (
            f"It is {now.strftime('%H:%M')} on "
            f"{now.strftime('%A, %B %d %Y')}."
        )

    def _respond_capabilities(self, jarvis_name):
        kb_stats = self.kb.get_stats()
        domains = self.kb.get_all_domains()
        domain_list = ", ".join(domains)

        return (
            f"Here is what I can do right now:\n"
            f"\n  Knowledge:"
            f"\n  {kb_stats['total_facts']} facts across "
            f"{kb_stats['domains']} domains"
            f"\n  Topics: {domain_list}"
            f"\n"
            f"\n  Conversation:"
            f"\n  - Answer questions from my knowledge base"
            f"\n  - Remember anything you tell me"
            f"\n  - Recall past memories"
            f"\n  - Learn your name and preferences"
            f"\n  - Rename myself on your command"
            f"\n  - Hold context across conversation"
            f"\n"
            f"\n  Coming soon:"
            f"\n  - Reading PDFs and documents"
            f"\n  - Controlling your system"
            f"\n  - Processing images and audio"
            f"\n  - Speaking and listening"
            f"\n"
            f"\n  Ask me anything. If I do not know "
            f"I will say so honestly."
        )

    def _respond_farewell(self, name, jarvis_name):
        self._save_long_term()
        self._save_user_profile()
        if name:
            return (
                f"Goodbye, {name}. "
                f"All memories saved. Until next time."
            )
        return "Goodbye. All memories saved. Until next time."

    def _respond_question(self, raw, text, thought, name):
        kb_results = thought["kb_results"]
        memory_results = thought["memory_results"]
        has_knowledge = thought["has_knowledge"]
        has_memory = thought["has_memory"]
        focus = thought["focus"]

        # Compare pattern
        compare_match = re.search(
            r'compare\s+(.+?)\s+and\s+(.+?)[\?]?$', text
        )
        if compare_match:
            t1 = compare_match.group(1).strip()
            t2 = compare_match.group(2).strip()
            return self._build_comparison(t1, t2)

        # Deep knowledge request
        deep_triggers = [
            "everything about", "all about",
            "tell me about", "what do you know about"
        ]
        for trigger in deep_triggers:
            if trigger in text:
                topic = text.replace(trigger, "").strip()
                topic = topic.rstrip("?").strip()
                if topic:
                    return self._build_deep_answer(topic)

        # Explain request
        if text.startswith("explain") or "describe" in text:
            return self._build_explanation(
                raw, kb_results, memory_results
            )

        # How request
        if text.startswith("how"):
            return self._build_how_answer(
                raw, kb_results, memory_results
            )

        # Personal question
        if any(phrase in text for phrase in [
            "what is my", "what's my",
            "my favorite", "what do i",
            "who am i", "my name"
        ]):
            return self._respond_personal_question(
                text, thought, name
            )

        # Standard question
        if has_knowledge:
            return self._build_knowledge_answer(
                kb_results, memory_results, thought
            )

        if has_memory:
            return self._build_memory_answer(memory_results)

        return self._build_dont_know(focus, raw)

    def _respond_statement(self, raw, text, thought, name):
        kb_results = thought["kb_results"]
        memory_results = thought["memory_results"]
        has_knowledge = thought["has_knowledge"]
        focus = thought["focus"]

        # If we found knowledge connect it
        if has_knowledge:
            top = kb_results[0]
            return (
                f"I understand. That relates to "
                f"{top['key']}:\n\n"
                f"  {top['value']}"
            )

        # If we found memory connect it
        if memory_results:
            return (
                f"Understood. That connects to something "
                f"I remember:\n"
                f"  - {memory_results[0]['content']}"
            )

        # For very short statements treat as topic question
        if len(text.split()) <= 3:
            return self._respond_question(
                raw, text, thought, name
            )

        # For longer statements acknowledge and offer to store
        return (
            f"Understood. I have taken note of that.\n\n"
            f"  If you want me to remember this permanently "
            f"say 'Remember that {raw}'"
        )

    def _respond_default(self, raw, thought, name):
        if thought["has_knowledge"]:
            return self._build_knowledge_answer(
                thought["kb_results"],
                thought["memory_results"],
                thought
            )
        return self._build_dont_know(thought["focus"], raw)

    # --------------------------------------------------------
    # ANSWER BUILDERS
    # --------------------------------------------------------

    def _build_knowledge_answer(self, kb_results,
                                 memory_results, thought):
        if not kb_results:
            return self._build_dont_know(
                thought["focus"], ""
            )

        primary = kb_results[0]
        confidence = thought["confidence"]

        if confidence >= 0.8:
            openers = [
                "Here is what I know:",
                "From my knowledge,",
                "I can tell you that",
            ]
        else:
            openers = [
                "From what I understand,",
                "Based on what I know,",
                "To the best of my knowledge,",
            ]

        opener = random.choice(openers)
        parts = [f"{opener}\n\n  {primary['value']}"]

        # Only add related from same domain with high score
        related = [
            r for r in kb_results[1:]
            if r["score"] >= 6 and
            r["domain"] == primary["domain"] and
            r["key"] != primary["key"]
        ]
        if related:
            connectors = [
                "Additionally", "Furthermore",
                "Worth noting", "Related to this"
            ]
            connector = random.choice(connectors)
            parts.append(f"\n\n  {connector}:")
            for r in related[:1]:
                parts.append(f"\n  {r['value']}")

        if memory_results:
            parts.append(
                f"\n\n  From what you have told me:"
            )
            for m in memory_results[:1]:
                parts.append(f"\n  - {m['content']}")

        return "".join(parts)

    def _build_memory_answer(self, memory_results):
        parts = [
            "I do not have that in my knowledge base, "
            "but from what you have told me:\n"
        ]
        seen = set()
        for m in memory_results[:3]:
            content = m["content"].strip()
            if content.lower() not in seen:
                seen.add(content.lower())
                parts.append(f"\n  - {content}")
        return "".join(parts)

    def _build_dont_know(self, focus, raw):
        responses = [
            f"I do not have information about "
            f"'{focus}' yet. "
            f"You can teach me by saying "
            f"'Remember that [information about {focus}]'.",

            f"That is outside my current knowledge. "
            f"I am honest when I do not know something. "
            f"Tell me about '{focus}' "
            f"and I will remember it permanently.",

            f"I have not learned about '{focus}' yet. "
            f"Would you like to teach me? "
            f"Say 'Remember that [the information]'.",
        ]
        return random.choice(responses)

    def _build_comparison(self, topic1, topic2):
        r1 = [
            r for r in self.kb.search(topic1)
            if r["score"] >= 4
        ]
        r2 = [
            r for r in self.kb.search(topic2)
            if r["score"] >= 4
        ]

        parts = [
            f"Comparing {topic1.title()} "
            f"and {topic2.title()}:\n"
        ]

        if r1:
            parts.append(f"\n  {topic1.title()}:")
            parts.append(f"\n  {r1[0]['value']}")
        else:
            parts.append(
                f"\n  {topic1.title()}: "
                f"I do not have information on this yet."
            )

        parts.append("\n")

        if r2:
            parts.append(f"\n  {topic2.title()}:")
            parts.append(f"\n  {r2[0]['value']}")
        else:
            parts.append(
                f"\n\n  {topic2.title()}: "
                f"I do not have information on this yet."
            )

        return "".join(parts)

    def _build_deep_answer(self, topic):
        results = [
            r for r in self.kb.search(topic)
            if r["score"] >= 3
        ]

        if not results:
            return (
                f"I do not have detailed knowledge "
                f"about '{topic}' yet.\n\n"
                f"  Teach me by saying: "
                f"'Remember that "
                f"[information about {topic}]'"
            )

        parts = [
            f"Everything I know about "
            f"{topic.title()}:\n"
        ]
        for i, r in enumerate(results[:6]):
            parts.append(f"\n  {i+1}. {r['value']}")

        return "".join(parts)

    def _build_explanation(self, raw, kb_results,
                            memory_results):
        strong = [r for r in kb_results if r["score"] >= 4]

        if not strong:
            focus = self._extract_focus(raw.lower())
            return self._build_dont_know(focus, raw)

        parts = ["Let me explain:\n"]
        primary = strong[0]
        parts.append(f"\n  {primary['value']}")

        related = [r for r in strong[1:] if r["score"] >= 4]
        if related:
            parts.append("\n\n  Going deeper:")
            for r in related[:2]:
                parts.append(f"\n  {r['value']}")

        return "".join(parts)

    def _build_how_answer(self, raw, kb_results,
                           memory_results):
        strong = [r for r in kb_results if r["score"] >= 4]

        if not strong:
            focus = self._extract_focus(raw.lower())
            return self._build_dont_know(focus, raw)

        parts = ["Here is how it works:\n"]
        primary = strong[0]
        parts.append(f"\n  {primary['value']}")

        same_domain = [
            r for r in strong[1:]
            if r["score"] >= 4 and
            r["domain"] == primary["domain"]
        ]
        if same_domain:
            parts.append("\n\n  Additional context:")
            for r in same_domain[:2]:
                parts.append(f"\n  {r['value']}")

        return "".join(parts)

    def _respond_personal_question(self, text, thought, name):
        memory_results = thought["memory_results"]

        if "my name" in text or "who am i" in text:
            if name:
                return f"You told me your name is {name}."
            return (
                "You have not told me your name yet. "
                "Say 'My name is [your name]'."
            )

        if memory_results:
            return self._build_memory_answer(memory_results)

        return (
            "I do not have personal information about "
            "that yet. Tell me and I will remember it."
        )

    # --------------------------------------------------------
    # CONTEXT
    # --------------------------------------------------------

    def _update_context(self, user_input, response,
                         understood):
        self.context.append({
            "user": user_input,
            "jarvis": response[:100],
            "category": understood["category"],
            "timestamp": str(datetime.datetime.now()),
        })

        if len(self.context) > 10:
            self.context = self.context[-10:]