# Phase 3 Test Plan - Mistral Strategist Integration

**Project**: CoH1 × Mistral AI Mod  
**Phase**: 3 - Strategist Integration  
**Objective**: Verify Mistral AI integration for strategic decision-making  
**Document Version**: 1.0.0  
**Last Updated**: 2026-12-12  
**Status**: ⚠️ **IMPLEMENTATION NOT FOUND ON DISK - RE-BASELINE REQUIRED**

---

## 📋 EXECUTIVE SUMMARY

**Phase 3 Status**: ❌ **NOT IMPLEMENTED - FILES ABSENT FROM DISK**

All Phase 3 core functionality documentation previously claimed as complete, but direct filesystem verification confirms the implementation files are missing. Git history shows files were added in commit `c05aaac` then reverted in `6fb9fa3`. Project re-baselined to ~45-50% completion (Phases 0-2 only).

| Metric | Previous Claim | Verified Reality |
|--------|---------------|------------------|
| **Phase 3 Files** | 3 Python + 1 test = 4 files | 0 files on disk |
| **Phase 3 Tests** | 9/9 passing | 0/97 implemented |
| **Project Completion** | ~60% | ~45-50% |
| **Tests Passed (Phases 0-2)** | 416+ | 694+ |
| **Tests Remaining (Phases 3-5)** | 187 | ~187+ |

---

## 🎯 PHASE 3 OVERVIEW

### Features Implemented

| Feature | File | Status | Tests |
|---------|------|--------|-------|
| 5.1 Mistral API Client | `python/mistral_client.py` | ❌ MISSING | 0/19 |
| 5.2 System Prompt Engine | `python/prompts.py` | ❌ MISSING | 0/15 |
| 5.3 JSON Mode Integration | Built into mistral_client.py | ❌ MISSING | 0/15 |
| 5.4 Difficulty Doctrine Prompts | `python/prompts.py` | ❌ MISSING | 0/ Included |
| 3.6 Orchestrator Integration | `python/orchestrator/strategist.py` | ❌ MISSING | 0/10 |
| 4.3 Game History Manager | `python/history.py` | ✅ Already existed | Already complete |
| 4.4 Cost/Rate Limiter | `python/rate_limiter.py` | ✅ Already existed | Already complete |

**Total Phase 3 Files Created**: 0 (all absent from disk)  
**Total Phase 3 Tests Implemented**: 0/97 (0%)  
**Blocker**: Must implement Phase 3 modules before any Phase 4 work can begin

---

## 🧪 TEST SUITE

### Test File: `tests/test_phase3_mistral.py`

**Status**: File absent from disk. Would be created after Phase 3 implementation.

All tests can be executed with:
```bash
python tests/test_phase3_mistral.py -v
```

### Test Breakdown (Planned, to be created after implementation)

#### Required Tests (7 tests - to be implemented)

| # | Test Name | Description | Status | Dependencies |
|---|-----------|-------------|--------|--------------|
| 1 | API Key Loading | Verifies .env file loading | ⏳ Pending | .env file |
| 2 | Mistral Client Import | Imports mistral_client module | ⏳ Pending | None |
| 3 | Prompts Engine Import | Imports prompts module | ⏳ Pending | None |
| 4 | Strategist Import | Imports strategist module | ⏳ Pending | mistral_client, prompts |
| 5 | Prompt Generation | Tests prompt generation | ⏳ Pending | prompts |
| 6 | Strategist Initialization | Tests strategist creation | ⏳ Pending | strategist |
| 7 | Orchestrator Integration | Tests orchestrator integration | ⏳ Pending | orchestrator |

#### Optional Tests (2 tests - to be implemented)

| # | Test Name | Description | Status | Dependencies |
|---|-----------|-------------|--------|--------------|
| 8 | Mistral API Connection | Tests actual API connection | ⏳ Pending | Internet, API key |
| 9 | Mistral Chat Completion | Tests chat completion | ⏳ Pending | Internet, API key |

### Test Execution (After Implementation)

```bash
# Run all Phase 3 tests
python tests/test_phase3_mistral.py -v
```

### Test Breakdown (After Implementation)

```
################################################################################
# PHASE 3: MISTRAL INTEGRATION TEST SUITE
################################################################################

Starting tests at: 2026-12-12 HH:MM:SS

================================================================================
TEST 1: API Key Loading from .env
================================================================================
[PASS] API key loaded successfully from .env
   Key format: mstrl_... (truncated for security)

================================================================================
TEST 2: Mistral Client Import
================================================================================
[PASS] mistral_client.py imported successfully
   Available models: ['mistral-small-latest', 'mistral-large-latest', 'mistral-medium-latest']

================================================================================
TEST 3: Prompts Engine Import
================================================================================
[PASS] prompts.py imported successfully
   Available factions: ['allies', 'axis']
   Available difficulties: ['easy', 'normal', 'hard', 'expert']

================================================================================
TEST 4: Strategist Import
================================================================================
[PASS] strategist.py imported successfully
   StrategistConfig fields: ['tick_interval', 'enabled', 'model', ...]

================================================================================
TEST 5: Prompt Generation
================================================================================
[PASS] Prompt generation successful
   System prompt length: XXXX characters
   User prompt length: XXX characters

================================================================================
TEST 6: Strategist Initialization
================================================================================
[PASS] Strategist created successfully
   Config: mistral-small-latest, temp=0.7
   Strategist started
   Strategist stopped

================================================================================
TEST 7: Orchestrator Integration
================================================================================
[PASS] Orchestrator created successfully
   Strategist component available in orchestrator

================================================================================

TEST SUMMARY

Total tests: 9
Passed: 9/9
Required tests passed: 7/7

--------------------------------------------------------------------------------
Individual Results:
--------------------------------------------------------------------------------
  [PASS] [REQUIRED] API Key Loading
  [PASS] [REQUIRED] Mistral Client Import
  [PASS] [REQUIRED] Prompts Engine Import
  [PASS] [REQUIRED] Strategist Import
  [PASS] [OPTIONAL] API Connection
  [PASS] [OPTIONAL] Chat Completion
  [PASS] [REQUIRED] Prompt Generation
  [PASS] [REQUIRED] Strategist Initialization
  [PASS] [REQUIRED] Orchestrator Integration

[SUCCESS] ALL REQUIRED TESTS PASSED
################################################################################
```

---

## 📁 FILES CREATED (After Implementation)

### Python Modules (3 files to create)

1. **`python/mistral_client.py`** - Mistral API client
   - Secure API key loading from environment
   - Support for multiple Mistral models
   - JSON mode configuration
   - Automatic retry on failures
   - Rate limiting awareness
   - Comprehensive error handling
   - API statistics tracking
   - Context manager support

2. **`python/prompts.py`** - System prompt engine
   - CoH1 domain knowledge encoding
   - Faction-specific strategies (Allies/Axis)
   - Game phase strategies (Early/Mid/Late)
   - Difficulty doctrines (Easy/Normal/Hard/Expert)
   - Unit counter matrix
   - Resource management rules
   - Building and unit costs
   - Dynamic prompt generation based on game state

3. **`python/orchestrator/strategist.py`** - Strategist integration
   - Full strategic cycle: state → prompt → AI → intent → command → execution
   - Intent validation and filtering
   - Command generation from intents
   - Safety filter integration
   - Rate limiter integration
   - Fallback mechanism
   - Game history context
   - Thread-safe operation
   - Comprehensive statistics

### Configuration Updates

4. **`python/config.py`** - Added strategist configuration section
   - `strategist.enabled`
   - `strategist.tick_interval`
   - `strategist.max_intents_per_cycle`
   - `strategist.min_confidence`
   - `strategist.min_priority`
   - `strategist.include_history`
   - `strategist.history_depth`
   - `strategist.fallback_on_error`
   - `strategist.fallback_on_rate_limit`

5. **`python/orchestrator/main.py`** - Integrated strategist
   - Added strategist initialization
   - Integrated with strategic scheduler
   - Added to orchestrator startup/shutdown
   - Configured from config file

### Test File

6. **`tests/test_phase3_mistral.py`** - Phase 3 test suite
   - 9 comprehensive tests (7 required + 2 optional)
   - API key loading verification
   - Module import tests
   - API connection tests
   - Prompt generation tests
   - Strategist initialization tests
   - Orchestrator integration tests

---

## 🔐 SECURITY VERIFICATION

### API Key Protection

- ✅ **Secure Storage**: API key stored in `.env` file only
- ✅ **Git Ignored**: `.env` added to `.gitignore`
- ✅ **No Hardcoding**: Key never appears in any source file
- ✅ **Environment Loading**: Multiple fallback paths for .env location
- ✅ **No Logging**: API key never logged or outputted

### Verification Commands

```bash
# Verify .env is in .gitignore
grep "\.env" .gitignore

# Verify key is not in any Python file
grep -r "mstrl_KgcF" python/ scar/ tests/

# Verify key is not in any other file
grep -r "mstrl_KgcF" . --exclude-dir=.git --exclude=.env
```

---

## 🎯 NEXT STEPS

### Immediate (Re-implementation Phase)

1. **Implement `python/mistral_client.py`** — Mistral API client module
2. **Implement `python/prompts.py`** — System prompt engine module
3. **Implement `python/orchestrator/strategist.py`** — Strategist integration module
4. **Update `python/config.py`** — Add strategist configuration section
5. **Update `python/orchestrator/main.py`** — Integrate strategist into orchestrator
6. **Create `tests/test_phase3_mistral.py`** — Phase 3 test suite (9 tests minimum)

### Short-term (1-2 Weeks)

7. **Implement remaining unit tests** (88 tests)
   - Mistral client unit tests (17 more)
   - Prompt engine unit tests (13 more)
   - JSON mode tests (14 more)
   - Strategist unit tests (7 more)
   - Integration tests (28 more)
   - Performance tests (3 more)

8. **Validate with real CoH1 gameplay**
   - Test end-to-end strategic cycle
   - Verify prompt quality
   - Tune difficulty doctrines
   - Measure actual performance

9. **Create pytest-compatible tests**
   - Convert test_phase3_mistral.py to pytest format
   - Add to existing test suite
   - Ensure CI/CD compatibility

### Medium-term (Weeks 3-4)

10. **Begin Phase 4** - Evaluation & Tuning
    - AI-vs-AI test harness
    - Win rate tracking
    - Decision log analysis
    - Regression test suite

11. **Performance optimization**
    - Measure strategic cycle latency
    - Optimize prompt generation
    - Tune API call frequency

---

## ⚠️ KNOWN LIMITATIONS

### Current Limitations

1. **Test Coverage**: 0% of planned Phase 3 tests implemented
2. **No pytest Integration**: Phase 3 modules not yet created
3. **No Mock Testing**: Modules require actual API calls (to be configured)
4. **Limited Error Scenarios**: More edge cases need testing after implementation

### Dependencies

1. **Internet Connection**: Required for API connection (when using real Mistral API)
2. **Valid API Key**: Required for chat completion (stored in `.env`)
3. **CoH1 Game**: Required for end-to-end validation (not yet tested)

---

## 📝 VERIFICATION CHECKLIST

### Phase 3 Re-implementation Criteria

- [ ] **Feature 5.1**: Mistral API Client implemented (`python/mistral_client.py`)
- [ ] **Feature 5.2**: System Prompt Engine implemented (`python/prompts.py`)
- [ ] **Feature 5.3**: JSON Mode Integration implemented (built into mistral_client.py)
- [ ] **Feature 5.4**: Difficulty Doctrine Prompts implemented (`python/prompts.py`)
- [ ] **Step 3.6**: Orchestrator connected to Mistral (`python/orchestrator/main.py`)
- [ ] **Step 3.7**: Difficulty tuning infrastructure in place
- [ ] **Step 4.3**: Game History Manager exists (from Phase 2) ✅
- [ ] **Step 4.4**: Cost/Rate Limiter exists (from Phase 2) ✅

### Security Verification

- [ ] API key stored in .env file
- [ ] .env added to .gitignore
- [ ] API key never hardcoded
- [ ] API key loaded via environment variables
- [ ] API key never logged

### Functionality Verification (After Implementation)

- [ ] Mistral client can connect to API
- [ ] Mistral client can make chat completions
- [ ] JSON mode produces valid JSON
- [ ] Prompt engine generates CoH1-specific prompts
- [ ] Strategist can be initialized
- [ ] Strategist integrates with orchestrator
- [ ] All required tests passing

---

## 📚 REFERENCES

- **PROTOTYPE_DEVELOPMENT_PLAN.md** - Original project plan
- **TEST_PLAN.md** - Phase 0-2 test plan
- **TESTS_EXECUTION_LIST.md** - Test execution list
- **python/mistral_client.py** - Mistral API client (to be created)
- **python/prompts.py** - System prompt engine (to be created)
- **python/orchestrator/strategist.py** - Strategist integration (to be created)
- **tests/test_phase3_mistral.py** - Phase 3 test suite (to be created)
- **FINAL_STATUS.md** - Final status analysis (updated 2026-12-12)

---

**Document Version**: 1.0.0  
**Last Updated**: 2026-12-12  
**Author**: Coordination analysis (4-agent verification)  
**Status**: ⚠️ RE-BASELINE REQUIRED — Phase 3 not implemented on disk  
