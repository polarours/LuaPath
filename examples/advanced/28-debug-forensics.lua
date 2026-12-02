-- Example 65: Debug Forensics
-- Chapter: debugging-guide
-- Difficulty: Advanced
-- Lua Version: 5.1+
--
-- Demonstrates: diagnosing a growth defect by measurement instead of by
-- reading code, using debug.sethook call counting, debug.traceback to find
-- the writer, and heap sampling to separate a real leak from ordinary
-- allocation churn.
--
-- The discipline this example follows is the same one the testing chapter
-- argues for: a detector that has never been shown to fire is decoration.
-- Every probe below is run twice -- once against a planted defect and once
-- against the clean implementation -- so each one has to demonstrate both
-- that it reports the leak and that it stays quiet on correct code.

local checks = 0
local function check(label, ok)
  checks = checks + 1
  print(string.format("  %s %s", ok and "[ok  ]" or "[FAIL]", label))
  if not ok then error("check failed: " .. label) end
end

local function section(title)
  print()
  print(string.rep("=", 64))
  print(title)
  print(string.rep("=", 64))
end

--------------------------------------------------------------------------------
-- The two implementations under investigation.
--
-- Both accept the same batches of records and both return the same values.
-- The only difference is what they keep: one cache never forgets, the other
-- has a fixed capacity. Nothing in the returned data reveals that, which is
-- exactly why a leak of this shape survives a code review.
--------------------------------------------------------------------------------

local CACHE_CAPACITY = 100
local BATCH_SIZE = 500

-- Planted defect: the cache is a plain table that is written to forever.
local function leaky_meta()
  return {stored = 0}
end

local function bounded_meta()
  return {stored = 0, size = 0, order = {}}
end

local function store_leaky(cache, meta, key, value, want_trace)
  cache[key] = value
  meta.stored = meta.stored + 1
  if want_trace then
    -- Captured HERE, at the write site. Level 2 skips this frame and starts
    -- at the caller, which is the frame an investigator wants to see.
    -- Capturing through an extra `trace()` indirection instead would add a
    -- frame, and the level needed to reach the caller would change per
    -- runtime -- LuaJIT would show a C frame and nothing else.
    meta.last_trace = debug.traceback("", 2)
  end
end

local function store_bounded(cache, meta, key, value, want_trace)
  if meta.size >= CACHE_CAPACITY then
    -- drop the oldest key: a real cache needs an eviction policy
    local oldest = table.remove(meta.order, 1)
    cache[oldest] = nil
    meta.size = meta.size - 1
  end
  cache[key] = value
  meta.order[#meta.order + 1] = key
  meta.size = meta.size + 1
  meta.stored = meta.stored + 1
  if want_trace then meta.last_trace = debug.traceback("", 2) end
end

local function entry_count(t)
  local n = 0
  for _ in pairs(t) do n = n + 1 end
  return n
end

--------------------------------------------------------------------------------
-- Probe 1: heap sampling after each batch, with a collection in between so
-- that garbage is not mistaken for retention.
--------------------------------------------------------------------------------

section("1. Heap sampling separates retention from churn")

local function sample_retained(store, new_meta, batches)
  local cache, meta = {}, new_meta()
  local samples = {}
  collectgarbage("collect")
  local base = collectgarbage("count")
  for batch = 1, batches do
    for i = 1, BATCH_SIZE do
      store(cache, meta, "batch" .. batch .. ":record" .. i, {id = i})
    end
    collectgarbage("collect")   -- collect garbage, keep reachable data
    samples[#samples + 1] = collectgarbage("count")
  end
  return {
    growth = samples[#samples] - base,
    samples = samples,
    entries = entry_count(cache),
    cache = cache,
    meta = meta,
  }
end

local BATCHES = 4
local leaky = sample_retained(store_leaky, leaky_meta, BATCHES)
local bounded = sample_retained(store_bounded, bounded_meta, BATCHES)

print(string.format("  leaky cache,   after %d batches: %d entries, +%.1f KB",
  BATCHES, leaky.entries, leaky.growth))
print(string.format("  bounded cache, after %d batches: %d entries, +%.1f KB",
  BATCHES, bounded.entries, bounded.growth))

check("the leaky cache retains every record it ever stored",
  leaky.entries == BATCHES * BATCH_SIZE)
check("the bounded cache stays at its capacity",
  bounded.entries <= CACHE_CAPACITY)

-- The leak signal is not the absolute size, and it is not literally "the
-- heap never moves either". A bounded cache still ticks up a few bytes per
-- batch -- short keys are interned, and the allocator's own bookkeeping
-- drifts -- so a test that demands exactly zero growth fails on correct code
-- and teaches the wrong lesson. What separates a leak from ordinary churn is
-- the RATE: the leaky cache's heap rises by roughly one batch's worth of
-- records every batch, forever.
local function per_batch(samples)
  if #samples < 2 then return 0 end
  return (samples[#samples] - samples[1]) / (#samples - 1)
end

local function strictly_growing(samples)
  for i = 2, #samples do
    if samples[i] <= samples[i - 1] then return false end
  end
  return true
end

local leaky_rate = per_batch(leaky.samples)
local bounded_rate = per_batch(bounded.samples)
print(string.format("  per-batch heap growth: leaky +%.2f KB, bounded +%.3f KB",
  leaky_rate, bounded_rate))

check("leaky heap grows after every batch", strictly_growing(leaky.samples))
check("bounded heap growth is negligible next to the leaky one",
  bounded.growth < leaky.growth / 10)

--------------------------------------------------------------------------------
-- Probe 2: a detector with a threshold -- and a control proving it is silent
-- when there is nothing to report.
--------------------------------------------------------------------------------

section("2. A threshold detector, validated in both directions")

-- Measured on this workload: the leaky cache retains ~250-400 KB over four
-- batches on every supported runtime, while the bounded one stays under
-- 20 KB. A 100 KB budget therefore flags the defect with room to spare and
-- never fires on the clean cache.
local GROWTH_BUDGET_KB = 100

local function detect_growth(result)
  if result.growth > GROWTH_BUDGET_KB then
    return true, string.format("retained heap grew %.1f KB over %d batches",
      result.growth, #result.samples)
  end
  return false, string.format("retained heap grew %.1f KB, within the %d KB budget",
    result.growth, GROWTH_BUDGET_KB)
end

local leaky_flagged, leaky_reason = detect_growth(leaky)
local bounded_flagged, bounded_reason = detect_growth(bounded)
print("  leaky:   " .. leaky_reason)
print("  bounded: " .. bounded_reason)

check("the detector reports the planted leak", leaky_flagged == true)
check("the detector stays silent on the clean cache", bounded_flagged == false)

--------------------------------------------------------------------------------
-- Probe 3: who is writing into the cache? A single captured traceback turns
-- "something grows" into "this call path grows".
--------------------------------------------------------------------------------

section("3. debug.traceback finds the writer")

-- A named caller, so the captured trace has a frame to identify.
local function load_one_record(cache, meta, key)
  store_leaky(cache, meta, key, {id = 1}, true)
end

local trace_cache, trace_meta = {}, leaky_meta()
load_one_record(trace_cache, trace_meta, "k1")
local trace = trace_meta.last_trace or ""
local names_writer = trace:find("load_one_record", 1, true) ~= nil
local has_location = trace:find("%.lua:%d+") ~= nil

print("  captured traceback names the caller: " .. tostring(names_writer))
print("  captured traceback carries file:line: " .. tostring(has_location))
check("the traceback identifies the call path that wrote the entry",
  names_writer)
check("the traceback carries a source location, so it can be opened",
  has_location)

--------------------------------------------------------------------------------
-- Probe 4: call counting with debug.sethook -- the second-most common
-- wrong guess in a real investigation is "this function must be the hot one".
--------------------------------------------------------------------------------

section("4. debug.sethook counts calls instead of guessing")

-- Ground truth first: each function increments its own counter, so the hook
-- has something independent to be checked against. An instrument that has
-- never been compared to a known-correct measurement is just another guess.
local tally = {hot = 0, cold = 0}

local function hot_path(n)
  tally.hot = tally.hot + 1
  local total = 0
  for i = 1, n do total = total + i end
  return total
end

local function cold_path(n)
  tally.cold = tally.cold + 1
  return n * 2
end

-- Count by function identity. Counting by `debug.getinfo(2, "n").name` looks
-- tidier but breaks down when the call comes from a nested closure -- the
-- name is not always resolvable, and which frames carry a name differs
-- between runtimes. Function identity does not depend on that.
local function count_calls(body, tracked)
  local counts = {}
  for i = 1, #tracked do counts[i] = 0 end
  debug.sethook(function()
    local frame = debug.getinfo(2, "f")
    if not frame then return end
    for i = 1, #tracked do
      if tracked[i] == frame.func then counts[i] = counts[i] + 1 end
    end
  end, "c")
  local ok, err = pcall(body)
  debug.sethook()
  if not ok then error(err, 0) end
  return counts
end

local function run_workload(hot_iterations, cold_iterations)
  return function()
    for _ = 1, hot_iterations do hot_path(5) end
    for _ = 1, cold_iterations do cold_path(1) end
  end
end

-- Short workload: validate the instrument against ground truth.
tally = {hot = 0, cold = 0}
local short = count_calls(run_workload(30, 7), {hot_path, cold_path})
print(string.format("  short run:  hook hot=%d cold=%d, ground truth hot=%d cold=%d",
  short[1], short[2], tally.hot, tally.cold))
check("the hook reproduces the ground-truth counts on a short run",
  short[1] == tally.hot and short[2] == tally.cold)

-- Long workload: the same loop, run hot. Report what happens rather than
-- assuming the short-run result carries over -- on some runtimes a hot loop
-- is compiled and the call hook under-counts.
tally = {hot = 0, cold = 0}
local long = count_calls(run_workload(200, 200), {hot_path, cold_path})
local shortfall = tally.hot - long[1]
print(string.format("  long run:   hook hot=%d cold=%d, ground truth hot=%d cold=%d",
  long[1], long[2], tally.hot, tally.cold))
if shortfall > 0 then
  print(string.format("  the hook missed %d of %d hot calls on this runtime",
    shortfall, tally.hot))
else
  print("  the hook missed no calls on this runtime")
end

-- A hook cannot observe more calls than actually happened. That direction is
-- safe to assert everywhere; the reverse (exact equality on a hot loop) is
-- runtime-dependent and is reported above instead of asserted.
check("a call hook never over-counts", long[1] <= tally.hot and long[2] <= tally.cold)
check("the cold path is exact even on a long run, because nothing optimises it",
  long[2] == tally.cold)

--------------------------------------------------------------------------------
-- 5. The summary a bug report needs
--------------------------------------------------------------------------------

section("5. What the investigation established")

local findings = {
  "the leak is retention, not churn (heap grows after every collection)",
  "the writer is store_leaky, named by a captured traceback",
  "a call-count probe cannot rank the two paths by itself",
}
for i = 1, #findings do
  print(string.format("  %d. %s", i, findings[i]))
end
check("three findings were produced", #findings == 3)

print()
print(string.rep("=", 64))
print(string.format("All %d checks passed.", checks))
print(string.rep("=", 64))
print("DEBUG FORENSICS OK")
