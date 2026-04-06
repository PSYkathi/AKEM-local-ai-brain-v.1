# ============================================================
# JARVIS - Entry Point
# ============================================================

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from core.brain import JarvisBrain

def main():
    try:
        jarvis = JarvisBrain()
    except Exception as e:
        print(f"CRITICAL ERROR DURING BOOT: {e}")
        return

    while True:
        try:
            user_input = input("  You: ").strip()
            if not user_input or len(user_input) < 2: continue

            print("-" * 55)
            response, thought = jarvis.process(user_input)

            # Use the dynamic name from the brain's profile
            j_name = jarvis.user_profile.get("jarvis_name", "JARVIS")

            if thought.get("show_thinking"):
                print(f"\n  [{j_name} REASONING]")
                for step in thought["reasoning"]:
                    print(f"    → {step}")

            print(f"\n  {j_name}: {response}\n")

            if thought["category"] == "farewell":
                break

        except KeyboardInterrupt:
            print(f"\n\n  System: Shutting down. Goodbye.")
            break

if __name__ == "__main__":
    main()