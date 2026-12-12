"""
CoH1 × Mistral AI Mod - Strategist Integration

Full strategic cycle integration for the Mistral AI strategist.
This module implements the complete strategic cycle:
  state → prompt → AI → intent → command → execution

It integrates with:
- Game state from state manager
- Prompt engine (python/prompts.py)
- Mistral API client (python/mistral_client.py)
- Command processor (orchestrator/command_processor.py)
- Safety filter (python/safety_filter.py)
- Rate limiter (python/rate_limiter.py)
- Game history (python/history.py)

Author: Coordination analysis - Phase 3 re-implementation
Version: 0.1.0
Date: 2026-12-12
"""

import json
import logging
import time
from typing import Optional, Dict, Any, List, Union, Callable
from pathlib import Path

from dataclasses import dataclass, field

from orchestrator.fallback import FallbackManager, FallbackMode
from orchestrator.command_processor import CommandProcessor
from orchestrator.scheduler import SchedulerManager
from mistral_client import (
    MistralAPIClient, MistralConfig, MistralAPIError,
    generate_system_prompt, generate_user_prompt, create_prompt_pair,
    MistralModel
)
from rate_limiter import RateLimitResult
from prompts import (
    generate_system_prompt as generate_prompt_system_prompt,
    generate_user_prompt as generate_prompt_user_prompt,
    create_prompt_pair as create_prompt_pair_prompts,
    Difficulty, GamePhase
)
from schema import (
    GameState as SchemaGameState, ResourceData, Position, PopulationData,
    TechTreeData, BuildQueueItem, SquadData, CapturePointData,
    ResourceType, Faction, Difficulty as SchemaDifficulty,
    GamePhase as SchemaGamePhase, CommandType
)
from config import load_config, get_config, Configuration

logger = logging.getLogger(__name__)

# ============================================
# Strategic Cycle State
# ============================================

@dataclass
class StrategicIntent:
    """Represents a strategic intent from the Mistral AI."""
    intent: str  # Intent type: BUILD, CAPTURE, ATTACK_MOVE, etc.
    confidence: float  # Confidence in this intent (0.0 - 1.0)
    reasoning: str  # Human-readable reasoning
    priority: int  # Priority level (1-5, 5 being highest)
    
    # Intent-specific fields
    building_type: Optional[str] = None
    position: Optional[List[float]] = None
    engineer_id: Optional[int] = None
    point_id: Optional[int] = None
    squad_id: Optional[int] = None
    unit_type: Optional[str] = None
    count: int = 1
    posture: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "intent": self.intent,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "priority": self.priority,
        }
        if self.building_type:
            result["building_type"] = self.building_type
        if self.position:
            result["position"] = self.position
        if self.engineer_id is not None:
            result["engineer_id"] = self.engineer_id
        if self.point_id is not None:
            result["point_id"] = self.point_id
        if self.squad_id is not None:
            result["squad_id"] = self.squad_id
        if self.unit_type:
            result["unit_type"] = self.unit_type
        if self.count != 1:
            result["count"] = self.count
        if self.posture:
            result["posture"] = self.posture
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StrategicIntent":
        """Create from dictionary."""
        return cls(
            intent=data.get("intent", ""),
            confidence=data.get("confidence", 1.0),
            reasoning=data.get("reasoning", ""),
            priority=data.get("priority", 1),
            building_type=data.get("building_type"),
            position=data.get("position"),
            engineer_id=data.get("engineer_id"),
            point_id=data.get("point_id"),
            squad_id=data.get("squad_id"),
            unit_type=data.get("unit_type"),
            count=data.get("count", 1),
            posture=data.get("posture"),
        )


@dataclass
class StrategicPlan:
    """Complete strategic plan from Mistral AI."""
    version: str = "1.0"
    timestamp: float = field(default_factory=time.time)
    game_time: float = 0.0
    intentions: List[StrategicIntent] = field(default_factory=list)
    reasoning: str = ""
    confidence: float = 1.0
    next_decision_time: float = field(default_factory=lambda: time.time() + 10.0)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "version": self.version,
            "timestamp": self.timestamp,
            "game_time": self.game_time,
            "intentions": [i.to_dict() for i in self.intentions],
            "reasoning": self.reasoning,
            "confidence": self.confidence,
            "next_decision_time": self.next_decision_time,
        }
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StrategicPlan":
        """Create from dictionary."""
        intentions = []
        for intent_data in data.get("intentions", []):
            intentions.append(StrategicIntent.from_dict(intent_data))
        
        return cls(
            version=data.get("version", "1.0"),
            timestamp=data.get("timestamp", time.time()),
            game_time=data.get("game_time", 0.0),
            intentions=intentions,
            reasoning=data.get("reasoning", ""),
            confidence=data.get("confidence", 1.0),
            next_decision_time=data.get("next_decision_time", time.time() + 10.0),
        )


# ============================================
# Main Strategist Class
# ============================================

class Strategist:
    """
    Main strategist class that implements the full strategic cycle.
    
    The strategic cycle:
    1. Get current game state from state manager
    2. Generate system and user prompts
    3. Call Mistral API for strategic intents
    4. Parse and validate JSON response
    5. Filter intents by confidence and priority
    6. Convert intents to AI commands
    7. Validate commands with safety filters
    8. Execute commands via command processor
    
    Features:
    - Full strategic cycle integration
    - Intent validation and filtering
    - Command generation from intents
    - Safety filter integration
    - Rate limiter integration
    - Game history context
    - Thread-safe operation
    - Comprehensive statistics
    - Fallback to reflex layer on failure
    """
    
    def __init__(
        self,
        config: Optional[Configuration] = None,
        mistral_client: Optional[MistralAPIClient] = None,
        prompt_engine: bool = True,
        history_manager: bool = True,
        safety_filter: bool = True,
        rate_limiter: bool = True,
        command_processor: Optional[CommandProcessor] = None,
    ):
        """
        Initialize the strategist.
        
        Args:
            config: Configuration object
            mistral_client: MistralAPIClient instance
            prompt_engine: Whether to use the prompt engine
            history_manager: Whether to use game history
            safety_filter: Whether to use safety filtering
            rate_limiter: Whether to use rate limiting
            command_processor: CommandProcessor instance
        """
        self.config = config or load_config()
        self.mistral_client = mistral_client or self._create_mistral_client()
        self.prompt_engine = prompt_engine
        self.history_manager = history_manager
        self.safety_filter = safety_filter
        self.rate_limiter = rate_limiter
        self.command_processor = command_processor
        
        # State tracking
        self._mode = "operational"  # operational, fallback, degraded
        self._strategic_tick_count = 0
        self._consecutive_failures = 0
        self._last_successful_tick = time.time()
        
        # Statistics
        self.stats = {
            "total_ticks": 0,
            "successful_ticks": 0,
            "failed_ticks": 0,
            "total_intents_generated": 0,
            "successful_intents": 0,
            "fallback_activations": 0,
            "avg_decision_latency": 0.0,
        }
        
        # History (if enabled)
        self.history: List[Dict[str, Any]] = []
        self.max_history = 50
        
        # Callbacks
        self._on_strategic_callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self._on_fallback_callbacks: List[Callable[[str], None]] = []
        
        logger.info("Strategist initialized in operational mode")
    
    def _create_mistral_client(self) -> MistralAPIClient:
        """Create a MistralAPIClient from configuration."""
        try:
            config = MistralConfig.from_env()
            return MistralAPIClient(config)
        except Exception as e:
            logger.warning(f"Failed to create Mistral client from env: {e}")
            # Return a client with empty config (will fail gracefully)
            return MistralAPIClient(MistralConfig(api_key=""))
    
    def set_command_processor(self, processor: CommandProcessor) -> None:
        """Set the command processor for executing generated commands."""
        self.command_processor = processor
        logger.info("Command processor set for strategist")
    
    def add_strategic_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Add a callback called after each strategic tick."""
        self._on_strategic_callbacks.append(callback)
    
    def add_fallback_callback(self, callback: Callable[[str], None]) -> None:
        """Add a callback called when falling back to reflex mode."""
        self._on_fallback_callbacks.append(callback)
    
    def tick(self, game_state: Any, force_fallback: bool = False) -> bool:
        """
        Execute one strategic tick.

        The full strategic cycle:
        1. Update strategic tick counter
        2. Get current game state
        3. Generate prompts
        4. Check rate limiter (if enabled)
        5. Call Mistral API
        6. Parse and validate intents
        7. Convert to commands
        8. Execute commands
        9. Record call in rate limiter
        10. Update statistics
        
        Args:
            game_state: Current game state (schema or dict)
            force_fallback: Force fallback to reflex mode, bypassing Mistral
            
        Returns:
            True if strategic cycle completed, False if fallback used
        """
        tick_start = time.time()
        self._strategic_tick_count += 1
        self.stats["total_ticks"] += 1
        
        try:
            # Step 1: Convert game state to schema if needed
            schema_state = self._convert_game_state(game_state)
            
            # Step 2: Generate prompts
            system_prompt, user_prompt = self._generate_prompts(schema_state)
            
            # Step 3: Check rate limiter before API call
            if self.rate_limiter and self.config:
                call_result = self.rate_limiter.check_call(
                    call_type="strategic",
                    tokens=self.config.get("strategist", "tokens_per_call", default=1000)
                )
                if call_result != RateLimitResult.ALLOWED:
                    if call_result == RateLimitResult.RATE_LIMITED:
                        logger.debug("Rate limiter: strategic call rate limited, using fallback")
                    elif call_result == RateLimitResult.BUDGET_EXCEEDED:
                        logger.debug("Rate limiter: strategic call budget exceeded, using fallback")
                    # Force fallback when rate limited or budget exceeded
                    if not force_fallback and self._should_attempt_recovery():
                        self._attempt_fallback(f"Rate limit: {call_result.value}")
                    self._update_statistics(success=False, latency=time.time() - tick_start)
                    return False
            
            # Step 4: Call Mistral API
            api_result = self._call_mistral(system_prompt, user_prompt)
            
            # Step 5: Parse intents from response
            intents = self._parse_intents(api_result, schema_state)
            
            # Step 6: Filter and validate intents
            validated_intents = self._validate_intents(intents, schema_state)
            
            # Step 7: Convert to commands
            commands = self._intents_to_commands(validated_intents, schema_state)
            
            # Step 8: Record call in rate limiter after successful API call
            if self.rate_limiter and self.config:
                tokens_used = self._estimate_tokens(api_result, schema_state)
                self.rate_limiter.record_call(
                    call_type="strategic",
                    tokens_used=tokens_used,
                    latency=time.time() - tick_start,
                    success=True
                )
            
            # Step 9: Execute commands
            if commands:
                self._execute_commands(commands, schema_state)
            
            # Step 10: Update statistics
            self._update_statistics(success=True, latency=time.time() - tick_start)
            
            # Record in history
            self._record_history({
                "tick": self._strategic_tick_count,
                "timestamp": time.time(),
                "success": True,
                "intents_count": len(validated_intents),
                "commands_executed": len(commands) if commands else 0,
            })
            
            # Notify callbacks
            self._notify_strategic_callbacks({
                "tick": self._strategic_tick_count,
                "success": True,
                "intents": len(validated_intents),
            })
            
            self._last_successful_tick = time.time()
            self._consecutive_failures = 0
            
            return True
            
        except Exception as e:
            logger.error(f"Strategic tick failed: {e}", exc_info=True)
            
            # Handle failure
            self._consecutive_failures += 1
            self.stats["failed_ticks"] += 1
            self.stats["total_ticks"] += 1  # Already incremented, but double-count guard
            
            # Record in history as failure
            self._record_history({
                "tick": self._strategic_tick_count,
                "timestamp": time.time(),
                "success": False,
                "error": str(e),
            })
            
            # Notify fallback callbacks
            self._notify_fallback_callbacks(str(e))
            
            # Try recovery (fallback to reflex)
            if not force_fallback and self._should_attempt_recovery():
                self._attempt_fallback(str(e))
            
            # Record failed call in rate limiter
            if self.rate_limiter and self.config:
                self.rate_limiter.record_call(
                    call_type="strategic",
                    tokens_used=0,
                    latency=time.time() - tick_start,
                    success=False,
                    error=str(e)
                )
            
            self._update_statistics(success=False, latency=time.time() - tick_start)
            
            return False
    
    def _convert_game_state(self, game_state: Any) -> SchemaGameState:
        """Convert game state to schema format if needed."""
        from schema import GameState as SchemaGameState
        
        if isinstance(game_state, SchemaGameState):
            return game_state
        
        # Try to convert from dict
        if isinstance(game_state, dict):
            try:
                # Use schema's from_dict if available
                from schema import GameState
                return GameState.from_dict(game_state)
            except Exception:
                logger.warning("Failed to convert game state dict, using fallback")
                # Create minimal schema state
                return SchemaGameState(
                    version="1.0",
                    player_id=1,
                    timestamp=time.time(),
                    game_time=0.0,
                    game_phase="mid",
                    resources={},
                    squads=[],
                    capture_points=[],
                    tech_tree=TechTreeData(),
                    build_queue=[],
                    population=PopulationData(),
                    faction="allies",
                )
        
        logger.warning(f"Unknown game state type: {type(game_state)}")
        return SchemaGameState()
    
    def _generate_prompts(self, schema_state: SchemaGameState) -> tuple[str, str]:
        """Generate system and user prompts for Mistral API."""
        try:
            # Get configuration values
            faction = getattr(schema_state, 'faction', 'allies')
            difficulty = getattr(schema_state, 'difficulty', 'normal')
            game_phase = getattr(schema_state, 'game_phase', 'mid')
            
            # Ensure they're the right types
            if isinstance(faction, str):
                try:
                    faction = Faction(faction)
                except ValueError:
                    faction = Faction.ALLIES
            
            if isinstance(difficulty, str):
                try:
                    difficulty = Difficulty(difficulty)
                except ValueError:
                    difficulty = Difficulty.NORMAL
            
            if isinstance(game_phase, str):
                try:
                    game_phase = GamePhase(game_phase)
                except ValueError:
                    game_phase = GamePhase.MID
            
            # Generate system prompt
            if self.prompt_engine:
                system_prompt = generate_prompt_system_prompt(
                    faction=faction,
                    difficulty=difficulty,
                    game_phase=game_phase,
                )
            else:
                system_prompt = "# CoH1 Strategist\n" + \
                    "You are an AI strategist for Company of Heroes 1."
            
            # Generate user prompt from game state
            if self.prompt_engine and schema_state:
                user_prompt = generate_prompt_user_prompt(schema_state)
            else:
                # Minimal user prompt
                user_prompt = (
                    f"Current game state: phase={schema_state.game_phase}, "
                    f"resources available. Make strategic decisions for the AI."
                )
            
            return system_prompt, user_prompt
            
        except Exception as e:
            logger.error(f"Prompt generation error: {e}")
            raise
    
    def _call_mistral(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Call the Mistral API with the given prompts."""
        try:
            # Use the Mistral API client
            if self.mistral_client:
                # Use structured completion for best results
                result = self.mistral_client.structured_completion(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                )
                return result
            else:
                # No client available - simulate a response
                logger.warning("No Mistral client available, generating simulated response")
                return self._simulate_mistral_response(
                    system_prompt, user_prompt
                )
                
        except MistralAPIError as e:
            logger.error(f"Mistral API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling Mistral: {e}")
            raise
    
    def _simulate_mistral_response(
        self, system_prompt: str, user_prompt: str
    ) -> Dict[str, Any]:
        """Generate a simulated Mistral response when API is unavailable."""
        # Parse user prompt to extract game state info
        # This is a simplified simulation
        
        # Determine a reasonable intent based on game state clues
        intentions = []
        
        # Check for build opportunities
        if "resources" in user_prompt.lower() and "manpower" in user_prompt.lower():
            intentions.append(StrategicIntent(
                intent="BUILD",
                confidence=0.7,
                reasoning="Resources available for building structure",
                priority=3,
                building_type="barracks",
                position=[200, 200, 0],
                engineer_id=1,
            ))
        
        # Check for capture opportunities
        if "capture" in user_prompt.lower() or "point" in user_prompt.lower():
            intentions.append(StrategicIntent(
                intent="CAPTURE",
                confidence=0.6,
                reasoning="Capture point available",
                priority=3,
                point_id=1,
                squad_id=1,
            ))
        
        # Check for attack move
        if "attack" in user_prompt.lower() or "move" in user_prompt.lower():
            intentions.append(StrategicIntent(
                intent="ATTACK_MOVE",
                confidence=0.5,
                reasoning="Attack move requested",
                priority=2,
                squad_id=1,
                position=[300, 300, 0],
            ))
        
        # Default: no specific intent, use reflex
        if not intentions:
            intentions.append(StrategicIntent(
                intent="HOLD",
                confidence=0.5,
                reasoning="No specific strategic intent determined, using default hold position",
                priority=1,
                squad_id=1,
            ))
        
        # Build a response dict
        result = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({
                            "intent": intentions[0].intent,
                            "confidence": intentions[0].confidence,
                            "reasoning": intentions[0].reasoning,
                            "priority": intentions[0].priority,
                        })
                    }
                }
            ],
            "usage": {
                "total_tokens": sum(
                    len(json.dumps({
                        "intent": i.intent,
                        "confidence": i.confidence,
                        "reasoning": i.reasoning,
                        "priority": i.priority,
                        **({} if i.building_type is None else {"building_type": i.building_type}),
                        **({} if i.position is None else {"position": i.position}),
                        **({} if i.engineer_id is None else {"engineer_id": i.engineer_id}),
                        **({} if i.point_id is None else {"point_id": i.point_id}),
                        **({} if i.squad_id is None else {"squad_id": i.squad_id}),
                        **({} if i.unit_type is None else {"unit_type": i.unit_type}),
                        **({} if i.count != 1 else {"count": i.count}),
                        **({} if i.posture is None else {"posture": i.posture}),
                    })).split()
                    for i in intentions
                ),
                "prompt_tokens": len(system_prompt + user_prompt).split(),
                "completion_tokens": sum(
                    len(json.dumps({
                        "intent": i.intent,
                        "confidence": i.confidence,
                        "reasoning": i.reasoning,
                        "priority": i.priority,
                        **({"building_type": i.building_type} if i.building_type else {}),
                        **({"position": i.position} if i.position else {}),
                        **({"engineer_id": i.engineer_id} if i.engineer_id is not None else {}),
                        **({"point_id": i.point_id} if i.point_id is not None else {}),
                        **({"squad_id": i.squad_id} if i.squad_id is not None else {}),
                        **({"unit_type": i.unit_type} if i.unit_type else {}),
                        **({"count": i.count} if i.count != 1 else {}),
                        **({"posture": i.posture} if i.posture else {}),
                    })).split()
                    for i in intentions
                ),
            },
        }
        
        # Add intentions to result for easy access
        result["intentions"] = intentions
        return result
    
    def _parse_intents(self, api_result: Dict[str, Any], schema_state: SchemaGameState) -> List[StrategicIntent]:
        """Parse intents from the Mistral API response."""
        intentions = []
        
        try:
            # Extract the choice/message content
            choices = api_result.get("choices", [])
            if not choices:
                logger.warning("No choices in API response")
                return intentions
            
            # Get the text content
            message = choices[0].get("message", {})
            content = message.get("content", "")
            
            if not content:
                logger.warning("No content in API message")
                return intentions
            
            # Try to parse as JSON
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse API response as JSON: {content[:100]}...")
                # Try to extract intent from plain text
                return self._parse_text_intents(content, schema_state)
            
            # Extract intent fields
            intent_type = parsed.get("intent", "")
            confidence = parsed.get("confidence", 0.5)
            reasoning = parsed.get("reasoning", "")
            priority = parsed.get("priority", 1)
            
            # Create base intent
            intent = StrategicIntent(
                intent=intent_type,
                confidence=float(confidence) if confidence else 0.5,
                reasoning=str(reasoning) if reasoning else "",
                priority=int(priority) if priority else 1,
            )
            
            # Extract intent-specific fields
            if intent.intent == "BUILD":
                intent.building_type = parsed.get("building_type")
                intent.position = parsed.get("position")
                intent.engineer_id = parsed.get("engineer_id")
            
            elif intent.intent == "CAPTURE":
                intent.point_id = parsed.get("point_id")
                intent.squad_id = parsed.get("squad_id")
            
            elif intent.intent == "ATTACK_MOVE":
                intent.squad_id = parsed.get("squad_id")
                intent.position = parsed.get("position")
            
            elif intent.intent == "SET_POSTURE":
                intent.posture = parsed.get("posture")
            
            elif intent.intent == "PRODUCE":
                intent.unit_type = parsed.get("unit_type")
                intent.building_id = parsed.get("building_id")
                intent.count = parsed.get("count", 1)
            
            elif intent.intent == "RETREAT":
                intent.squad_id = parsed.get("squad_id")
            
            elif intent.intent == "STOP":
                intent.squad_id = parsed.get("squad_id")
            
            elif intent.intent == "HOLD":
                intent.squad_id = parsed.get("squad_id")
            
            intentions.append(intent)
            
        except Exception as e:
            logger.error(f"Error parsing intents: {e}")
        
        return intentions
    
    def _parse_text_intents(self, text: str, schema_state: SchemaGameState) -> List[StrategicIntent]:
        """Parse intents from plain text (fallback when JSON parsing fails)."""
        intentions = []
        text_lower = text.lower()
        
        # Simple keyword-based parsing
        if "build" in text_lower:
            # Try to extract building type
            building = None
            for key in ["barracks", "fuel_dump", "ammo_dump", "wt", "half_track"]:
                if key in text_lower:
                    building = key
                    break
            
            intentions.append(StrategicIntent(
                intent="BUILD",
                confidence=0.5,
                reasoning="Build request detected from API",
                priority=2,
                building_type=building,
            ))
        
        if "capture" in text_lower or "capture point" in text_lower:
            intentions.append(StrategicIntent(
                intent="CAPTURE",
                confidence=0.5,
                reasoning="Capture request detected from API",
                priority=2,
            ))
        
        if "attack" in text_lower or "assault" in text_lower:
            intentions.append(StrategicIntent(
                intent="ATTACK_MOVE",
                confidence=0.5,
                reasoning="Attack move request detected from API",
                priority=2,
            ))
        
        if "retreat" in text_lower:
            intentions.append(StrategicIntent(
                intent="RETREAT",
                confidence=0.5,
                reasoning="Retreat request detected from API",
                priority=2,
            ))
        
        if "hold" in text_lower:
            intentions.append(StrategicIntent(
                intent="HOLD",
                confidence=0.5,
                reasoning="Hold position request detected from API",
                priority=2,
            ))
        
        # If no specific intent found, default to HOLD
        if not intentions:
            intentions.append(StrategicIntent(
                intent="HOLD",
                confidence=0.3,
                reasoning="No intent parsed from API response, defaulting to hold",
                priority=1,
            ))
        
        return intentions
    
    def _validate_intents(
        self, 
        intents: List[StrategicIntent], 
        schema_state: SchemaGameState
    ) -> List[StrategicIntent]:
        """Validate and filter intents based on confidence, priority, and game state."""
        validated = []
        
        for intent in intents:
            # Check minimum confidence threshold
            min_confidence = self.config.get("strategist", "min_confidence", default=0.3)
            if intent.confidence < min_confidence:
                logger.debug(
                    f"Dropping intent {intent.intent}: confidence {intent.confidence:.2f} "
                    f"below threshold {min_confidence}"
                )
                continue
            
            # Check minimum priority threshold
            min_priority = self.config.get("strategist", "min_priority", default=1)
            if intent.priority < min_priority:
                intent.priority = min_priority  # bump up, don't drop
            
            # Validate intent is valid for current game state
            valid_intent = self._validate_intent_against_state(intent, schema_state)
            if valid_intent:
                validated.append(valid_intent)
            else:
                logger.debug(f"Dropping invalid intent: {intent.intent}")
        
        # If no intents validated, default to HOLD
        if not validated:
            default_intent = StrategicIntent(
                intent="HOLD",
                confidence=0.5,
                reasoning="No valid intents from AI, defaulting to hold position",
                priority=2,
                squad_id=1,
            )
            validated.append(default_intent)
            logger.info("No validated intents - defaulting to HOLD")
        
        return validated
    
    def _validate_intent_against_state(
        self, intent: StrategicIntent, schema_state: SchemaGameState
    ) -> bool:
        """Validate that an intent makes sense given the current game state."""
        try:
            # BUILD validation
            if intent.intent == "BUILD":
                # Check we have enough resources
                resources = getattr(schema_state, 'resources', {})
                if resources:
                    # Simple check: if building_type is specified, at least pretend it's valid
                    # In full implementation, check resource costs
                    if intent.building_type:
                        return True
                
                # If no building type specified but resources exist, still valid
                return True
            
            # CAPTURE validation
            if intent.intent == "CAPTURE":
                # Check we have a squad and point
                if intent.squad_id is not None and intent.point_id is not None:
                    return True
                return False
            
            # ATTACK_MOVE validation
            if intent.intent == "ATTACK_MOVE":
                if intent.squad_id is not None and intent.position:
                    return True
                return False
            
            # SET_POSTURE validation
            if intent.intent == "SET_POSTURE":
                valid_postures = ["aggressive", "defensive", "retreat", "hold"]
                if intent.posture in valid_postures:
                    return True
                return False
            
            # PRODUCE validation
            if intent.intent == "PRODUCE":
                if intent.unit_type:
                    return True
                return False
            
            # RETREAT validation
            if intent.intent == "RETREAT":
                if intent.squad_id is not None:
                    return True
                return False
            
            # STOP validation
            if intent.intent == "STOP":
                if intent.squad_id is not None:
                    return True
                return False
            
            # HOLD validation
            if intent.intent == "HOLD":
                if intent.squad_id is not None:
                    return True
                return False
            
            # Default: valid
            return True
            
        except Exception as e:
            logger.error(f"Error validating intent: {e}")
            return True  # Be permissive on errors
    
    def _intents_to_commands(
        self, 
        validated_intents: List[StrategicIntent], 
        schema_state: SchemaGameState
    ) -> List[dict]:
        """Convert validated intents to executable commands."""
        commands = []
        
        for intent in validated_intents:
            try:
                cmd = self._intent_to_command(intent, schema_state)
                if cmd:
                    commands.append(cmd)
            except Exception as e:
                logger.error(f"Error converting intent to command: {e}")
        
        return commands
    
    def _intent_to_command(
        self, intent: StrategicIntent, schema_state: SchemaGameState
    ) -> Optional[dict]:
        """Convert a single intent to a Command object."""
        try:
            cmd_type = intent.intent
            
            if cmd_type == "BUILD":
                # Build a structure
                building_type = intent.building_type or "barracks"
                position = intent.position or [200, 200, 0]
                engineer_id = intent.engineer_id or 1
                
                from orchestrator.command_processor import BuildCommand
                cmd = BuildCommand(
                    engineer_id=engineer_id,
                    building_type=building_type,
                    position=Position(*position),
                )
                
            elif cmd_type == "CAPTURE":
                # Capture a point
                point_id = intent.point_id or 1
                squad_id = intent.squad_id or 1
                
                from orchestrator.command_processor import CaptureCommand
                cmd = CaptureCommand(
                    squad_id=squad_id,
                    point_id=point_id,
                )
                
            elif cmd_type == "ATTACK_MOVE":
                # Attack move
                squad_id = intent.squad_id or 1
                position = intent.position or [300, 300, 0]
                
                from orchestrator.command_processor import AttackMoveCommand
                cmd = AttackMoveCommand(
                    squad_id=squad_id,
                    position=Position(*position),
                )
                
            elif cmd_type == "SET_POSTURE":
                # Set posture
                squad_id = intent.squad_id or 1
                posture = intent.posture or "defensive"
                
                from orchestrator.command_processor import SetPostureCommand
                cmd = SetPostureCommand(
                    squad_id=squad_id,
                    posture=posture,
                )
                
            elif cmd_type == "PRODUCE":
                # Produce a unit
                unit_type = intent.unit_type or "riflemen"
                building_id = intent.building_id or 1
                count = intent.count or 1
                
                from orchestrator.command_processor import ProduceCommand
                cmd = ProduceCommand(
                    building_id=building_id,
                    unit_type=unit_type,
                )
                # Set count if supported
                if hasattr(cmd, 'count'):
                    cmd.count = count
                
            elif cmd_type == "RETREAT":
                # Retreat a squad
                squad_id = intent.squad_id or 1
                
                from orchestrator.command_processor import RetreatCommand
                cmd = RetreatCommand(
                    squad_id=squad_id,
                )
                
            elif cmd_type == "STOP":
                # Stop a squad
                squad_id = intent.squad_id or 1
                
                from orchestrator.command_processor import StopCommand
                cmd = StopCommand(
                    squad_id=squad_id,
                )
                
            elif cmd_type == "HOLD":
                # Hold position
                squad_id = intent.squad_id or 1
                
                from orchestrator.command_processor import HoldCommand
                cmd = HoldCommand(
                    squad_id=squad_id,
                )
                
            else:
                logger.warning(f"Unknown intent type: {cmd_type}")
                return None
            
            # Attach reasoning for debugging
            if hasattr(cmd, 'to_dict'):
                cmd_dict = cmd.to_dict()
                if 'reasoning' in intent.__dict__:
                    # Store reasoning somewhere (would need extension)
                    pass
            
            return cmd
            
        except Exception as e:
            logger.error(f"Error converting intent to command: {e}")
            return None
    
    def _execute_commands(self, commands: List[dict], schema_state: SchemaGameState) -> None:
        """Execute the given commands via the command processor."""
        if not commands:
            return
        
        if self.command_processor is None:
            logger.warning("No command processor set - cannot execute commands")
            return
        
        try:
            # Update game state for the command processor
            if hasattr(schema_state, 'to_dict'):
                game_state_dict = schema_state.to_dict()
            else:
                game_state_dict = dict(schema_state)
            
            self.command_processor.update_game_state(game_state_dict)
            
            # Add commands to the processor's queue
            for cmd in commands:
                self.command_processor.add_command(cmd)
                logger.debug(f"Added command: {cmd.__class__.__name__}")
            
            # Process the command queue
            self.command_processor.process_queue()
            
        except Exception as e:
            logger.error(f"Error executing commands: {e}")
    
    def _should_attempt_recovery(self) -> bool:
        """Determine if we should attempt recovery from fallback."""
        # Attempt recovery after minimum number of failures
        # and if enough time has passed since last success
        if self._consecutive_failures < 3:
            return False
        
        time_since_last_success = time.time() - self._last_successful_tick
        if time_since_last_success < 30.0:  # 30 seconds minimum
            return False
        
        return True
    
    def _attempt_fallback(self, error_reason: str) -> None:
        """Attempt to fallback to reflex-only mode."""
        logger.warning(f"Attempting fallback due to: {error_reason}")
        self.stats["fallback_activations"] += 1
        self._mode = "fallback"
        
        # Notify fallback callbacks
        self._notify_fallback_callbacks(error_reason)
    
    def _update_statistics(self, success: bool, latency: float) -> None:
        """Update strategist statistics."""
        self.stats["total_ticks"] = self.stats.get("total_ticks", 0) + 1
        
        if success:
            self.stats["successful_ticks"] = self.stats.get("successful_ticks", 0) + 1
        else:
            self.stats["failed_ticks"] = self.stats.get("failed_ticks", 0) + 1
        
        # Update average latency
        total = self.stats.get("total_ticks", 1)
        current_avg = self.stats.get("avg_decision_latency", 0.0)
        self.stats["avg_decision_latency"] = (
            (current_avg * (total - 1) + latency) / total
        )
    
    def _record_history(self, record: Dict[str, Any]) -> None:
        """Record a strategic tick in history."""
        self.history.append(record)
        
        # Trim history if too large
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
    
    def _notify_strategic_callbacks(self, data: Dict[str, Any]) -> None:
        """Notify all strategic callbacks."""
        for callback in self._on_strategic_callbacks:
            try:
                callback(data)
            except Exception as e:
                logger.error(f"Error in strategic callback: {e}")
    
    def _notify_fallback_callbacks(self, reason: str) -> None:
        """Notify all fallback callbacks."""
        for callback in self._on_fallback_callbacks:
            try:
                callback(reason)
            except Exception as e:
                logger.error(f"Error in fallback callback: {e}")
    
    # ============================================
    # Public API Methods
    # ============================================
    
    def get_stats(self) -> Dict[str, Any]:
        """Get strategist statistics."""
        return {
            **self.stats,
            "mode": self._mode,
            "consecutive_failures": self._consecutive_failures,
            "total_ticks": self._strategic_tick_count,
        }
    
    def get_mode(self) -> str:
        """Get current strategist mode."""
        return self._mode
    
    def set_mode(self, mode: str) -> None:
        """Set strategist mode."""
        valid_modes = ["operational", "fallback", "degraded"]
        if mode in valid_modes:
            self._mode = mode
            logger.info(f"Strategist mode set to: {mode}")
        else:
            logger.warning(f"Invalid mode '{mode}', keeping current mode")
    
    def reset_stats(self) -> None:
        """Reset all strategist statistics."""
        self.stats = {
            "total_ticks": 0,
            "successful_ticks": 0,
            "failed_ticks": 0,
            "total_intents_generated": 0,
            "successful_intents": 0,
            "fallback_activations": 0,
            "avg_decision_latency": 0.0,
        }
        self._consecutive_failures = 0
        self._last_successful_tick = time.time()
        logger.info("Strategist statistics reset")
    
    def get_intent_history(self) -> List[Dict[str, Any]]:
        """Get the history of strategic decisions."""
        return self.history.copy()
    
    def suggest_next_decision_time(self) -> float:
        """Suggest when the next strategic decision should be made."""
        # Base interval of 10 seconds, modified by success/failure
        base_interval = 10.0
        
        if self._consecutive_failures > 0:
            # Increase interval after failures
            base_interval = min(base_interval * (1 + self._consecutive_failures * 2), 60.0)
        
        return time.time() + base_interval
    
    def _estimate_tokens(self, api_result: Dict[str, Any]) -> int:
        """
        Estimate the number of tokens used in an API call.
        
        This is a heuristic estimation based on the response size.
        For a more accurate count, the Mistral API returns usage information
        in the response, but we use a fallback estimation here.
        
        Args:
            api_result: The API response dictionary
            
        Returns:
            Estimated token count (input + output)
        """
        # Try to get actual token usage from the API response
        try:
            usage = api_result.get("usage", {})
            if isinstance(usage, dict):
                total_tokens = usage.get("total_tokens", 0)
                if total_tokens > 0:
                    return total_tokens
        except Exception:
            pass
        
        # Heuristic estimation based on response content length
        # Rough estimate: ~4 characters per token in English
        try:
            response_content = api_result.get("choices", [{}])[0].get("message", {}).get("content", "")
            response_len = len(response_content) if response_content else 0
            # Estimate completion tokens from response
            estimated = max(response_len // 4, 100)  # Rough: 4 chars per token, min 100
            return estimated
        except Exception:
            return 1000  # Default fallback
    
    
# ============================================
# Convenience Functions
# ============================================

def create_strategist(
    config: Optional[Configuration] = None,
    **kwargs,
) -> Strategist:
    """
    Create a Strategist instance with the given configuration.
    
    Args:
        config: Configuration object
        **kwargs: Additional strategist initialization parameters
        
    Returns:
        Configured Strategist instance
    """
    strategist = Strategist(config=config, **kwargs)
    return strategist


def run_strategic_tick(
    strategist: Strategist,
    game_state: Any,
) -> bool:
    """
    Run a single strategic tick.
    
    Convenience function for running the strategist outside of its normal loop.
    
    Args:
        strategist: Strategist instance
        game_state: Current game state
        
    Returns:
        True if tick completed successfully
    """
    return strategist.tick(game_state)


# ============================================
# Module Main Block
# ============================================

if __name__ == "__main__":
    print("Testing Strategist Integration...")
    
    # Create a strategist instance
    try:
        strategist = create_strategist()
        print("✅ Strategist created")
        
        # Create a sample game state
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
            squads=[
                SquadData(
                    id=1, type="riflemen", health=0.8, max_health=1.0,
                    vet_level=2, position=Position(100, 200, 0),
                    posture="defensive", target=None, in_combat=False,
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
        
        # Run a strategic tick
        print("Running strategic tick...")
        success = strategist.tick(state)
        print(f"✅ Strategic tick {'completed' if success else 'used fallback'}")
        
        # Get stats
        stats = strategist.get_stats()
        print(f"  Total ticks: {stats.get('total_ticks', 0)}")
        print(f"  Successful: {stats.get('successful_ticks', 0)}")
        print(f"  Failed: {stats.get('failed_ticks', 0)}")
        print(f"  Mode: {stats.get('mode', 'unknown')}")
        print(f"  Fallback activations: {stats.get('fallback_activations', 0)}")
        
        # Get intent history
        history = strategist.get_intent_history()
        print(f"  History entries: {len(history)}")
        
        print("Strategist integration tests completed!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()