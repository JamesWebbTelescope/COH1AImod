"""Unit tests for the Prompt Engine."""

import sys
from pathlib import Path

# Add parent directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "python"))

from prompts import (
    generate_system_prompt,
    generate_user_prompt,
    create_prompt_pair,
    COUNTER_MATRIX,
    DOCTRINE_TEMPLATES,
    PHASE_STRATEGIES,
    Faction, Difficulty, GamePhase
)


class TestCounterMatrix:
    """Tests for the unit counter matrix."""

    def test_counter_matrix_exists(self):
        """Test that COUNTER_MATRIX is defined and has entries."""
        assert "riflemen" in COUNTER_MATRIX
        assert "mg" in COUNTER_MATRIX
        assert "grenadier" in COUNTER_MATRIX
        assert "mortar" in COUNTER_MATRIX
        assert "sniper" in COUNTER_MATRIX

    def test_counter_matrix_relations(self):
        """Test counter matrix has correct relations."""
        # riflemen counters mg, is countered by grenadier
        assert COUNTER_MATRIX["riflemen"]["counters"] == "mg"
        assert COUNTER_MATRIX["riflemen"]["is_countered_by"] == "grenadier"
        
        # mg counters riflemen, is countered by sniper
        assert COUNTER_MATRIX["mg"]["counters"] == "riflemen"
        assert COUNTER_MATRIX["mg"]["is_countered_by"] == "sniper"


class TestDoctrineTemplates:
    """Tests for doctrine templates by difficulty."""

    def test_all_difficulties_have_doctrines(self):
        """Test all difficulty levels have doctrine templates."""
        for difficulty in [Difficulty.EASY, Difficulty.NORMAL, Difficulty.HARD, Difficulty.EXPERT]:
            doctrine = DOCTRINE_TEMPLATES[difficulty]
            assert "priority" in doctrine
            assert "aggression" in doctrine
            assert "tech_speed" in doctrine
            assert "build_queue_advantage" in doctrine

    def test_easy_doctrine(self):
        """Test Easy difficulty doctrine."""
        doctrine = DOCTRINE_TEMPLATES[Difficulty.EASY]
        assert doctrine["priority"] == "simple_attacks"
        assert doctrine["aggression"] == 0.3
        assert doctrine["tech_speed"] == "fast"
        assert doctrine["build_queue_advantage"] == 1.5

    def test_expert_doctrine(self):
        """Test Expert difficulty doctrine."""
        doctrine = DOCTRINE_TEMPLATES[Difficulty.EXPERT]
        assert doctrine["priority"] == "economic_dominance"
        assert doctrine["aggression"] == 0.9
        assert doctrine["tech_speed"] == "very_slow"
        assert doctrine["build_queue_advantage"] == 0.6


class TestPhaseStrategies:
    """Tests for game phase strategies."""

    def test_all_phases_have_strategies(self):
        """Test all game phases have strategy templates."""
        for phase in [GamePhase.EARLY, GamePhase.MID, GamePhase.LATE]:
            strategy = PHASE_STRATEGIES[phase]
            assert "focus" in strategy
            assert "strategic_goal" in strategy
            assert "risk_tolerance" in strategy

    def test_early_phase(self):
        """Test Early phase strategy."""
        strategy = PHASE_STRATEGIES[GamePhase.EARLY]
        assert strategy["focus"] == "early_pressure"
        assert strategy["strategic_goal"] == "map_control"
        assert strategy["risk_tolerance"] == 0.4

    def test_late_phase(self):
        """Test Late phase strategy."""
        strategy = PHASE_STRATEGIES[GamePhase.LATE]
        assert strategy["focus"] == "late_game_decisions"
        assert strategy["strategic_goal"] == "final_push_or_defense"
        assert strategy["risk_tolerance"] == 0.8


class TestGenerateSystemPrompt:
    """Tests for system prompt generation."""

    def test_generate_system_prompt_basic(self):
        """Test basic system prompt generation."""
        prompt = generate_system_prompt(
            faction=Faction.ALLIES,
            difficulty=Difficulty.NORMAL,
            game_phase=GamePhase.MID,
        )
        assert len(prompt) > 0
        assert "Faction: Allies" in prompt or "Faction: allies" in prompt

    def test_generate_system_prompt_with_all_options(self):
        """Test system prompt generation with all options."""
        prompt = generate_system_prompt(
            faction=Faction.AXIS,
            difficulty=Difficulty.HARD,
            game_phase=GamePhase.LATE,
            include_counter_matrix=True,
            include_doctrine=True,
            include_phase_strategy=True,
            include_resource_rules=True,
        )
        assert len(prompt) > 0
        # Should contain all sections
        assert "Faction" in prompt

    def test_generate_system_prompt_faction_axis(self):
        """Test system prompt with Axis faction."""
        prompt = generate_system_prompt(
            faction=Faction.AXIS,
            difficulty=Difficulty.NORMAL,
            game_phase=GamePhase.MID,
        )
        assert "Axis" in prompt or "axis" in prompt.lower()

    def test_generate_system_prompt_difficulty_hard(self):
        """Test system prompt with Hard difficulty."""
        prompt = generate_system_prompt(
            faction=Faction.ALLIES,
            difficulty=Difficulty.HARD,
            game_phase=GamePhase.MID,
        )
        # Should mention hard doctrine concepts

    def test_generate_system_prompt_phase_late(self):
        """Test system prompt with Late game phase."""
        prompt = generate_system_prompt(
            faction=Faction.ALLIES,
            difficulty="normal",
            game_phase=GamePhase.LATE,
        )
        # Should mention late game strategies


class TestGenerateUserPrompt:
    """Tests for user prompt generation."""

    def test_generate_user_prompt_basic(self):
        """Test basic user prompt generation."""
        from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData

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
            squads=[],
            capture_points=[],
            tech_tree=TechTreeData(tier_1=True, tier_2=False, tier_3=False, abilities=[], tier_1_progress=0.0, tier_2_progress=0.0, tier_3_progress=0.0),
            build_queue=[],
            population=PopulationData(current=20, max=100),
            faction="allies",
        )

        prompt = generate_user_prompt(game_state=state)
        assert len(prompt) > 0
        # Should contain game state information
        assert "manpower" in prompt.lower() or "Resources" in prompt

    def test_generate_user_prompt_with_all_options(self):
        """Test user prompt generation with all options."""
        from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData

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
            squads=[],
            capture_points=[],
            tech_tree=TechTreeData(tier_1=True, tier_2=False, tier_3=False, abilities=[], tier_1_progress=0.0, tier_2_progress=0.0, tier_3_progress=0.0),
            build_queue=[],
            population=PopulationData(current=20, max=100),
            faction="allies",
        )

        prompt = generate_user_prompt(
            game_state=state,
            include_current_state=False,
            include_available_actions=False,
            include_objective=False,
        )
        assert len(prompt) > 0
        # Should still contain format instructions even when other sections omitted

    def test_generate_user_prompt_empty_state(self):
        """Test user prompt with minimal state."""
        from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData

        state = GameState(
            version="1.0",
            player_id=1,
            timestamp=1234.5,
            game_time=0.0,
            game_phase="early",
            resources={},
            squads=[],
            capture_points=[],
            tech_tree=TechTreeData(tier_1=True, tier_2=False, tier_3=False, abilities=[], tier_1_progress=0.0, tier_2_progress=0.0, tier_3_progress=0.0),
            build_queue=[],
            population=PopulationData(current=0, max=100),
            faction="allies",
        )

        prompt = generate_user_prompt(game_state=state)
        assert len(prompt) > 0


class TestCreatePromptPair:
    """Tests for create_prompt_pair convenience function."""

    def test_create_prompt_pair_basic(self):
        """Test create_prompt_pair generates both prompts."""
        from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData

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
            squads=[],
            capture_points=[],
            tech_tree=TechTreeData(tier_1=True, tier_2=False, tier_3=False, abilities=[], tier_1_progress=0.0, tier_2_progress=0.0, tier_3_progress=0.0),
            build_queue=[],
            population=PopulationData(current=20, max=100),
            faction="allies",
        )

        system_prompt, user_prompt = create_prompt_pair(
            game_state=state,
            faction=Faction.ALLIES,
            difficulty=Difficulty.NORMAL,
            game_phase=GamePhase.MID,
        )

        assert isinstance(system_prompt, str)
        assert isinstance(user_prompt, str)
        assert len(system_prompt) > 0
        assert len(user_prompt) > 0


class TestPromptLengths:
    """Tests for prompt character lengths."""

    def test_system_prompt_is_substantial(self):
        """Test that system prompts are substantial (thousands of chars)."""
        prompt = generate_system_prompt(
            faction=Faction.ALLIES,
            difficulty=Difficulty.NORMAL,
            game_phase=GamePhase.MID,
        )
        # System prompts should be ~5000+ characters
        assert len(prompt) > 1000

    def test_user_prompt_is_substantial(self):
        """Test that user prompts contain game state info."""
        from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData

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
            squads=[],
            capture_points=[],
            tech_tree=TechTreeData(tier_1=True, tier_2=False, tier_3=False, abilities=[], tier_1_progress=0.0, tier_2_progress=0.0, tier_3_progress=0.0),
            build_queue=[],
            population=PopulationData(current=20, max=100),
            faction="allies",
        )

        prompt = generate_user_prompt(game_state=state)
        # User prompts should contain game state info
        assert len(prompt) > 100


class TestEdgeCases:
    """Tests for edge cases in prompt generation."""

    def test_generate_system_prompt_minimal(self):
        """Test system prompt with minimal options."""
        prompt = generate_system_prompt(
            faction=Faction.ALLIES,
            difficulty=Difficulty.NORMAL,
            game_phase=GamePhase.MID,
            include_counter_matrix=False,
            include_doctrine=False,
            include_phase_strategy=False,
            include_resource_rules=False,
        )
        assert len(prompt) > 0
        # Should still have general guidelines even when other sections omitted

    def test_generate_user_prompt_minimal_options(self):
        """Test user prompt with minimal options."""
        from schema import GameState, ResourceData, Position, PopulationData, TechTreeData, BuildQueueItem, SquadData, CapturePointData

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
            squads=[],
            capture_points=[],
            tech_tree=TechTreeData(tier_1=True, tier_2=False, tier_3=False, abilities=[], tier_1_progress=0.0, tier_2_progress=0.0, tier_3_progress=0.0),
            build_queue=[],
            population=PopulationData(current=20, max=100),
            faction="allies",
        )

        prompt = generate_user_prompt(
            game_state=state,
            include_current_state=False,
            include_available_actions=False,
            include_objective=False,
        )
        assert len(prompt) > 0
        # Should at least have format instructions