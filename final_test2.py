import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\Company of Heroes Relaunch\Mods\COh1AIMod\python')

# Fresh import AFTER path setup
import python.prompts
import importlib
importlib.reload(python.prompts)

# Now import from the reloaded module
from python.prompts import DOCTRINE_TEMPLATES, _generate_doctrine
from python.schema import Difficulty, GamePhase, Faction

# Check templates
print("=" * 60)
print("DOCTRINE_TEMPLATES values:")
for k, v in DOCTRINE_TEMPLATES.items():
    print(f"  {k.value}: {v}")
print()

# Check generated doctrine
print("=" * 60)
print("Generated doctrine per difficulty:")
for diff in [Difficulty.EASY, Difficulty.NORMAL, Difficulty.HARD, Difficulty.EXPERT]:
    t = _generate_doctrine(diff)
    lines = t.split('\n')
    priority_line = [l for l in lines if l.startswith('- **Priority**')][0] if any(l.startswith('- **Priority**') for l in lines) else 'N/A'
    tech_line = [l for l in lines if l.startswith('- **Tech Speed**')][0] if any(l.startswith('- **Tech Speed**') for l in lines) else 'N/A'
    print(f"  {diff.value}: priority={priority_line.split(': ')[1] if ':' in priority_line else 'N/A'}, tech={tech_line.split(': ')[1] if ':' in tech_line else 'N/A'}")
print()

# Check system prompts with different difficulties
print("=" * 60)
print("System prompt doctrine checks:")
for diff in [Difficulty.EASY, Difficulty.NORMAL, Difficulty.HARD, Difficulty.EXPERT]:
    sp = generate_system_prompt(
        faction=Faction.ALLIES,
        difficulty=diff,
        game_phase=GamePhase.MID,
    )
    # Check for doctrine-specific content
    has_simple = 'simple_attacks' in sp.lower()
    has_balanced = 'balanced' in sp.lower()
    has_aggressive = 'aggressive_tech' in sp.lower() or ('aggressive' in sp.lower() and 'economic' not in sp.lower())
    has_economic = 'economic_dominance' in sp.lower()
    
    print(f"  {diff.value}: simple={has_simple}, balanced={has_balanced}, aggressive={has_economic}, economic={has_economic}, len={len(sp)}")

print()
print("All final tests completed!")
