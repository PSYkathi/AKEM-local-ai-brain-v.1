from knowledge.knowledge_base import KnowledgeBase
from core.reasoning import ReasoningEngine

print("Testing Knowledge Base...")
kb = KnowledgeBase()
stats = kb.get_stats()
print(f"Total facts: {stats['total_facts']}")
print()

print("Searching for 'capital of France'...")
results = kb.search("capital of France")
print(f"Results found: {len(results)}")
for r in results[:3]:
    print(f"  Score:{r['score']} Key:{r['key']}")
    print(f"  Value:{r['value'][:60]}")
    print()

print("Searching for 'World War 2'...")
results = kb.search("World War 2")
print(f"Results found: {len(results)}")
for r in results[:3]:
    print(f"  Score:{r['score']} Key:{r['key']}")
    print(f"  Value:{r['value'][:60]}")
    print()

print("Searching for 'breakfast'...")
results = kb.search("breakfast")
print(f"Results found: {len(results)}")
for r in results[:3]:
    print(f"  Score:{r['score']} Key:{r['key']}")
    print(f"  Value:{r['value'][:60]}")
    print()