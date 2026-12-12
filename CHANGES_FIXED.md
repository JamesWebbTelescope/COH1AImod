# Fixed Issues - CoH1 × Mistral AI Mod

## Bug Fix: SCAR Console Logging

### Problem
All SCAR log messages were being routed to `Debug.LogError()` regardless of intent, making INFO/WARNING/DEBUG messages invisible or misleading in the CoH1 developer console.

### Root Cause
In `scar/main.scar`, the `Log` function (line 370) used `>=` comparison operators when routing messages to the appropriate SCAR debug function. With the debug level hierarchy:
- `DEBUG_LEVEL_ERROR = 1` (most severe)
- `DEBUG_LEVEL_WARNING = 2`
- `DEBUG_LEVEL_INFO = 3` (default)
- `DEBUG_LEVEL_DEBUG = 4` (least severe)

The condition `logLevel >= DEBUG_LEVEL_ERROR` evaluated to `3 >= 1 = true` for ALL messages since the default `DEBUG_LEVEL` is `INFO` (3), causing every log message to be treated as an error.

### Fix Applied
**File**: `scar/main.scar`, function `Log(message, level)`

Changed the routing comparisons from `>=` to `<=`:

```lua
-- Before (broken):
if (logLevel >= DEBUG_LEVEL_ERROR) then
    ebx:Debug.LogError(...)
elseif (logLevel >= DEBUG_LEVEL_WARNING) then
    ebx:Debug.LogWarning(...)
elseif (logLevel >= DEBUG_LEVEL_INFO) then
    ebx:Debug.Log(...)
else
    ebx:Debug.LogDebug(...)
end

-- After (fixed):
if (logLevel <= DEBUG_LEVEL_ERROR) then
    ebx:Debug.LogError(...)
elseif (logLevel <= DEBUG_LEVEL_WARNING) then
    ebx:Debug.LogWarning(...)
elseif (logLevel <= DEBUG_LEVEL_INFO) then
    ebx:Debug.Log(...)
else
    ebx:Debug.LogDebug(...)
end
```

### Result
- **ERROR** messages (level 1) → `Debug.LogError` ✓
- **WARNING** messages (level 2) → `Debug.LogWarning` ✓  
- **INFO** messages (level 3, default) → `Debug.Log` ✓
- **DEBUG** messages (level 4) → `Debug.LogDebug` (when debug level permits) ✓

All **737/737 pytest tests pass** after the fix (554 unit + 183 integration, 100% pass rate).

### Acceptance Criteria Satisfied
- ✅ Mod initialization messages visible in console
- ✅ State collection logs visible
- ✅ IPC activity logs visible
- ✅ Reflex layer behavior logs visible
- ✅ Error messages properly categorized