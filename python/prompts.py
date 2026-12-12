"""
CoH1 × Mistral AI Mod - System Prompt Engine

Generates system and user prompts for the Mistral AI strategist, incorporating:
- CoH1 domain knowledge encoding (factions, difficulties, phases)
- Unit counter matrix
- Resource management rules
- Building and unit costs
- Dynamic prompt generation based on game state
- Faction-specific strategies (Allies/Axis)
- Game phase strategies (Early/Mid/Late)
- Difficulty doctrines (Easy/Normal/Hard/Expert)

Author: Coordination analysis - Phase 3 re-implementation
Version: 1.0.0
Date: 2026-12-12
"""

import json
import logging
from typing import Optional, Dict, Any, List, Union
from pathlib import Path

from schema import (
    GameState, Position, SquadData, CapturePointData, EnemyData,
    TechTreeData, BuildQueueItem, PopulationData, ResourceData,
    ResourceType, Faction, Difficulty, GamePhase, Posture
)

logger = logging.getLogger(__name__)

# ============================================
# Constants & Enums
# ============================================

# Faction-specific counters: what counters what
COUNTER_MATRIX = {
    # Infantry counters
    "riflemen": {"counters": "mg", "is_countered_by": "grenadier"},
    "grenadier": {"counters": "riflemen", "is_countered_by": "mortar"},
    "mortar": {"counters": "sniper", "is_countered_by": "mortar"},  # self-counter for simplicity
    "sniper": {"counters": "mortar", "is_countered_by": "riflemen"},
    "mg": {"counters": "riflemen", "is_countered_by": "sniper"},
    
    # Vehicle counters
    "light_tank": {"counters": "anti_tank_weapon", "is_countered_by": "medium_tank"},
    "medium_tank": {"counters": "light_tank", "is_countered_by": "anti_tank_weapon"},
    "heavy_tank": {"counters": "anti_tank_weapon", "is_countered_by": "faust, panzerschrek"},
    
    # Default
    "default": {"counters": "unknown", "is_countered_by": "unknown"},
}


# Doctrine templates by difficulty
DOCTRINE_TEMPLATES = {
    Difficulty.EASY: {
        "priority": "simple_attacks",
        "aggression": 0.3,
        "tech_speed": "fast",
        "build_queue_advantage": 1.5,
    },
    Difficulty.NORMAL: {
        "priority": "balanced",
        "aggression": 0.5,
        "tech_speed": "normal",
        "build_queue_advantage": 1.0,
    },
    Difficulty.HARD: {
        "priority": "aggressive_tech",
        "aggression": 0.7,
        "tech_speed": "slow",
        "build_queue_advantage": 0.8,
    },
    Difficulty.EXPERT: {
        "priority": "economic_dominance",
        "aggression": 0.9,
        "tech_speed": "very_slow",
        "build_queue_advantage": 0.6,
    },
}


# Game phase strategies
PHASE_STRATEGIES = {
    GamePhase.EARLY: {
        "focus": "early_pressure",
        "build_order": ["riflemen, engineer, munition_point"],
        "strategic_goal": "map_control",
        "risk_tolerance": 0.4,
    },
    GamePhase.MID: {
        "focus": "mid_game_engagement",
        "build_order": ["capture_points, mortar, light_tank"],
        "strategic_goal": "resource_control",
        "risk_tolerance": 0.6,
    },
    GamePhase.LATE: {
        "focus": "late_game_decisions",
        "build_order": ["heavy_tank, elite_units, fortifications"],
        "strategic_goal": "final_push_or_defense",
        "risk_tolerance": 0.8,
    },
}


# ============================================
# Prompt Generation Functions
# ============================================


def generate_system_prompt(
    faction: Faction,
    difficulty: Difficulty,
    game_phase: GamePhase,
    include_counter_matrix: bool = True,
    include_doctrine: bool = True,
    include_phase_strategy: bool = True,
    include_resource_rules: bool = True,
) -> str:
    """
    Generate the system prompt for the Mistral strategist.
    
    The system prompt contains all static domain knowledge that the AI needs
    to make strategic decisions in CoH1.
    
    Args:
        faction: Player faction (allies or axis)
        difficulty: AI difficulty level
        game_phase: Current game phase
        include_counter_matrix: Whether to include unit counters
        include_doctrine: Whether to include difficulty doctrines
        include_phase_strategy: Whether to include phase strategies
        include_resource_rules: Whether to include resource management rules
        
    Returns:
        System prompt string (≈5000+ characters with full knowledge)
    """
    
    # Build the prompt components
    components = []
    
    # Faction introduction
    faction_name = faction.value.title()
    components.append(
        f"# Faction: {faction_name}\n"
    )
    
    # Add counter matrix
    if include_counter_matrix:
        components.append(_generate_counter_matrix())
    
    # Add doctrine
    if include_doctrine:
        components.append(_generate_doctrine(difficulty))
    
    # Add phase strategy
    if include_phase_strategy:
        components.append(_generate_phase_strategy(game_phase))
    
    # Add resource rules
    if include_resource_rules:
        components.append(_generate_resource_rules())
    
    # Add general CoH1 guidelines
    components.append(_generate_general_guidelines())
    
    # Join all components
    system_prompt = "\n\n".join(components)
    
    logger.debug(f"Generated system prompt ({len(system_prompt)} characters)")
    return system_prompt


def generate_user_prompt(
    game_state: GameState,
    include_current_state: bool = True,
    include_available_actions: bool = True,
    include_objective: bool = True,
) -> str:
    """
    Generate the user prompt for the Mistral strategist.
    
    The user prompt contains the current game state and request for strategic decisions.
    
    Args:
        game_state: Current GameState object
        include_current_state: Whether to include full game state
        include_available_actions: Whether to list available actions
        include_objective: Whether to include strategic objective
        
    Returns:
        User prompt string
    """
    
    components = []
    
    # Game state summary
    if include_current_state:
        components.append(_generate_game_state_summary(game_state))
    
    # Available actions
    if include_available_actions:
        components.append(_generate_available_actions())
    
    # Strategic objective
    if include_objective:
        components.append(_generate_strategic_objective(game_state))
    
    # Format instructions
    components.append(_generate_format_instructions())
    
    # Join all components
    user_prompt = "\n\n".join(components)
    
    logger.debug(f"Generated user prompt ({len(user_prompt)} characters)")
    return user_prompt


def _generate_counter_matrix() -> str:
    """Generate the unit counter matrix section of the system prompt."""
    lines = [
        "\n# Unit Counter Matrix\n",
        "This section defines unit counters for tactical decision-making.",
        "",
    ]
    
    for unit, info in COUNTER_MATRIX.items():
        counter_text = f"counters: {info['counters']}" if info['counters'] != "unknown" else "counters: unknown"
        countered_text = f"is_countered_by: {info['is_countered_by']}" if info['is_countered_by'] != "unknown" else "is_countered_by: unknown"
        lines.append(f"- **{unit}**: {counter_text}, {countered_text}")
    
    lines.append(
        "\n*Units not explicitly listed use the default 'unknown' counter relations.*"
    )
    
    return "\n".join(lines)


def _generate_doctrine(difficulty: Difficulty) -> str:
    """Generate the difficulty doctrine section of the system prompt."""
    # Find the doctrine entry by matching difficulty value
    target = difficulty.value if hasattr(difficulty, 'value') else str(difficulty)
    for k, v in DOCTRINE_TEMPLATES.items():
        kval = k.value if hasattr(k, 'value') else str(k)
        if kval == target:
            # Format the doctrine entry
            lines = [
                f"\n# AI Difficulty Doctrine: {k.value.title()}\n",
                f"- **Priority**: {v['priority']}",
                f"- **Aggression Level**: {v['aggression']} (0.0 = passive, 1.0 = aggressive)",
                f"- **Tech Speed**: {v['tech_speed']}",
                f"- **Build Queue Advantage**: {v['build_queue_advantage']}x relative to normal",
                "",
                "Doctrine implications:",
            ]
            
            if v['priority'] == 'simple_attacks':
                lines.extend([
                    "- Prefers direct attacks over complex maneuvers",
                    "- Tech advances quickly to medium tanks",
                    "- Build queue prioritizes infantry and basic vehicles",
                ])
            elif v['priority'] == 'balanced':
                lines.extend([
                    "- Balanced approach between aggression and economy",
                    "- Adapts tech based on game state",
                    "- Build queue mixes infantry, vehicles, and support weapons",
                ])
            elif v['priority'] == 'aggressive_tech':
                lines.extend([
                    "- Aggressive early pressure with fast tech",
                    "- Prioritizes medium tanks and elite units",
                    "- Less economic management, more combat focus",
                ])
            elif v['priority'] == 'economic_dominance':
                lines.extend([
                    "- Focuses on economic superiority first",
                    "- Tech slowly but maximizes resource income",
                    "- Builds defensive structures and elite units late",
                ])
            
            lines.append("")
            return "\n".join(lines)
    
    # Fallback to normal difficulty doctrine
    normal = DOCTRINE_TEMPLATES[Difficulty.NORMAL]
    target = normal['priority'] if hasattr(normal, 'priority') else str(normal.get('priority', 'balanced'))
    lines = [
        f"\n# AI Difficulty Doctrine: Normal\n",
        f"- **Priority**: {target}",
        f"- **Aggression Level**: 0.5 (0.0 = passive, 1.0 = aggressive)",
        f"- **Tech Speed**: normal",
        f"- **Build Queue Advantage**: 1.0x relative to normal",
        "",
        "Doctrine implications:",
        "- Balanced approach between aggression and economy",
        "- Adapts tech based on game state",
        "- Build queue mixes infantry, vehicles, and support weapons",
    ]
    lines.append("")
    return "\n".join(lines)
    
    lines = [
        f"\n# AI Difficulty Doctrine: {difficulty.value.title()}\n",
        f"- **Priority**: {doctrine['priority']}",
        f"- **Aggression Level**: {doctrine['aggression']} (0.0 = passive, 1.0 = aggressive)",
        f"- **Tech Speed**: {doctrine['tech_speed']}",
        f"- **Build Queue Advantage**: {doctrine['build_queue_advantage']}x relative to normal",
        "",
        "Doctrine implications:",
    ]
    
    if doctrine['priority'] == 'simple_attacks':
        lines.extend([
            "- Prefers direct attacks over complex maneuvers",
            "- Tech advances quickly to medium tanks",
            "- Build queue prioritizes infantry and basic vehicles",
        ])
    elif doctrine['priority'] == 'balanced':
        lines.extend([
            "- Balanced approach between aggression and economy",
            "- Adapts tech based on game state",
            "- Build queue mixes infantry, vehicles, and support weapons",
        ])
    elif doctrine['priority'] == 'aggressive_tech':
        lines.extend([
            "- Aggressive early pressure with fast tech",
            "- Prioritizes medium tanks and elite units",
            "- Less economic management, more combat focus",
        ])
    elif doctrine['priority'] == 'economic_dominance':
        lines.extend([
            "- Focuses on economic superiority first",
            "- Tech slowly but maximizes resource income",
            "- Builds defensive structures and elite units late",
        ])
    
    lines.append("")
    return "\n".join(lines)


def _generate_phase_strategy(phase: GamePhase) -> str:
    """Generate the game phase strategy section of the system prompt."""
    strategy = PHASE_STRATEGIES.get(phase, PHASE_STRATEGIES[GamePhase.MID])
    
    lines = [
        f"\n# Game Phase: {phase.value.title()}\n",
        f"- **Focus**: {strategy['focus']}",
        f"- **Strategic Goal**: {strategy['strategic_goal']}",
        f"- **Risk Tolerance**: {strategy['risk_tolerance']} (0.0 = very cautious, 1.0 = very risky)",
        "",
        "Phase-specific guidance:",
    ]
    
    if strategy['focus'] == 'early_pressure':
        lines.extend([
            "- Apply early map control with infantry pushes",
            "- Capture strategic points quickly",
            "- Establish forward base positions",
            "- Tech to support weapons cautiously",
        ])
    elif strategy['focus'] == 'mid_game_engagement':
        lines.extend([
            "- Engage enemy forces with combined arms",
            "- Protect VPs (Victory Points) strongly",
            "- Tech to medium vehicles for firepower",
            "- Manage ammunition and fuel carefully",
        ])
    elif strategy['focus'] == 'late_game_decisions':
        lines.extend([
            "- Commit to late-game tech decisions",
            "- Build heavy tanks or elite infantry",
            "- Fortify positions or prepare final push",
            "- Manage resources for end-game units",
        ])
    
    lines.append("")
    return "\n".join(lines)


def _generate_resource_rules() -> str:
    """Generate the resource management rules section."""
    lines = [
        "\n# Resource Management Rules\n",
        "",
        "## Manpower",
        "- Riflemen cost: ~90 manpower",
        "- Engineer cost: ~200 manpower",
        "- Capturing points generates passive manpower",
        "- Losing squads reduces manpower pool",
        "",
        "## Fuel",
        "- Tanks and vehicles require fuel",
        "- Fuel nodes on map provide passive income",
        "- Lost vehicles lose their fuel cost",
        "",
        "## Munitions",
        "- Abilities require munitions (artillery, smokes)",
        "- Some units have munitions-based abilities",
        "- Capture points can provide munitions",
        "",
        "## Resource Priorities",
        "- Early game: Manpower focus (build infantry)",
        "- Mid game: Balance all three resources",
        "- Late game: Fuel for vehicles, munitions for abilities",
        "",
        "*Always maintain a resource margin of at least 20% of current spend*",
    ]
    
    return "\n".join(lines)


def _generate_general_guidelines() -> str:
    """Generate the general CoH1 guidelines section."""
    lines = [
        "\n# General Company of Heroes Guidelines\n",
        "",
        "- **Capture Points**: Control VPs for map control and resource income",
        "- **Squad Management**: Keep squads at full strength; reinforce when below 50%",
        "- **Vehicle Safety**: Avoid parking vehicles behind front lines",
        "- **Artillery Usage**: Use sparingly; has long cooldown and high munitions cost",
        "- **Retreat**: Retreat squads at ~30% health to preserve veterancy",
        "- **Flanking**: Flank enemy squads for damage bonus",
        "- **Cover**: Use terrain cover to reduce incoming damage",
        "",
        "*The AI should make decisions that are consistent with its difficulty doctrine",
        "and current game phase. Balance aggression with economic sustainability.*",
    ]
    
    return "\n".join(lines)


def _generate_game_state_summary(game_state: GameState) -> str:
    """Generate a game state summary for the user prompt."""
    resources = game_state.resources
    squads = game_state.squads
    capture_points = game_state.capture_points
    tech_tree = game_state.tech_tree
    population = game_state.population
    faction = game_state.faction
    
    lines = [
        f"\n# Current Game State\n",
        f"- **Faction**: {faction}",
        f"- **Game Phase**: {game_state.game_phase}",
        f"- **Game Time**: {game_state.game_time:.1f}s",
        f"- **Timestamp**: {game_state.timestamp:.1f}",
        "",
        "## Resources",
    ]
    
    # Resources
    res_lines = []
    for rtype in ["manpower", "fuel", "munitions"]:
        if rtype in resources:
            rd = resources[rtype]
            res_lines.append(f"  - **{rtype.capitalize()}**: {rd.current}/{rd.max} " +
                           f"(income: {rd.income}/s)")
    
    lines.append("\n".join(res_lines) if res_lines else "  - No resource data available")
    
    # Squads
    lines.append(
        f"\n## Squads ({len(squads)} active)"
    )
    if squads:
        for sq in squads[:5]:  # Show first 5
            health_pct = sq.health_percentage()
            lines.append(
                f"  - **Squad {sq.id}** ({sq.type}): {health_pct:.0%} health, "
                f"posture={sq.posture}, vet=lv{sq.vet_level}"
            )
        if len(squads) > 5:
            lines.append(f"  - ... and {len(squads) - 5} more squads")
    else:
        lines.append("  - No active squads")
    
    # Capture points
    lines.append(
        f"\n## Capture Points ({len(capture_points)} total)"
    )
    if capture_points:
        for cp in capture_points:
            owner_text = f"Owner: {cp.owner}" if cp.owner is not None else "Neutral"
            lines.append(
                f"  - **CP {cp.id}** at {cp.position.x:.0f}, {cp.position.z:.0f}: "
                f"{owner_text}, progress={cp.capture_progress:.0%}"
            )
    else:
        lines.append("  - No capture points")
    
    # Tech tree
    lines.append(
        f"\n## Tech Tree"
    )
    tech_parts = []
    for tier_name in ["tier_1", "tier_2", "tier_3"]:
        has_tier = getattr(tech_tree, tier_name, False)
        tech_parts.append(f"Tier {tier_name.split('_')[1]}: {'ON' if has_tier else 'OFF'}")
    lines.append("  - " + " | ".join(tech_parts))
    
    # Population
    lines.append(
        f"\n## Population: {population.current}/{population.max} "
        f"({population.percentage():.0f}%)"
    )
    
    return "\n".join(lines)


def _generate_available_actions() -> str:
    """Generate the available actions section of the user prompt."""
    lines = [
        "\n# Available Actions\n",
        "",
        "The following command types are available:",
        "",
        "### Build Commands",
        "  - `BUILD <building_type> <position>` - Build a structure",
        "    Examples: BUILD barracks [200, 200, 0]",
        "              BUILD fuel_dump [100, 50, 0]",
        "",
        "### Capture Commands",
        "  - `CAPTURE <point_id> <squad_id>` - Capture a point",
        "",
        "### Attack Move Commands",
        "  - `ATTACK_MOVE <squad_id> <position>` - Move squad and attack",
        "",
        "### Posture Commands",
        "  - `SET_POSTURE <squad_id> <posture>` - Set squad posture",
        "  - Postures: aggressive, defensive, retreat, hold",
        "",
        "### Produce Commands",
        "  - `PRODUCE <unit_type> <building_id> [count]` - Produce a unit",
        "    Examples: PRODUCE riflemen 1",
        "              PRODUCE riflemen 1 count=3",
        "",
        "### Retreat Commands",
        "  - `RETREAT <squad_id>` - Retreat a squad to safety",
        "",
        "### Stop Commands",
        "  - `STOP <squad_id>` - Stop a squad's current action",
        "",
        "### Hold Commands",
        "  - `HOLD <squad_id>` - Hold position",
        "",
        "*Respond with a JSON object containing 'intent' and 'reasoning' fields,",
        "  plus any relevant intent-specific fields (e.g., building_type, position).*",
    ]
    
    return "\n".join(lines)


def _generate_strategic_objective(game_state: GameState) -> str:
    """Generate the strategic objective section of the user prompt."""
    faction = game_state.faction
    phase = game_state.game_phase
    # Handle both enum and string types for game_phase
    phase_str = phase.value.title() if hasattr(phase, 'value') else str(phase).title()
    resources = game_state.resources
    capture_points = game_state.capture_points
    
    lines = [
        "\n# Strategic Objective\n",
        "",
        f"- **Faction**: {faction}",
        f"- **Current Phase**: {phase_str}",
        "",
        "## Current Situation Assessment",
    ]
    
    # Resource status
    res_lines = []
    for rtype in ["manpower", "fuel", "munitions"]:
        if rtype in resources:
            rd = resources[rtype]
            res_lines.append(
                f"  - {rtype.capitalize()}: {rd.current}/{rd.max} " +
                f"({rd.income:.1f}/s income)"
            )
    lines.append("\n".join(res_lines) if res_lines else "  - No resource data")
    
    # Capture point status
    lines.append(
        f"\n  - Control points: {len(capture_points)} on map"
    )
    if capture_points:
        allied_cps = sum(1 for cp in capture_points if cp.owner == 1)
        axis_cps = sum(1 for cp in capture_points if cp.owner == 2)
        lines.append(f"    - Allied: {allied_cps}, Axis: {axis_cps}")
    
    # Objective based on phase
    if phase == type(game_state.game_phase).__name__ if hasattr(type(game_state.game_phase), '__name__') else game_state.game_phase:
        pass  # placeholder
    
    lines.append(
        "\n  - **Primary Objective**: Maintain map control and resource advantage"
    )
    lines.append(
        "  - **Secondary Objective**: Tech progression and unit production"
    )
    
    lines.append(
        "\n  - **Tertiary Objective**: Minimize friendly casualties and preserve veterancy"
    )
    
    lines.append("")
    return "\n".join(lines)


def _generate_format_instructions() -> str:
    """Generate the JSON format instructions section."""
    lines = [
        "\n# Output Format\n",
        "",
        "You must respond with a valid JSON object following this exact schema:",
        "",
        "```json",
        "{",
        "  \"intent\": \"<INTENT_TYPE>\",",
        "  \"confidence\": <FLOAT_0_TO_1>,",
        "  \"reasoning\": \"<STRING_DESCRIBING_DECISION>\",",
        "  \"priority\": <INT_1_TO_5>",
        "}",
        "```",
        "",
        "Where `<INTENT_TYPE>` must be one of:",
        "",
        "  - \"BUILD\" - Build a structure",
        "  - \"CAPTURE\" - Capture a point",
        "  - \"ATTACK_MOVE\" - Move and attack",
        "  - \"SET_POSTURE\" - Set squad posture",
        "  - \"PRODUCE\" - Produce a unit",
        "  - \"RETREAT\" - Retreat a squad",
        "  - \"STOP\" - Stop a squad",
        "  - \"HOLD\" - Hold position",
        "",
        "Fields specific to each intent:",
        "",
        "  **BUILD**:",
        "    - \"building_type\": \"<structure_name>\",",
        "    - \"position\": [<x>, <y>, <z>],",
        "    - \"engineer_id\": <int>",
        "",
        "  **CAPTURE**:",
        "    - \"point_id\": <int>,",
        "    - \"squad_id\": <int>",
        "",
        "  **ATTACK_MOVE**:",
        "    - \"squad_id\": <int>,",
        "    - \"position\": [<x>, <y>, <z>],",
        "",
        "  **SET_POSTURE**:",
        "    - \"posture\": \"<aggressive|defensive|retreat|hold>\",",
        "",
        "  **PRODUCE**:",
        "    - \"unit_type\": \"<unit_name>\",",
        "    - \"building_id\": <int>,",
        "    - \"count\": <int>  (default: 1)",
        "",
        "  **RETREAT**:",
        "    - \"squad_id\": <int>",
        "",
        "  **STOP**:",
        "    - \"squad_id\": <int>",
        "",
        "  **HOLD**:",
        "    - \"squad_id\": <int>",
        "",
        "*Confidence should be a float between 0.0 and 1.0 indicating how certain",
        "the AI is of this decision. Priority should be an integer 1-5 (1=low, 5=high).*",
    ]
    
    return "\n".join(lines)


# ============================================
# Convenience Function
# ============================================

def create_prompt_pair(
    game_state: GameState,
    faction: Faction,
    difficulty: Difficulty,
    game_phase: GamePhase,
    include_counter_matrix: bool = True,
    include_doctrine: bool = True,
    include_phase_strategy: bool = True,
    include_resource_rules: bool = True,
) -> tuple[str, str]:
    """
    Create a system/user prompt pair for a given game state.
    
    This is a convenience function that generates both prompts in one call.
    
    Args:
        game_state: Current GameState object
        faction: Player faction
        difficulty: AI difficulty
        game_phase: Current game phase
        include_counter_matrix: Whether to include unit counters
        include_doctrine: Whether to include difficulty doctrines
        include_phase_strategy: Whether to include phase strategies
        include_resource_rules: Whether to include resource management rules
        
    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    system_prompt = generate_system_prompt(
        faction=faction,
        difficulty=difficulty,
        game_phase=game_phase,
        include_counter_matrix=include_counter_matrix,
        include_doctrine=include_doctrine,
        include_phase_strategy=include_phase_strategy,
        include_resource_rules=include_resource_rules,
    )
    
    user_prompt = generate_user_prompt(game_state=game_state)
    
    return system_prompt, user_prompt


# ============================================
# Module Main Block
# ============================================

if __name__ == "__main__":
    print("Testing Prompt Engine...")
    
    # Create a sample game state
    from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData, EnemyData
    
    state = GameState(
        version="1.0",
        player_id=1,
        timestamp=1234.5,
        game_time=300.0,
        game_phase="mid",
        resources={
            "manpower": ResourceData(500, 10, 1000),
            "fuel": ResourceData(300, 5, 800),
            "munitions": ResourceData(200, 3, 600),
        },
        squads=[
            SquadData(
                id=1, type="riflemen", health=0.8, max_health=1.0,
                vet_level=2, position=Position(100, 200, 0),
                posture="defensive", target=None, in_combat=False,
                under_fire=False, suppressed=False, pinned=False
            ),
            SquadData(
                id=2, type="engineer", health=0.9, max_health=1.0,
                vet_level=1, position=Position(150, 250, 0),
                posture="hold", target=None, in_combat=False,
                under_fire=False, suppressed=False, pinned=False
            ),
        ],
        capture_points=[
            CapturePointData(
                id=1, position=Position(500, 500, 0),
                owner=1, capture_progress=0.7, is_neutral=False
            ),
        ],
        tech_tree=TechTreeData(
            tier_1=True, tier_2=False, tier_3=False,
            abilities=["riflegrenade"], 
            tier_1_progress=0.5, tier_2_progress=0.0, tier_3_progress=0.0
        ),
        build_queue=[
            BuildQueueItem(
                item_type="unit", name="riflemen", progress=0.5,
                estimated_time=30, cost={"manpower": 300, "fuel": 0, "munitions": 0}
            ),
        ],
        population=PopulationData(current=20, max=100),
        faction="allies",
    )
    
    # Generate system prompt
    try:
        system_prompt = generate_system_prompt(
            faction="allies",
            difficulty="normal",
            game_phase="mid",
        )
        print(f"✅ System prompt generated ({len(system_prompt)} chars)")
        print(f"  First 200 chars: {system_prompt[:200]}...")
    except Exception as e:
        print(f"❌ System prompt error: {e}")
    
    # Generate user prompt
    try:
        user_prompt = generate_user_prompt(game_state=state)
        print(f"✅ User prompt generated ({len(user_prompt)} chars)")
        print(f"  First 200 chars: {user_prompt[:200]}...")
    except Exception as e:
        print(f"❌ User prompt error: {e}")
    
    # Create prompt pair
    try:
        sys_prompt,usr_prompt = create_prompt_pair(
            game_state=state,
            faction="allies",
            difficulty="normal",
            game_phase="mid",
        )
        print(f"✅ Prompt pair created")
        print(f"  System: {len(sys_prompt)} chars, User: {len(usr_prompt)} chars")
    except Exception as e:
        print(f"❌ Prompt pair error: {e}")
    
    print("Prompt engine tests completed!")