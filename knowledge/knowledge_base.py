# ============================================================
# JARVIS - Knowledge Base
# Structured knowledge storage and retrieval
# ============================================================

import json
import os
import re
import datetime
from pathlib import Path


class KnowledgeBase:
    def __init__(self):
        self.root = Path(__file__).parent.parent
        self.data_path = self.root / "data"
        self.knowledge_file = self.data_path / "knowledge.json"
        self.knowledge = {}
        self._load()

        if not self.knowledge:
            self._seed_base_knowledge()

    # --------------------------------------------------------
    # CORE STORAGE
    # --------------------------------------------------------

    def store(self, domain, key, value,
              confidence=1.0, source="built_in"):
        if domain not in self.knowledge:
            self.knowledge[domain] = {}

        self.knowledge[domain][key] = {
            "value": value,
            "confidence": confidence,
            "source": source,
            "stored_at": str(datetime.datetime.now()),
            "access_count": 0,
        }
        self._save()

    def store_many(self, domain, facts,
                   confidence=1.0, source="built_in"):
        for key, value in facts.items():
            self.store(domain, key, value, confidence, source)

    def learn(self, key, value, source="user_taught"):
        domain = self._classify_domain(key, value)
        self.store(
            domain, key.lower(), value,
            confidence=1.0, source=source
        )
        return domain

    # --------------------------------------------------------
    # SEARCHING
    # --------------------------------------------------------

    def search(self, query):
        query_lower = query.lower()
        query_words = set(query_lower.split())

        stop_words = {
            "the", "a", "an", "is", "are", "was", "were",
            "what", "who", "where", "when", "why", "how",
            "tell", "me", "about", "explain", "describe",
            "i", "you", "it", "this", "that", "of", "in",
            "to", "for", "on", "with", "at", "by", "from",
            "do", "did", "does", "will", "would", "could",
            "should", "can", "give", "some", "more", "any"
        }

        superlatives = {
            "biggest", "largest", "smallest", "tallest",
            "shortest", "fastest", "slowest", "oldest",
            "newest", "best", "worst", "most", "least",
            "greatest", "highest", "lowest"
        }

        meaningful_words = (
            query_words - stop_words - superlatives
        )

        if not meaningful_words:
            meaningful_words = query_words - stop_words

        if not meaningful_words:
            return []

        results = []

        for domain, facts in self.knowledge.items():
            for key, fact_data in facts.items():
                score = 0
                key_lower = key.lower()
                key_words = set(key_lower.split())
                value_text = str(fact_data["value"]).lower()

                for word in meaningful_words:
                    word_lower = word.lower()

                    if word_lower == key_lower:
                        score += 10
                        continue

                    if word_lower in key_lower:
                        score += 6
                        continue

                    if (key_lower in word_lower and
                            len(key_lower) > 3):
                        score += 4
                        continue

                    if word_lower in key_words:
                        score += 5
                        continue

                    if (word_lower in value_text and
                            len(word_lower) > 2):
                        score += 2

                if score > 0:
                    results.append({
                        "domain": domain,
                        "key": key,
                        "value": fact_data["value"],
                        "confidence": fact_data["confidence"],
                        "score": score,
                        "source": fact_data["source"],
                    })

                    self.knowledge[domain][key][
                        "access_count"
                    ] += 1

        results.sort(key=lambda x: x["score"], reverse=True)
        self._save()
        return results[:10]

    def get(self, domain, key):
        if domain in self.knowledge:
            if key.lower() in self.knowledge[domain]:
                fact = self.knowledge[domain][key.lower()]
                fact["access_count"] += 1
                self._save()
                return fact
        return None

    def get_domain(self, domain):
        return self.knowledge.get(domain, {})

    def get_all_domains(self):
        return list(self.knowledge.keys())

    def get_stats(self):
        total_facts = sum(
            len(facts) for facts in self.knowledge.values()
        )
        return {
            "total_facts": total_facts,
            "domains": len(self.knowledge),
            "domain_breakdown": {
                domain: len(facts)
                for domain, facts in self.knowledge.items()
            }
        }

    # --------------------------------------------------------
    # DOMAIN CLASSIFICATION
    # --------------------------------------------------------

    def _classify_domain(self, key, value):
        text = (key + " " + str(value)).lower()

        domain_keywords = {
            "geography": [
                "country", "capital", "city", "continent",
                "ocean", "river", "mountain", "population",
                "located", "border", "region", "nation"
            ],
            "science": [
                "atom", "molecule", "gravity", "force",
                "energy", "physics", "chemistry", "biology",
                "element", "compound", "theory", "law",
                "quantum", "relativity", "evolution"
            ],
            "mathematics": [
                "number", "equation", "formula", "calculate",
                "geometry", "algebra", "calculus", "prime",
                "integer", "fraction", "percentage", "ratio"
            ],
            "history": [
                "war", "century", "ancient", "empire",
                "revolution", "civilization", "historical",
                "founded", "born", "died", "year", "era"
            ],
            "technology": [
                "computer", "software", "hardware", "internet",
                "programming", "algorithm", "data", "network",
                "artificial", "intelligence", "machine", "code"
            ],
            "language": [
                "word", "grammar", "sentence", "verb", "noun",
                "language", "speak", "written", "alphabet",
                "vocabulary", "definition", "meaning"
            ],
        }

        scores = {}
        for domain, keywords in domain_keywords.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scores[domain] = score

        if scores:
            return max(scores, key=scores.get)
        return "general"

    # --------------------------------------------------------
    # PERSISTENCE
    # --------------------------------------------------------

    def _save(self):
        self.data_path.mkdir(exist_ok=True)
        with open(self.knowledge_file, "w", encoding="utf-8") as f:
            json.dump(self.knowledge, f, indent=2)

    def _load(self):
        if self.knowledge_file.exists():
            with open(
                self.knowledge_file, "r", encoding="utf-8"
            ) as f:
                self.knowledge = json.load(f)

    # --------------------------------------------------------
    # BASE KNOWLEDGE
    # --------------------------------------------------------

    def _seed_base_knowledge(self):
        print("  Loading base knowledge...")

        self.store_many("geography", {
            "france": "France is a country in Western Europe. Its capital is Paris. Population approximately 68 million.",
            "paris": "Paris is the capital city of France. Known as the City of Light.",
            "germany": "Germany is a country in Central Europe. Its capital is Berlin. Population approximately 84 million.",
            "berlin": "Berlin is the capital city of Germany.",
            "japan": "Japan is an island nation in East Asia. Its capital is Tokyo. Known for technology, culture, and cuisine.",
            "tokyo": "Tokyo is the capital city of Japan and one of the most populous cities in the world.",
            "usa": "The United States of America is a country in North America. Its capital is Washington D.C. It has 50 states.",
            "washington dc": "Washington D.C. is the capital of the United States of America.",
            "uk": "The United Kingdom is a country in Northwestern Europe. Its capital is London. Comprises England, Scotland, Wales, and Northern Ireland.",
            "london": "London is the capital city of the United Kingdom.",
            "china": "China is the most populous country in the world located in East Asia. Capital is Beijing. Has the second largest economy.",
            "beijing": "Beijing is the capital city of China.",
            "india": "India is a country in South Asia. Its capital is New Delhi. Second most populous country with over 1.4 billion people.",
            "new delhi": "New Delhi is the capital city of India.",
            "australia": "Australia is a country and continent in the Southern Hemisphere. Capital is Canberra. Known for unique wildlife.",
            "canberra": "Canberra is the capital city of Australia.",
            "brazil": "Brazil is the largest country in South America. Its capital is Brasilia. Has the Amazon rainforest.",
            "russia": "Russia is the largest country in the world by area, covering approximately 17.1 million square kilometers. Its capital is Moscow.",
            "biggest country": "Russia is the largest country in the world by area, covering approximately 17.1 million square kilometers.",
            "largest country": "Russia is the largest country in the world by area, covering approximately 17.1 million square kilometers.",
            "smallest country": "Vatican City is the smallest country in the world by area, located within Rome, Italy.",
            "moscow": "Moscow is the capital city of Russia and the largest city in Europe.",
            "canada": "Canada is the second largest country in the world by area, located in North America. Its capital is Ottawa.",
            "africa": "Africa is the world's second largest continent with 54 countries and over 1.4 billion people.",
            "europe": "Europe is a continent comprising approximately 44 countries. Known for its rich history and culture.",
            "asia": "Asia is the world's largest continent both by area and population, home to over 4.7 billion people.",
        })

        self.store_many("science", {
            "gravity": "Gravity is the force that attracts objects toward one another. On Earth it pulls objects at 9.8 meters per second squared. Described by Newton and later Einstein.",
            "speed of light": "The speed of light in a vacuum is approximately 299,792,458 meters per second. Nothing can travel faster.",
            "atom": "An atom is the smallest unit of matter that retains the properties of an element. Made of protons, neutrons, and electrons.",
            "dna": "DNA stands for Deoxyribonucleic Acid. It carries the genetic information of all living organisms and determines inherited traits.",
            "evolution": "Evolution is the process of gradual change in species over generations through natural selection, as described by Charles Darwin.",
            "photosynthesis": "Photosynthesis is the process by which plants convert sunlight, water, and carbon dioxide into glucose and oxygen.",
            "quantum physics": "Quantum physics studies matter and energy at the smallest scales. It describes behavior that classical physics cannot explain, including wave-particle duality.",
            "relativity": "Einstein's theory of relativity describes how space, time, and gravity are connected. Special relativity gives us E equals mc squared.",
            "black hole": "A black hole is a region of spacetime where gravity is so strong that nothing, not even light, can escape its event horizon.",
            "big bang": "The Big Bang theory states the universe began approximately 13.8 billion years ago from an extremely hot and dense state.",
            "periodic table": "The periodic table organizes all 118 known chemical elements by atomic number and chemical properties.",
            "newton laws": "Newton's three laws of motion: First - objects stay at rest unless acted upon. Second - Force equals mass times acceleration. Third - every action has an equal and opposite reaction.",
            "einstein": "Albert Einstein was a German-born theoretical physicist who developed the theory of relativity. Born 1879, died 1955. Awarded the Nobel Prize in Physics in 1921.",
        })

        self.store_many("people", {
            "einstein": "Albert Einstein was a German-born theoretical physicist. He developed the theory of relativity and the famous equation E equals mc squared. Born March 14 1879, died April 18 1955. Won the Nobel Prize in Physics in 1921.",
            "newton": "Isaac Newton was an English mathematician and physicist. He formulated the laws of motion and universal gravitation. Born 1643, died 1727.",
            "darwin": "Charles Darwin was an English naturalist who developed the theory of evolution by natural selection. Born 1809, died 1882.",
            "tesla": "Nikola Tesla was a Serbian-American inventor and electrical engineer. Known for his work on alternating current electricity. Born 1856, died 1943.",
            "shakespeare": "William Shakespeare was an English playwright and poet. Considered the greatest writer in the English language. Born 1564, died 1616.",
        })

        self.store_many("mathematics", {
            "pi": "Pi is approximately 3.14159265. It is the ratio of a circle's circumference to its diameter. It is an irrational number.",
            "pythagorean theorem": "In a right triangle, the square of the hypotenuse equals the sum of squares of the other two sides. Written as a squared plus b squared equals c squared.",
            "prime number": "A prime number is a number greater than 1 that has no divisors other than 1 and itself. Examples include 2, 3, 5, 7, 11, 13, 17.",
            "fibonacci": "The Fibonacci sequence is a series where each number is the sum of the two preceding ones: 0, 1, 1, 2, 3, 5, 8, 13, 21...",
            "infinity": "Infinity is a concept describing something without any bound or limit. It is not a real number but a mathematical concept.",
            "zero": "Zero is the integer denoting the absence of quantity. It is neither positive nor negative. Its invention was revolutionary in mathematics.",
            "algebra": "Algebra is the branch of mathematics dealing with symbols and the rules for manipulating those symbols to solve equations.",
            "calculus": "Calculus is the mathematical study of continuous change. Developed independently by Newton and Leibniz. Has two branches: differential and integral.",
        })

        self.store_many("technology", {
            "artificial intelligence": "Artificial Intelligence is the simulation of human intelligence by machines. It includes learning, reasoning, problem solving, and self-correction.",
            "machine learning": "Machine learning is a subset of AI where systems automatically learn and improve from experience without being explicitly programmed for each task.",
            "neural network": "A neural network is a computing system inspired by biological brains. It consists of layers of interconnected nodes that process information.",
            "python": "Python is a high level programming language known for its simplicity and readability. Widely used in AI, data science, and web development. Created by Guido van Rossum.",
            "internet": "The internet is a global network of computers that communicate using standardized protocols. It connects billions of devices worldwide.",
            "algorithm": "An algorithm is a step by step set of instructions for solving a problem or accomplishing a task. The foundation of all computing.",
            "cpu": "A CPU or Central Processing Unit is the primary component of a computer that executes instructions. Often called the brain of the computer.",
            "ram": "RAM or Random Access Memory is temporary storage that a computer uses while running programs. It is much faster than hard drive storage.",
            "operating system": "An operating system manages computer hardware and software resources. Examples include Windows, macOS, and Linux.",
            "cloud computing": "Cloud computing delivers computing services over the internet including storage, servers, databases, and software on demand.",
            "jarvis system": "JARVIS is a personal AI assistant built entirely from scratch without depending on external AI services. It thinks, learns, remembers, and acts.",
        })

        self.store_many("history", {
            "world war 2": "World War 2 lasted from 1939 to 1945. It involved most of the world's nations and resulted in approximately 70 to 85 million deaths. Ended with Allied victory.",
            "world war 1": "World War 1 lasted from 1914 to 1918. It was triggered by the assassination of Archduke Franz Ferdinand. Resulted in about 20 million deaths.",
            "ancient egypt": "Ancient Egypt was one of the world's earliest civilizations, lasting from around 3100 BCE to 30 BCE. Known for pyramids, pharaohs, and hieroglyphics.",
            "roman empire": "The Roman Empire was one of the most powerful empires in history, lasting from 27 BCE to 476 CE. At its peak it covered much of Europe, North Africa, and the Middle East.",
            "french revolution": "The French Revolution lasted from 1789 to 1799. It overthrew the monarchy and fundamentally changed French society based on ideals of liberty and equality.",
            "industrial revolution": "The Industrial Revolution began in Britain around 1760 and transformed manufacturing, agriculture, and society through mechanization.",
            "moon landing": "On July 20 1969, NASA astronauts Neil Armstrong and Buzz Aldrin became the first humans to walk on the moon during the Apollo 11 mission.",
            "internet history": "The internet evolved from ARPANET developed by the US military in the late 1960s. It became publicly available in the early 1990s.",
        })

        self.store_many("general", {
            "jarvis": "JARVIS stands for Just A Rather Very Intelligent System. It is a personal AI assistant built entirely from scratch by its creator.",
            "breakfast": "Common breakfast foods include eggs, toast, cereal, oatmeal, fruit, yogurt, and coffee or tea. The best breakfast depends on personal preference and nutritional needs.",
            "sleep": "Adults typically need 7 to 9 hours of sleep per night for optimal health and cognitive function.",
            "water": "The human body is approximately 60 percent water. Drinking about 8 glasses of water per day is commonly recommended.",
            "exercise": "Regular exercise improves physical and mental health. The recommended minimum is 150 minutes of moderate activity per week.",
            "human body": "The human body has 206 bones, approximately 37 trillion cells, about 78 organs, and roughly 100 billion neurons in the brain.",
        })

        print("  ✓ Base knowledge loaded")