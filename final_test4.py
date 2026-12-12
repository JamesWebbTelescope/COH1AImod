import sys
sys.path.insert(0, r'D:\SteamLibrary\steamapps\common\Company of Heroes Relaunch\Mods\COh1AIMod\python')

# Fresh import AFTER path setup
import python.prompts
import importlib
importlib.reload(python.prompts)

# Now import from the reloaded module
from python.prompts import DOCTRINE_TEMPLATES, _generate_doctrine, generate_system_prompt, generate_user_prompt, create_prompt_pair
from python.schema import Difficulty, GamePhase, Faction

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
    
    status = "PASS" if (has_simple if diff == Difficulty.EASY else (has_balanced if diff == Difficulty.NORMAL else (has_aggressive if diff == Difficulty.HARD else has_economic))) else "FAIL"
    print(f"  {diff.value}: simple={has_simple}, balanced={has_balanced}, aggressive={has_aggressive}, economic={has_economic} -> {status}, len={len(sp)}")

print()
print("=" * 60)
print("Doctrine content per difficulty:")
for diff in [Difficulty.EASY, Difficulty.NORMAL, Difficulty.HARD, Difficulty.EXPERT]:
    t = _generate_doctrine(diff)
    lines = t.split('\n')
    priority_line = [l for l in lines if l.startswith('- **Priority**')][0] if any(l.startswith('- **Priority**') for l in lines) else 'N/A'
    tech_line = [l for l in lines if l.startswith('- **Tech Speed**')][0] if any(l.startswith('- **Tech Speed**') for l in lines) else 'N/A'
    print(f"  {diff.value}: priority={priority_line.split(': ')[1] if ':' in priority_line else 'N/A'}, tech={tech_line.split(': ')[1] if ':' in tech_line else 'N/A'}, len={len(t)}")

print()
print("=" * 60)
print("Full system prompt generation tests:")
# Test all combinations
total = 0
passed = 0
for fac in [Faction.ALLIES, Faction.AXIS]:
    for diff in [Difficulty.EASY, Difficulty.NORMAL, Difficulty.HARD, Difficulty.EXPERT]:
        for phase in [GamePhase.EARLY, GamePhase.MID, GamePhase.LATE]:
            total += 1
            try:
                sp = generate_system_prompt(
                    faction=fac,
                    difficulty=diff,
                    game_phase=phase,
                )
                passed += 1
                print(f"  PASS {fac.value}/{diff.value}/{phase.value}: {len(sp)} chars")
            except Exception as e:
                print(f"  FAIL {fac.value}/{diff.value}/{phase.value}: {e}")

print(f"\nResults: {passed}/{total} tests passed")

print()
print("All final tests completed!")
