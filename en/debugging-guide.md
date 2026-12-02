# Debugging Lua Code

> **Phase**: Cross-cutting  
> **Prerequisites**: Chapter 07 — Error Handling  
> **Time Estimate**: 2–3 hours  
> **Lua Versions**: 5.1, 5.3, 5.4, 5.5, LuaJIT

---

## Debugging Strategies

Lua doesn't have a built-in interactive debugger in the standard library (unlike Python or Ruby). Debugging relies on:

1. **print-based debugging** — the most common approach
2. **assert()** — catch problems early
3. **pcall/xpcall** — isolate and capture errors
4. **debug library** — runtime introspection
5. **external tools** — IDE debuggers, profilers

---

## print Debugging

The simplest and most universal approach:

```lua
-- Debug variable values
local function process(data)
  print("DEBUG: data =", data)
  print("DEBUG: type =", type(data))
  local result = transform(data)
  print("DEBUG: result =", result)
  return result
end
```

### Structured Debug Output

```lua
-- Prefix all debug output for easy filtering
local DEBUG = true
local function dbg(...)
  if DEBUG then
    local info = debug.getinfo(2, "n")
    local prefix = info and info.name or "?"
    print("[DEBUG " .. prefix .. "]", ...)
  end
end

-- Usage
local function compute(x)
  dbg("x =", x)
  return x * 2
end
```

### Table Inspection

```lua
-- Pretty-print a table
local function dump(t, indent)
  indent = indent or 0
  if type(t) ~= "table" then
    print(string.rep("  ", indent) .. tostring(t))
    return
  end
  print(string.rep("  ", indent) .. "{")
  for k, v in pairs(t) do
    local key = type(k) == "string" and k or "[" .. tostring(k) .. "]"
    if type(v) == "table" then
      print(string.rep("  ", indent + 1) .. key .. " =")
      dump(v, indent + 2)
    else
      print(string.rep("  ", indent + 1) .. key .. " = " .. tostring(v))
    end
  end
  print(string.rep("  ", indent) .. "}")
end
```

---

## assert() for Early Detection

Use `assert` to catch bugs at the point of origin:

```lua
-- Validate inputs at function boundaries
local function divide(a, b)
  assert(type(a) == "number", "a must be number")
  assert(type(b) == "number", "b must be number")
  assert(b ~= 0, "division by zero")
  return a / b
end
```

### assert vs if-then-error

```lua
-- assert is concise for precondition checks
assert(x ~= nil, "x is required")

-- Equivalent but verbose
if x == nil then
  error("x is required")
end
```

---

## pcall/xpcall for Error Isolation

```lua
-- pcall catches errors without crashing
local ok, result = pcall(function()
  return risky_operation()
end)

if not ok then
  print("Error caught:", result)
end

-- xpcall adds a traceback handler
local ok, msg = xpcall(function()
  error("something went wrong")
end, function(err)
  return debug.traceback("Error: " .. tostring(err), 2)
end)

if not ok then
  print(msg)
end
```

---

## debug Library

The `debug` library provides runtime introspection:

### debug.getinfo

```lua
-- Get information about a function
local function my_func() end
local info = debug.getinfo(my_func)
print("Name:", info.name)
print("Source:", info.source)
print("Line defined:", info.linedefined)
print("Params:", info.nparams)
```

### debug.getlocal / debug.setlocal

```lua
-- Inspect local variables in a stack frame
local function inspect_locals(level)
  local i = 1
  while true do
    local name, value = debug.getlocal(level, i)
    if not name then break end
    print(name, "=", value)
    i = i + 1
  end
end
```

### debug.traceback

```lua
-- Get a stack trace at any point
local function deep()
  return debug.traceback("stack trace", 2)
end

local function mid() return deep() end
print(mid())
```

### debug.sethook for Call Tracing

```lua
-- Trace all function calls
local call_count = 0
debug.sethook(function(event)
  if event == "call" then
    call_count = call_count + 1
    local info = debug.getinfo(2, "n")
    print(string.format("Call #%d: %s", call_count, info.name or "?"))
  end
end, "call")

-- Run code
some_function()

debug.sethook()  -- Remove hook
print("Total calls:", call_count)
```

---

## Common Debugging Patterns

### 1. Debug Wrapper

> **Lua 5.2 note**: table.pack and table.unpack arrived in Lua 5.2. On Lua 5.1 the global unpack() does the same job, and pack can be backported by recording the argument count in a .n field, as below.

```lua
-- table.pack/table.unpack are 5.2+; on 5.1 the global unpack() does the
-- same job, and pack records the argument count in a .n field.
local pack = table.pack or function(...)
  local packed = { ... }
  packed.n = select("#", ...)
  return packed
end
local unpack_values = table.unpack or unpack

-- Wrap a function to add debug output
local function debug_wrap(fn, name)
  return function(...)
    print("CALL:", name, ...)
    local results = pack(fn(...))
    print("RETURN:", name, unpack_values(results, 1, results.n))
    return unpack_values(results, 1, results.n)
  end
end

local safe_div = debug_wrap(function(a, b)
  return a / b
end, "div")

safe_div(10, 2)  -- Prints call and return
safe_div(10, 0)  -- Prints error
```

### 2. Conditional Breakpoint

```lua
-- Stop at a specific condition
local function find_bug(data)
  for i, v in ipairs(data) do
    if v < 0 then
      print("BREAKPOINT: negative value at index", i, "=", v)
      print(debug.traceback())
      -- Inspect state here
    end
  end
end
```

### 3. Memory Monitoring

```lua
-- Track memory usage
local function mem_report(label)
  collectgarbage("collect")
  local kb = collectgarbage("count")
  print(string.format("[MEM] %s: %.1f KB", label, kb))
end

mem_report("before")
-- ... code ...
mem_report("after")
```

---

## IDE Debugging

### ZeroBrane Studio

- Set breakpoints in Lua code
- Step through execution
- Inspect variables in real time
- Supports local and remote debugging

### VS Code + Lua Extension

- `lua` extension by sumneko
- IntelliSense, debugging, linting
- Supports multiple Lua versions

---

## Profiling

### Built-in Profiling

```lua
-- Simple timing
local start = os.clock()
-- ... code ...
print(string.format("Elapsed: %.6f s", os.clock() - start))
```

### External Profilers

- **luaprofile**: Function-level profiling
- **luatrace**: Trace-based profiling
- **perf + FlameGraph**: System-level profiling

---

## Advanced Debugging Techniques

### Conditional Breakpoints

Use `debug.sethook` to set conditional breakpoints:

```lua
local function debug_hook(event, line)
  if event == "line" and line == 42 then  -- Break at line 42
    print("Breakpoint hit at line " .. line)
    -- Inspect variables
    local i = 1
    while true do
      local name, value = debug.getlocal(2, i)
      if not name then break end
      print("  " .. name .. " = " .. tostring(value))
      i = i + 1
    end
  end
end

debug.sethook(debug_hook, "line")
```

### Watch Variables

Monitor variable changes during execution:

```lua
local function create_watcher(name, get_value)
  local last_value = nil
  return function()
    local current = get_value()
    if current ~= last_value then
      print(string.format("[WATCH] %s changed: %s -> %s", 
        name, tostring(last_value), tostring(current)))
      last_value = current
    end
  end
end

-- Usage
local x = 0
local watcher = create_watcher("x", function() return x end)

x = 10
watcher()  -- Prints: [WATCH] x changed: nil -> 10

x = 20
watcher()  -- Prints: [WATCH] x changed: 10 -> 20
```

### Stack Trace Formatting

```lua
local function format_traceback(level)
  local trace = {}
  local level = level or 2
  
  while true do
    local info = debug.getinfo(level, "nSl")
    if not info then break end
    
    local source = info.source or "?"
    local linedefined = info.linedefined or "?"
    local what = info.what or "?"
    local name = info.name or "<anonymous>"
    
    trace[#trace + 1] = string.format("%s:%d in function '%s'", 
      source, linedefined, name)
    
    level = level + 1
  end
  
  return table.concat(trace, "\n")
end
```

### Memory Leak Detection

Track object creation and destruction:

```lua
local object_count = 0

local function create_object()
  object_count = object_count + 1
  local obj = {id = object_count}
  
  setmetatable(obj, {
    __gc = function(self)
      print("[GC] Object " .. self.id .. " collected")
    end,
  })
  
  return obj
end

-- Monitor
print("Active objects: " .. object_count)
collectgarbage()
print("After GC: " .. object_count)
```

---

## Debugging Patterns

### Guard Pattern

```lua
local function guard(condition, message)
  if not condition then
    error(message or "assertion failed", 2)
  end
end

-- Usage
local function process(data)
  guard(type(data) == "table", "data must be a table")
  guard(#data > 0, "data must not be empty")
  -- Process data...
end
```

### Debug Output Levels

```lua
local DEBUG_LEVEL = 1  -- 0=off, 1=basic, 2=detailed, 3=verbose

local function debug_print(level, ...)
  if level <= DEBUG_LEVEL then
    print(string.format("[DEBUG %d]", level), ...)
  end
end

-- Usage
debug_print(1, "Starting process")
debug_print(2, "Input data:", data)
debug_print(3, "Internal state:", state)
```

### Error Context Collector

```lua
local function with_context(fn, context)
  local ok, result = pcall(fn)
  if not ok then
    local info = debug.getinfo(2, "nSl")
    return nil, string.format("[%s] %s (at %s:%d)", 
      context, result, info.source, info.currentline)
  end
  return result
end

-- Usage
local result, err = with_context(function()
  return risky_operation()
end, "database.query")
```

---

## Tools and IDEs

### ZeroBrane Studio

- Full Lua IDE with debugger
- Set breakpoints, step through code
- Inspect variables and call stack
- Supports LuaJIT

### VS Code with Lua Extension

- Syntax highlighting and autocompletion
- Debug support via `lua-debug` extension
- Integrated terminal for running scripts

### Command-Line Debugging

```bash
# Run with debug hooks
lua5.4 -e "debug.sethook(function(e,l) print(e,l) end, 'call')" script.lua

# Check syntax
luac5.4 -p script.lua
```

---

## Case Study: A Bug Report That Only Says "It Grows"

The report reads: memory climbs until the process is restarted, nobody can
reproduce it locally, and the service is otherwise correct. Reading the code
turns up nothing, because the two candidate implementations return identical
values — one cache simply never forgets what it stored, and nothing in the
output reveals that. `examples/advanced/28-debug-forensics.lua` works the
report, and every probe in it is checked against a known-good case first.

### The Report

Four questions have to be answered before anything is "fixed": is the growth
retention or churn, is it worth flagging at all, which call path writes the
entries, and is the suspected hot function actually hot. Each question has a
probe, and each probe is worthless until you have seen it fire.

### Three Probes, Each Validated

**Heap sampling separates retention from churn.** Sample the heap after every
batch *with* a collection in between, so garbage is not mistaken for retained
data:

```lua
collectgarbage("collect")
local base = collectgarbage("count")
for batch = 1, batches do
  load_batch(batch)
  collectgarbage("collect")           -- collect garbage, keep reachable data
  samples[#samples + 1] = collectgarbage("count")
end
```

The signal is the *rate*, not "the heap never moves". A bounded cache still
creeps a few hundredths of a KB per batch because short keys are interned, so
a test that demands exactly zero growth fails on correct code.

**A detector has to be shown to fire — and to stay quiet.** With a 100 KB
budget, the planted leak is reported and the clean cache is not. A threshold
that has never been observed crossing is decoration.

**A traceback has to be captured at the write site.** Capturing it through an
extra `trace()` call adds a frame, and the level needed to reach the caller
then differs per runtime — on LuaJIT the result was a bare C frame. Captured
inside the store function at level 2, all three runtimes name the caller:

```
stack traceback:
        .../28-debug-forensics.lua:11: in local 'load_one_record'
        .../28-debug-forensics.lua:15: in main chunk
```

### Measured Results

```
leaky cache   2000 entries after 4 batches: +312.0 KB   (76.3 KB per batch)
bounded cache  100 entries after 4 batches:  +12.9 KB   (0.02 KB per batch)
detector       flags the leak, silent on the bounded cache
traceback      names the writer + carries file:line on 5.4, 5.1, LuaJIT
call counting  short run exact on all three; on a 200-iteration hot loop
               LuaJIT reported 88 of 200 calls while the cold path
               stayed exact at 200/200
```

All 12 checks pass on Lua 5.4, 5.1 and LuaJIT. Absolute KB is machine- and
runtime-dependent (the same workload retained 312 KB on 5.4 and 382 KB on
LuaJIT); the ordering and the rate difference are the portable claims.

### What This Changes

- Measure the growth *rate* per unit of work, not the absolute total, and not
  "any growth at all". Only the rate distinguishes a leak from normal churn.
- Validate the instrument before trusting its reading. The call counter was
  compared against a manual tally; that comparison is what revealed that a
  hot loop under-counts under LuaJIT while an unoptimised path stays exact.
- Capture diagnostics at the site of the symptom. An extra layer of
  indirection in a traceback changes which frame level 2 reaches, and that is
  a measurement artefact, not a property of the code under investigation.
- Report runtime-dependent findings as measurements instead of asserting
  them. "88 of 200 on LuaJIT" is a result; "call hooks count every call" is a
  claim that would have turned into a false CI failure.

---

## Exercises

### Beginner (30–60 min)

1. **Debug Output**: Write a function that prints variable values with type information and line numbers. Test it with different data types.

2. **Assert Patterns**: Create validation functions that use `assert` to catch common errors (nil values, wrong types, out-of-range numbers).

### Intermediate (1–2 hours)

3. **Error Wrapper**: Build a function that wraps another function with structured error output, including function name and arguments.

4. **Debug Hook**: Use `debug.sethook` to count function calls in a piece of code and report the total.

### Advanced (2–4 hours)

5. **Custom Debug Tool**: Create a mini debugging tool that can set breakpoints (using `debug.sethook`), inspect variables, and step through code.

6. **Performance Profiler**: Build a simple profiler that tracks function call counts and execution times using `debug.getinfo` and `os.clock`.

---

## Key Takeaways

- **print debugging** is the most common approach in Lua
- **assert** catches bugs at the point of origin
- **pcall/xpcall** isolates errors without crashing
- **debug library** provides introspection but adds overhead
- **Use structured debug output** (prefixed, filtered) for complex programs
- **IDE debuggers** (ZeroBrane, VS Code) provide breakpoints and step-through
- **Profile before optimizing** — measure first, then optimize


---

## Example Code

Runnable examples for this chapter:
- `examples/advanced/06-debug-library.lua` — debug.getinfo/getlocal/sethook
- `examples/advanced/19-debug-helpers.lua` — Introspection and logging helpers
- `examples/advanced/28-debug-forensics.lua` — Diagnosing a growth defect by measurement: heap sampling that separates retention from churn, a threshold detector validated against ground truth, a write-site traceback, and call counting with its own instrument check
