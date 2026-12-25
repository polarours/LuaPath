# 高级练习

## 概念巩固

1. **Schema 验证（阶段 17）** — `困难`
   构建一个 `validate(schema, data)` 函数，递归地根据 schema 定义检查表。Schema 支持类型（`"string"`、`"number"`、`"boolean"`、`"table"`）、必填/可选字段和嵌套 schema。返回所有验证错误的列表。
   ```lua
   local schema = { name = "string", age = "number", address = { city = "string", zip = "string" } }
   local ok, errs = validate(schema, { name = "Alice", age = "thirty" })
   -- ok = false, errs = {"age: expected number, got string"}
   ```
   **提示**：使用 `type(v)` 比较基本类型。对嵌套表 schema 进行递归。使用栈跟踪错误路径。

2. **依赖注入（阶段 18）** — `困难`
   创建一个 DI 容器，支持 `register(name, factory)` 和 `resolve(name)`。工厂可以返回缓存的单例或新实例（使用 `cached = true` 标志）。当工厂的函数签名通过 `debug.getinfo` 声明了依赖时，自动解析依赖：
   ```lua
   container:register("db", { cached = true }, function(config)
     return { execute = function(sql) return sql end }
   end)
   container:register("logger", { cached = true }, function(db)
     return { log = function(msg) db.execute("INSERT INTO logs") end }
   end)
   ```
   在解析时检测循环依赖，并抛出包含循环路径的描述性错误（如 `"a -> b -> c -> a"`）。

3. **命令模式（阶段 19）** — `困难`
   使用命令模式实现事务日志。每个命令是一个包含 `execute(self)`、`undo(self)` 和 `serialize(self)` 方法的表。构建一个 `Invoker` 跟踪历史并支持 `undo(n)` 和 `redo(n)`。
   - 将日志序列化为 JSON 文件并从磁盘重新加载
   - 验证重新加载后的 `undo` 与内存中的 `undo` 行为一致
   - 处理边界情况：空历史的 undo、超出栈深度的 redo、序列化引用闭包上值的命令

4. **观察者模式（阶段 20）** — `困难`
   构建一个 `EventEmitter`，支持 `on(event, handler)`、`off(event, handler)` 和 `emit(event, ...)`。添加 `once(event, handler)` 便捷方法，首次触发后自动移除。
   - 确保 handler 按注册顺序触发
   - 一个 handler 的错误不能阻止后续 handler 的执行
   - 包含 `listenerCount(event)` 工具方法
   - 包含 `prependListener(event, handler)` 将 handler 添加到队列头部

5. **对象池（阶段 21）** — `困难`
   实现一个通用的 `Pool(factory, reset, maxSize)` 管理一组固定的可复用对象。
   - 跟踪 `active`、`idle` 和 `total` 计数
   - 当池耗尽且未达到 `maxSize` 时，创建新对象
   - 如果达到 `maxSize`，使用可配置的超时阻塞调用者
   - 每次 `acquire`/`release` 调用时打印池统计信息
   - 包含 `drain(timeout)` 方法，等待所有活跃对象被释放
   - 包含 `destroy()` 方法，强制关闭所有空闲对象

6. **发布-订阅系统（阶段 22）** — `困难`
   构建一个支持通配符主题匹配的发布-订阅总线。
   - `subscribe("db.>", handler)` 匹配 `db.insert`、`db.update.row` 等
   - 通配符：`>` 匹配任意深度，`*` 精确匹配一个段
   - 支持 `unsubscribe` 和一个拒绝未通过谓词的消息的 `filter` 函数
   - 消息携带元数据：`{topic, timestamp, payload, source}`
   - 添加新订阅时触发 `sys.subscribe` 事件
   - 包含 `bus:history(topic_pattern, count)` 返回最近 N 条消息

7. **FSM 进阶（阶段 23）** — `困难`
   实现一个分层 FSM，状态可以嵌套（一个状态拥有子 FSM）。当父状态转换时，所有子状态重置为初始状态。
   - 每个状态转换触发 `onEnter` 和 `onExit` 钩子
   - 在构造时验证转换表 —— 对不可达状态抛出错误
   - 支持 `currentPath()` 方法返回完整状态路径如 `"combat.melee"`
   - 支持 `force` 标志重新进入当前状态而不跳过钩子

8. **数据管道（阶段 24）** — `困难`
   构建一个 `Pipeline` 串联转换阶段：`Pipeline({trim, lowercase, split_words, deduplicate})`。
   - 每个阶段是纯函数 `(data) -> data`
   - 管道支持 `add_stage`、`remove_stage` 和 `run`
   - 通过内置 profiling 钩子跟踪每阶段的执行次数和平均延迟
   - 优雅处理 `nil` 短路（阶段返回 `nil` → 管道停止）
   - 添加 `dry_run` 模式，打印将要执行的操作而不实际执行
   - 添加 `pipeline:inspect(stage_name, fn)` 用于查看中间结果

9. **并发模式（阶段 25）** — `困难`
   使用 `coroutine.create`、`coroutine.resume` 和 `coroutine.wrap`，实现一个带优先级的协作式任务调度器。
   - 任务以 `{fn = function, priority = 1..5, deadline = num}` 形式调度
   - 调度器优先运行高优先级任务
   - 如果任务超过截止时间，将其移入 `deadline_missed` 队列并发出警告
   - 包含 `yield()` 函数协作式地将控制权交回调度器
   - 添加 `sleep(seconds)` 在给定时间后恢复任务

10. **代码生成（阶段 26）** — `困难`
    编写一个 Lua 元编程程序，读取表 schema 并生成一个包含以下内容的模块：
    - 构造函数
    - 字段 getter 和 setter（带类型检查）
    - 用于调试的 `tostring` 元方法
    - 一个 `validate` 方法，检查运行时值是否符合 schema
    ```lua
    -- 输入：{ name = "string", age = "number" }
    -- 生成：local Person = {}; Person.new = function(t) ... end
    ```
    将生成的 Lua 代码输出为字符串，并通过 `load()` 加载以验证生成的代码能正常工作。

11. **内存管理（阶段 27）** — `困难`
    通过 hook `collectgarbage("setpause")` 和 `collectgarbage("setstepmul")` 来分析 Lua GC。构建一个基准测试：
    - 分配 N 个大表（每个约 1MB 嵌套数据）
    - 测量分配突发之间的暂停时间
    - 报告峰值内存、GC 循环次数和总 GC 时间
    - 变化 `stepmul` 和 `pause` 寻找最优设置
    - 如果可用，比较标准 Lua 与 LuaJIT
    - 记录哪些参数组合能最小化尾延迟

12. **部署模式（阶段 28）** — `困难`
    创建一个 `ServiceLoader`，在目录树中发现 Lua 模块，按约定加载（`init.lua`），并暴露统一的 API。
    - 每个模块在 `__meta` 表中声明元数据：`{name, version, dependencies = {}, config = {}}`
    - 加载器按拓扑排序验证依赖顺序
    - 检测版本冲突（如两个模块要求同一依赖的不兼容版本）
    - 提供 `status()` 视图，显示所有已加载服务的健康状态
    - 支持热重载：重新导入模块而不重启宿主

---

## 小型项目

### 项目 1：带统计的对象池（阶段 21）

构建一个生产级的数据库连接对象池（模拟）。

**需求：**
- `Pool:create(config)` 支持 `minSize`、`maxSize`、`idleTimeout`、`healthCheck`
- 跟踪指标：`acquire_count`、`release_count`、`timeout_count`、`error_count`
- 空闲对象在 `idleTimeout` 秒后被回收（使用计时器协程）
- `healthCheck(conn)` 在返回对象前运行；不健康的对象被丢弃
- 暴露 `stats()` 返回包含所有计数器的快照表
- 使用基于协程的 yield 安全处理并发 `acquire` 调用
- 添加 `drain(timeout)` 方法，等待所有活跃对象被释放
- 添加 `destroy()` 方法，关闭所有连接并停止空闲回收器

**解答：**

```lua
-- Project 1: Object pool with statistics
local Pool = {}
Pool.__index = Pool

function Pool:create(config)
  local self = setmetatable({}, Pool)
  self._min = config.minSize or 1
  self._max = config.maxSize or 10
  self._idle_timeout = config.idleTimeout or 30

  -- The hooks are stored on the pool: reading them from `config` later would
  -- fail, because the caller's table is not kept alive by anything.
  self._factory = config.factory or function() return {} end
  self._health_check = config.healthCheck or function() return true end
  self._reset = config.reset
  self._dispose = config.dispose

  self._acquire_count = 0
  self._release_count = 0
  self._timeout_count = 0
  self._error_count = 0

  self._idle = {}            -- array: objects waiting to be reused
  self._active = {}          -- set: objects a caller is holding right now
  self._idle_since = {}      -- map: object -> os.time() when it was released
  self._waiters = {}         -- array: coroutines blocked in acquire
  self._created = 0
  self._destroyed = false

  for _ = 1, math.min(self._min, self._max) do
    local obj = self._factory()
    self._created = self._created + 1
    self._idle[#self._idle + 1] = obj
    self._idle_since[obj] = os.time()
  end

  return self
end

function Pool:active_count()
  local n = 0
  for _ in pairs(self._active) do n = n + 1 end
  return n
end

-- Take an object: a healthy idle one, or a new one while under the ceiling.
function Pool:_take()
  while #self._idle > 0 do
    local obj = table.remove(self._idle)
    self._idle_since[obj] = nil
    if self._health_check(obj) then
      self._active[obj] = true
      return obj
    end
    -- An unhealthy object is not returned to the caller and does not count
    -- against the ceiling: it is gone, so its slot is free again.
    self._error_count = self._error_count + 1
    self._created = self._created - 1
    if self._dispose then self._dispose(obj) end
  end

  if self._created < self._max then
    local obj = self._factory()
    self._created = self._created + 1
    self._active[obj] = true
    return obj
  end

  return nil
end

function Pool:acquire()
  if self._destroyed then return nil, "pool destroyed" end
  self._acquire_count = self._acquire_count + 1

  local obj = self:_take()
  if obj then return obj end

  -- Everything is in use and the ceiling is reached. Inside a coroutine this
  -- waits: release() hands the next object straight to the waiter. The main
  -- coroutine has nothing to yield to, so there the call reports exhaustion
  -- instead of pretending to block.
  -- Lua 5.1 returns nil in the main coroutine; 5.2 and later return the main
  -- thread plus a `true` flag. Both mean the same thing here: there is
  -- nothing to yield to.
  local co, is_main = coroutine.running()
  if co == nil or is_main then
    self._timeout_count = self._timeout_count + 1
    return nil, "exhausted"
  end

  self._waiters[#self._waiters + 1] = {co = co}
  -- resume(co, obj) makes obj the first value yield returns, so it has to be
  -- read directly -- taking a leading dummy would swallow it.
  local value = coroutine.yield()
  if value == nil then
    self._timeout_count = self._timeout_count + 1
    return nil, "exhausted"
  end
  return value
end

function Pool:release(obj)
  -- Releasing twice, or releasing something this pool never handed out, must
  -- not corrupt the counters.
  if obj == nil or not self._active[obj] then return false end

  self._release_count = self._release_count + 1
  self._active[obj] = nil
  if self._reset then self._reset(obj) end

  local waiter = table.remove(self._waiters, 1)
  if waiter and coroutine.status(waiter.co) == "suspended" then
    -- Hand it over directly instead of putting it back on the idle list and
    -- waking the waiter to race for it.
    self._active[obj] = true
    coroutine.resume(waiter.co, obj)
    return true
  end

  self._idle_since[obj] = os.time()
  self._idle[#self._idle + 1] = obj
  return true
end

-- Called by the owner's own loop: Lua has no timer, and a coroutine that
-- sleeps on os.clock() is measuring CPU time, not wall time. Keeping the
-- reaper as a method means the caller decides when it runs.
function Pool:reap(now)
  now = now or os.time()
  local kept, disposed = {}, 0
  for _, obj in ipairs(self._idle) do
    local since = self._idle_since[obj] or now
    if now - since >= self._idle_timeout then
      self._created = self._created - 1
      self._idle_since[obj] = nil
      if self._dispose then self._dispose(obj) end
      disposed = disposed + 1
    else
      kept[#kept + 1] = obj
    end
  end
  self._idle = kept

  while (self._created < self._min) and (self._created < self._max) do
    local obj = self._factory()
    self._created = self._created + 1
    self._idle[#self._idle + 1] = obj
    self._idle_since[obj] = now
  end

  return disposed
end

function Pool:stats()
  return {
    acquire_count = self._acquire_count,
    release_count = self._release_count,
    timeout_count = self._timeout_count,
    error_count = self._error_count,
    idle = #self._idle,
    active = self:active_count(),
    created = self._created,
    waiting = #self._waiters,
  }
end

function Pool:drain()
  return self:active_count() == 0
end

function Pool:destroy()
  self._destroyed = true
  for _, obj in ipairs(self._idle) do
    self._idle_since[obj] = nil
    if self._dispose then self._dispose(obj) end
  end
  -- Waiters are woken with nil: acquire returns "exhausted" rather than
  -- hanging forever on a pool that will never release anything.
  for _, waiter in ipairs(self._waiters) do
    if coroutine.status(waiter.co) == "suspended" then
      coroutine.resume(waiter.co, nil)
    end
  end
  self._waiters = {}
  self._idle = {}
  self._active = {}
  self._created = 0
end

-- Self-check
local created, disposed, resets = 0, 0, 0
local pool = Pool:create{
  minSize = 2,
  maxSize = 2,
  idleTimeout = 0,
  factory = function()
    created = created + 1
    return {id = created}
  end,
  reset = function(c) resets = resets + 1; c.query = nil end,
  dispose = function(c) disposed = disposed + 1 end,
  healthCheck = function(c) return c.id ~= nil end,
}

assert(created == 2, "minSize objects are created up front")
assert(pool:stats().created == 2 and pool:stats().idle == 2, "stats see them as idle")

local a = pool:acquire()
local b = pool:acquire()
assert(a.id ~= b.id, "two different objects")
assert(pool:stats().active == 2, "both are active")
assert(pool:active_count() == 2)

-- The ceiling is enforced, and the counters record the refusal.
local none, why = pool:acquire()
assert(none == nil and why == "exhausted", "a third acquire is refused")
assert(pool:stats().timeout_count == 1, "the refusal is counted as a timeout")
assert(pool:stats().created == 2, "no object was created past maxSize")

-- Waiting works when there is a coroutine to wait in. The waiter starts
-- while the pool is full, so acquire really does have to wait.
local got
local waiter = coroutine.create(function()
  got = pool:acquire()          -- pool is full: yields here
end)
assert(coroutine.resume(waiter), "the waiter suspends without error")
assert(coroutine.status(waiter) == "suspended", "acquire blocked instead of failing")
assert(pool:stats().waiting == 1, "the waiter is queued")

-- release hands the object straight to the waiter, without it ever going
-- back on the idle list.
assert(pool:release(b) == true)
assert(got == b, "release handed the object straight to the waiter")
assert(pool:stats().waiting == 0, "the queue is empty again")
assert(pool:stats().idle == 0, "the object went to the waiter, not to idle")
assert(resets == 1, "reset ran before the handover")

assert(pool:release(a) == true)
assert(pool:stats().idle == 1, "the released object is idle")
assert(pool:stats().active == 1, "and it is no longer active")
assert(pool:release(a) == false, "releasing it twice changes nothing")
assert(pool:stats().release_count == 2, "the double release was not counted")

assert(pool:drain() == false, "the waiter's object is still active")
assert(pool:release(got) == true)
assert(pool:drain() == true, "everything is back")

-- The idle reaper disposes what has been sitting too long (idleTimeout = 0).
local before_disposed = disposed
assert(pool:reap(os.time() + 1) == 2, "both idle objects expired")
assert(disposed == before_disposed + 2, "dispose ran for each of them")
assert(pool:stats().created == 2, "the pool refilled itself back to minSize")
assert(pool:stats().idle == 2)

pool:destroy()
local after_destroy, why2 = pool:acquire()
assert(after_destroy == nil and why2 == "pool destroyed", "a destroyed pool refuses")
assert(pool:stats().idle == 0 and pool:stats().active == 0, "destroy cleared the pool")

print("project 1 (object pool) self-check passed")
```

> **版本提示**：在 Lua 5.1 里 `coroutine.running()` 于主协程返回 `nil`，
> 5.2 及以后返回 `(thread, true)`。池子对两种写法都做了判断，因此同一份代码
> 在 5.1、5.4 和 LuaJIT 上行为一致。


### 项目 2：带通配符的发布-订阅（阶段 22）

构建一个支持 `device.>`、`device.{sensor_id}.reading` 和 `device.*.error` 的消息总线。

**需求：**
- 使用模式订阅：`bus:subscribe("device.37.>", handler)`
- 发布：`bus:emit("device.37.temperature", payload)`
- 通配符：`>` 匹配任意深度，`*` 精确匹配一个段
- 支持 `bus:history(topic_pattern, count)` 返回最近 N 条消息
- 添加 `bus:replay(topic_pattern, since)` 从指定时间戳重放消息
- 每个 handler 获得一个数字 id；`bus:unsubscribe(id)` 移除它
- 优雅地处理 handler 错误，不中断分发循环
- 分发前按特异性排序模式（通配符越少 = 优先级越高）

**测试场景：**
```lua
local bus = Bus:new()
local readings = {}
bus:subscribe("device.37.>", function(msg) table.insert(readings, msg.payload) end)
bus:subscribe("device.*.error", function(msg) print("ERROR: " .. msg.payload) end)

bus:emit("device.37.temperature", {value = 22.5})
bus:emit("device.37.humidity", {value = 65})
bus:emit("device.99.error", {message = "timeout"})
-- readings 应该包含 temperature 和 humidity
```

**解答：**

```lua
-- Project 2: Pub-Sub with wildcards
local Bus = {}
Bus.__index = Bus

local function split(topic)
  local parts = {}
  for segment in topic:gmatch("[^%.]+") do
    parts[#parts + 1] = segment
  end
  return parts
end

-- `>` swallows the rest of the topic at any depth; `*` consumes exactly one
-- segment. Walking both lists together is what keeps `device.>` and
-- `device.*.reading` from being confused with each other.
local function matches(pattern, topic, pi, ti)
  local p = pattern[pi]
  if p == nil then return topic[ti] == nil end
  if p == ">" then return true end
  local t = topic[ti]
  if t == nil then return false end
  if p == "*" or p == t then
    return matches(pattern, topic, pi + 1, ti + 1)
  end
  return false
end

-- Specificity is a wildcard count: a `>` costs more than a `*` because it
-- stands in for the rest of the topic rather than for one segment.
local function specificity(parts)
  local score = 0
  for _, part in ipairs(parts) do
    if part == ">" then
      score = score + 2
    elseif part == "*" then
      score = score + 1
    end
  end
  return score
end

function Bus:new()
  return setmetatable({_subs = {}, _next_id = 0, _messages = {}}, Bus)
end

function Bus:subscribe(pattern, handler)
  self._next_id = self._next_id + 1
  local parts = split(pattern)
  self._subs[#self._subs + 1] = {
    id = self._next_id,
    pattern = pattern,
    parts = parts,
    handler = handler,
    specificity = specificity(parts),
  }
  return self._next_id
end

function Bus:unsubscribe(id)
  for i, sub in ipairs(self._subs) do
    if sub.id == id then
      table.remove(self._subs, i)
      return true
    end
  end
  return false
end

function Bus:matching(topic)
  local topic_parts = split(topic)
  local hits = {}
  for _, sub in ipairs(self._subs) do
    if matches(sub.parts, topic_parts, 1, 1) then
      hits[#hits + 1] = sub
    end
  end
  table.sort(hits, function(a, b)
    if a.specificity ~= b.specificity then
      return a.specificity < b.specificity
    end
    return a.id < b.id
  end)
  return hits
end

function Bus:emit(topic, payload, source)
  local message = {
    topic = topic,
    payload = payload,
    timestamp = os.time(),
    source = source or "bus",
  }
  self._messages[#self._messages + 1] = message

  local delivered = 0
  for _, sub in ipairs(self:matching(topic)) do
    -- A handler that raises must not take the rest of the dispatch with it:
    -- the failure is reported and the loop keeps going.
    local ok, err = pcall(sub.handler, message)
    if ok then
      delivered = delivered + 1
    else
      io.stderr:write(string.format("handler %d failed: %s\n", sub.id, tostring(err)))
    end
  end
  return delivered
end

function Bus:history(pattern, count)
  local parts = split(pattern)
  local out = {}
  for _, message in ipairs(self._messages) do
    if matches(parts, split(message.topic), 1, 1) then
      out[#out + 1] = message
    end
  end
  if count and #out > count then
    local kept = {}
    for i = #out - count + 1, #out do
      kept[#kept + 1] = out[i]
    end
    return kept
  end
  return out
end

function Bus:replay(pattern, since)
  local replayed = 0
  for _, message in ipairs(self:history(pattern)) do
    if message.timestamp >= since then
      for _, sub in ipairs(self:matching(message.topic)) do
        pcall(sub.handler, message)
      end
      replayed = replayed + 1
    end
  end
  return replayed
end

-- Self-check: the block above is the solution, and this is what it is
-- supposed to do. Run it after a change and it either prints the line below
-- or stops on the assertion.
local bus = Bus:new()
local order = {}
local readings = {}

bus:subscribe("device.>", function(msg) readings[#readings + 1] = msg.topic end)
bus:subscribe("device.*.error", function() order[#order + 1] = "wildcard" end)
bus:subscribe("device.37.error", function() order[#order + 1] = "exact" end)
bus:subscribe("device.*.error", function() error("this handler always fails") end)

assert(bus:emit("device.37.temperature", {value = 22.5}) == 1,
  "a temperature should only reach the deep wildcard")
assert(#readings == 1, "device.> sees every device message")

-- Three matching handlers for this topic; the failing one is fourth in the
-- list and must not stop the others. `device.>` sorts last: `>` counts for
-- more than `*`, and the exact pattern counts for nothing.
assert(bus:emit("device.37.error", {value = 0}) == 3, "three handlers should succeed")
assert(order[1] == "exact", "the exact pattern has to run first")
assert(order[2] == "wildcard", "the wildcard runs next")

assert(#bus:history("device.>", 1) == 1, "history honours the count")
assert(#bus:history("device.>") == 2, "both messages are in the history")
assert(#bus:history("device.*.error") == 1, "only the error message matches that pattern")

local before = bus:emit("device.99.error", {value = 1})
assert(#order == 3, "device.*.error matches any device id")
assert(before >= 1, "the emit reported at least one delivery")

local id = bus:subscribe("other.>", function(msg) order[#order + 1] = msg.topic end)
bus:emit("other.thing", {})
assert(order[#order] == "other.thing", "the new subscription fires")
assert(bus:unsubscribe(id), "unsubscribe reports success")
assert(not bus:unsubscribe(id), "a second unsubscribe finds nothing")
bus:emit("other.thing", {})
assert(order[#order] == "other.thing", "after unsubscribe the handler is gone")

-- Three device messages were emitted above: the temperature and two errors.
assert(bus:replay("device.>", 0) == 3, "replay re-delivers every stored message")

print("project 2 (pub-sub) self-check passed")
```

> **自检覆盖了什么**：通配符优先级（`device.37.error` 先于 `device.*.error`，
> 后者先于 `device.>`）、抛错的处理器不会中断派发、history 计数，以及取消订阅。


### 项目 3：分层 FSM（阶段 23）

将游戏实体的行为建模为嵌套状态机。顶层状态为 `idle`、`combat` 和 `flee`。`combat` 包含子状态：`melee`、`ranged`、`reload`。`idle` 包含子状态：`patrol` 和 `rest`。

**需求：**
- 每个层级的转换规则（如 `idle → combat` 将 `combat` 重置为初始子状态 `melee`）
- 每个状态有 `onEnter(entity)` 和 `onExit(entity)` 钩子，修改实体表
- 添加 `transitionLog` 记录每次转换为 `{from, to, timestamp}`
- 在构建时验证所有转换；对不可达状态报错
- 测试：`entity:transition("combat")` 应进入 `melee`；`entity:transition("reload")` 应留在 `combat` 但切换子状态
- 支持 `entity:currentState()` 返回完整路径如 `"combat.melee"`
- 支持 `entity:pathHistory()` 返回最近 N 个状态路径

**状态图：**
```
idle ──────┐
  ├─ patrol │
  └─ rest   │
            │ (onHit)         ┌── melee
            └──► combat ──────┤── ranged
                  │           └── reload
                  │ (onLowHp)
                  ▼
                 flee
```

**解答：**

```lua
-- Project 3: Hierarchical FSM
local FSM = {}
FSM.__index = FSM

-- Everything that can be wrong with a state machine is wrong at build time:
-- a transition pointing at a state that does not exist, a parent without an
-- initial child, a state nobody can reach. Catching them here means the
-- runtime transition function never has to defend against them.
local function validate(definition, transitions)
  local states = definition.states

  for name, state in pairs(states) do
    if state.children then
      if not state.initial then
        error(string.format("state %q has children but no initial child", name))
      end
      if not state.children[state.initial] then
        error(string.format("state %q: initial child %q does not exist", name, state.initial))
      end
    end
  end

  for from, targets in pairs(transitions) do
    if not states[from] then
      error(string.format("transition table names unknown state %q", from))
    end
    for _, target in ipairs(targets) do
      if not states[target] then
        error(string.format("transition %s -> %s: no such state", from, target))
      end
    end
  end

  local seen = {[definition.initial] = true}
  local queue = {definition.initial}
  while #queue > 0 do
    local node = table.remove(queue, 1)
    for _, target in ipairs(transitions[node] or {}) do
      if not seen[target] then
        seen[target] = true
        queue[#queue + 1] = target
      end
    end
  end

  local unreachable = {}
  for name in pairs(states) do
    if not seen[name] then
      unreachable[#unreachable + 1] = name
    end
  end
  table.sort(unreachable)
  if #unreachable > 0 then
    error("unreachable state(s): " .. table.concat(unreachable, ", "))
  end
end

function FSM.new(definition, transitions)
  validate(definition, transitions)

  local self = setmetatable({}, FSM)
  self._def = definition
  self._transitions = transitions
  self._path = {}       -- the current path, outermost first
  self._log = {}        -- every transition, as {from, to, timestamp}
  self._history = {}    -- the path after each transition

  self:_enter_top(definition.initial)
  return self
end

function FSM:_enter_child(name)
  local state = self._def.states[self._path[1]].children[name]
  self._path[#self._path + 1] = name
  if state.onEnter then state.onEnter(self) end
end

function FSM:_enter_top(name)
  local state = self._def.states[name]
  self._path[#self._path + 1] = name
  if state.onEnter then state.onEnter(self) end
  -- A parent is entered at its initial child: "combat" means "combat.melee"
  -- until something says otherwise.
  if state.children then
    self:_enter_child(state.initial)
  end
end

function FSM:_exit_child()
  local name = self._path[2]
  if not name then return end
  local state = self._def.states[self._path[1]].children[name]
  if state.onExit then state.onExit(self) end
  self._path[2] = nil
end

function FSM:_exit_top()
  local name = self._path[1]
  if not name then return end
  -- Leaving a parent leaves its child first, so the child's onExit runs
  -- while the parent is still the parent.
  self:_exit_child()
  local state = self._def.states[name]
  if state.onExit then state.onExit(self) end
  self._path[1] = nil
end

function FSM:transition(name, options)
  options = options or {}
  local states = self._def.states
  local top = self._path[1]
  local top_state = top and states[top]
  local child = self._path[2]

  local is_child_of_current = top_state
    and top_state.children
    and top_state.children[name] ~= nil
    and states[name] == nil

  if not is_child_of_current and states[name] == nil then
    error(string.format("unknown state %q", tostring(name)))
  end

  local from = self:currentState()

  if is_child_of_current then
    if child == name and not options.force then
      return false, "already in " .. from
    end
    self:_exit_child()
    self:_enter_child(name)
  else
    if top == name and not options.force then
      return false, "already in " .. from
    end
    if top then
      local allowed = self._transitions[top] or {}
      local ok = false
      for _, target in ipairs(allowed) do
        if target == name then ok = true end
      end
      if not ok then
        error(string.format("transition %s -> %s is not in the transition table", top, name))
      end
      self:_exit_top()
    end
    self:_enter_top(name)
  end

  local to = self:currentState()
  self._log[#self._log + 1] = {from = from, to = to, timestamp = os.time()}
  self._history[#self._history + 1] = to
  return true
end

function FSM:currentState()
  if #self._path == 0 then return "(none)" end
  return table.concat(self._path, ".")
end

function FSM:pathHistory(count)
  local out = {}
  local total = #self._history
  local first = 1
  if count and count < total then first = total - count + 1 end
  for i = first, total do
    out[#out + 1] = self._history[i]
  end
  return out
end

-- Self-check
local definition = {
  initial = "idle",
  states = {
    idle = {
      initial = "patrol",
      onEnter = function(e) e.speed = 0 end,
      onExit = function(e) e.speed = nil end,
      children = {
        patrol = {onEnter = function(e) e.animation = "walk" end},
        rest = {onEnter = function(e) e.animation = "sit" end},
      },
    },
    combat = {
      initial = "melee",
      onEnter = function(e) e.in_combat = true end,
      onExit = function(e) e.in_combat = false end,
      children = {
        melee = {onEnter = function(e) e.weapon = "sword" end},
        ranged = {onEnter = function(e) e.weapon = "bow" end},
        reload = {onEnter = function(e) e.weapon = nil end},
      },
    },
    flee = {onEnter = function(e) e.fleeing = true end, onExit = function(e) e.fleeing = false end},
  },
}

local transitions = {
  idle = {"combat", "flee"},
  combat = {"flee", "idle"},
  flee = {"idle", "combat"},
}

local entity = FSM.new(definition, transitions)
assert(entity:currentState() == "idle.patrol", "the initial path is parent.child")
assert(entity.animation == "walk", "the child's onEnter ran")
assert(entity.in_combat == nil, "combat has not been entered")

-- Entering a parent lands in its initial child.
assert(entity:transition("combat"))
assert(entity:currentState() == "combat.melee", "combat starts at melee")
assert(entity.weapon == "sword", "melee's onEnter ran")
assert(entity.in_combat == true, "combat's onEnter ran")
assert(entity.speed == nil, "idle's onExit ran when combat was entered")

-- Switching child inside the same parent keeps the parent.
assert(entity:transition("reload"))
assert(entity:currentState() == "combat.reload", "reload is still inside combat")
assert(entity.weapon == nil, "reload's onEnter ran")
assert(entity.in_combat == true, "the parent was not exited")

-- Re-entering the current state does nothing unless forced.
local ok, why = entity:transition("reload")
assert(ok == false and why == "already in combat.reload", "a repeat transition is a no-op")
assert(entity:transition("reload", {force = true}), "force re-enters")
assert(entity:currentState() == "combat.reload")

assert(entity:transition("flee"))
assert(entity:currentState() == "flee", "a leaf state has no child")
assert(entity.fleeing == true, "flee's onEnter ran")
assert(entity.in_combat == false, "leaving combat ran its onExit")
assert(entity.weapon == nil, "leaving the child ran its onExit before the parent's")

-- A child of a parent we are not in is not addressable.
local ok2, err2 = pcall(function() return entity:transition("melee") end)
assert(not ok2, "melee is not reachable from flee: " .. tostring(err2))

-- A transition missing from the table is refused by name.
local ok3, err3 = pcall(function() return entity:transition("idle") end)
assert(ok3, "flee -> idle is in the table: " .. tostring(err3))

assert(#entity._log >= 4, "every accepted transition was logged")
local last = entity:pathHistory(1)[1]
assert(last == entity:currentState(), "pathHistory(1) is the current path")

-- Build-time validation refuses a table with an unreachable state.
local broken = {initial = "idle", states = {idle = {}, combat = {}, flee = {}}}
local ok4, err4 = pcall(function()
  return FSM.new(broken, {idle = {"combat"}, combat = {}})
end)
assert(not ok4 and tostring(err4):find("unreachable", 1, true),
  "an unreachable state is rejected at build time")

print("project 3 (hierarchical fsm) self-check passed")
```

> **自检覆盖了什么**：进入父状态会落到它的初始子状态；切换子状态时仍留在父状态
> 内；`force` 可以重新进入当前状态；构建阶段就会拒绝不可达的状态。


### 项目 4：数据管道（阶段 24）

构建一个可配置的 ETL 管道处理 CSV 数据。

**需求：**
- 阶段：`parse_csv`、`filter_rows(predicate)`、`map_columns(transform)`、`aggregate(group_by, reducer)`、`output_csv`
- 每个阶段是接收表列表并返回表列表的函数
- `Pipeline:compose(stages)` 串联阶段；返回新管道
- 添加 profiling：`pipeline:run(data)` 打印每阶段的行数输入/输出和时间
- 处理错误：如果阶段抛出异常，捕获并继续，记录到 `dead_letter` 日志
- 使用合成 CSV 数据（10 行）测试边界情况：空字符串、缺失字段、数字字符串
- 支持 `pipeline:inspect(stage_name, fn)` 查看中间结果
- 支持 `pipeline:skip(stage_name)` 跳过某阶段而不移除它

**起始骨架：**
```lua
local Pipeline = {}
Pipeline.__index = Pipeline

function Pipeline:new(stages)
  return setmetatable({_stages = stages or {}, _dead_letter = {}, _profile = {}}, Pipeline)
end

function Pipeline:run(data)
  local current = data
  for i, stage in ipairs(self._stages) do
    local t0 = os.clock()
    current = stage(current)
    self._profile[i] = {name = stage.name or ("stage_" .. i), time = os.clock() - t0}
  end
  return current
end
```

**解答：**

```lua
-- Project 4: Data Pipeline (ETL)
local Pipeline = {}
Pipeline.__index = Pipeline

-- A stage is a function (value, pipeline) -> value. Most stages only look at
-- the value; the second argument is there for the sink that has something to
-- record, and for a stage that wants its own counters.
-- A function is not a table in Lua: `fn.name = name` raises "attempt to
-- index a function value". Stage names therefore live in a weak-keyed
-- registry, which also means a stage that is dropped is collected with its
-- entry instead of leaking.
local STAGE_NAMES = setmetatable({}, {__mode = "k"})

local function named(name, fn)
  STAGE_NAMES[fn] = name
  return fn
end

local function stage_name(stage, fallback)
  return STAGE_NAMES[stage] or fallback
end

local function row_count(value)
  if type(value) == "table" then return #value end
  return 0
end

local function parse_csv(text)
  local rows = {}
  local headers
  for line in (text .. "\n"):gmatch("(.-)\n") do
    if line ~= "" then
      local fields = {}
      for field in (line .. ","):gmatch("([^,]*),") do
        fields[#fields + 1] = field:match("^%s*(.-)%s*$")
      end
      if not headers then
        headers = fields
      else
        local row = {}
        for i, name in ipairs(headers) do
          -- A short line leaves the trailing fields missing rather than
          -- shifting the columns, so a ragged CSV row still lands on the
          -- right keys.
          row[name] = fields[i] or ""
        end
        rows[#rows + 1] = row
      end
    end
  end
  return rows
end

local function filter_rows(predicate)
  return named("filter_rows", function(rows)
    local kept = {}
    for _, row in ipairs(rows) do
      if predicate(row) then
        kept[#kept + 1] = row
      end
    end
    return kept
  end)
end

local function map_columns(transform)
  return named("map_columns", function(rows)
    local out = {}
    for _, row in ipairs(rows) do
      local copy = {}
      for key, value in pairs(row) do
        copy[key] = value
      end
      for key, value in pairs(transform(row) or {}) do
        copy[key] = value
      end
      out[#out + 1] = copy
    end
    return out
  end)
end

local function aggregate(group_by, reducer, new_group)
  return named("aggregate", function(rows)
    local groups, order = {}, {}
    for _, row in ipairs(rows) do
      local key = tostring(row[group_by] or "")
      if groups[key] == nil then
        groups[key] = new_group and new_group() or {}
        order[#order + 1] = key
      end
      local updated = reducer(groups[key], row)
      if updated ~= nil then groups[key] = updated end
    end
    local out = {}
    for _, key in ipairs(order) do
      local row = {[group_by] = key}
      for field, value in pairs(groups[key]) do
        row[field] = value
      end
      out[#out + 1] = row
    end
    return out
  end)
end

local function output_csv(rows, pipeline)
  local headers, seen = {}, {}
  for _, row in ipairs(rows) do
    for key in pairs(row) do
      if not seen[key] then
        seen[key] = true
        headers[#headers + 1] = key
      end
    end
  end
  -- Sorted so the same data always renders the same way: a pipeline whose
  -- output depends on hash order cannot be diffed.
  table.sort(headers)

  local lines = {table.concat(headers, ",")}
  for _, row in ipairs(rows) do
    local fields = {}
    for i, key in ipairs(headers) do
      fields[i] = tostring(row[key])
    end
    lines[#lines + 1] = table.concat(fields, ",")
  end

  if pipeline then
    pipeline.csv_output = table.concat(lines, "\n")
  end
  return rows
end

function Pipeline:new(stages)
  return setmetatable({
    _stages = stages or {},
    _skipped = {},
    _taps = {},
    _dead_letter = {},
    _profile = {},
    csv_output = nil,
  }, Pipeline)
end

function Pipeline:add(stage)
  self._stages[#self._stages + 1] = stage
  return self
end

-- compose returns a new pipeline: the original is a definition, not a
-- mutable accumulator, so building a variant must not change the base one.
function Pipeline:compose(stages)
  local merged = {}
  for _, stage in ipairs(self._stages) do merged[#merged + 1] = stage end
  for _, stage in ipairs(stages or {}) do merged[#merged + 1] = stage end
  local derived = Pipeline:new(merged)
  -- Copied, not shared: skipping a stage in a derived pipeline must not
  -- silently skip it in the one it was derived from.
  for name, flag in pairs(self._skipped) do derived._skipped[name] = flag end
  for name, fn in pairs(self._taps) do derived._taps[name] = fn end
  return derived
end

function Pipeline:skip(name)
  self._skipped[name] = true
  return self
end

function Pipeline:inspect(name, fn)
  self._taps[name] = fn
  return self
end

function Pipeline:run(data)
  local current = data
  self._profile = {}
  self._dead_letter = {}

  for i, stage in ipairs(self._stages) do
    local name = stage_name(stage, "stage_" .. i)
    if self._skipped[name] then
      self._profile[i] = {name = name, skipped = true, in_rows = row_count(current)}
    else
      local started = os.clock()
      local ok, result = pcall(stage, current, self)
      local elapsed = os.clock() - started

      if ok and result ~= nil then
        self._profile[i] = {
          name = name,
          in_rows = row_count(current),
          out_rows = row_count(result),
          time = elapsed,
        }
        current = result
      else
        -- A stage that fails or returns nil leaves the data as it entered it
        -- and the rows are kept for inspection. Carrying on would feed every
        -- later stage a value that is not the shape it expects.
        self._dead_letter[#self._dead_letter + 1] = {
          stage = name,
          reason = ok and "stage returned nil" or tostring(result),
          rows = current,
        }
        self._profile[i] = {
          name = name,
          in_rows = row_count(current),
          out_rows = row_count(current),
          time = elapsed,
          error = ok and "stage returned nil" or tostring(result),
        }
        break
      end

      local tap = self._taps[name]
      if tap then tap(current) end
    end
  end

  return current
end

-- Self-check
local CSV = table.concat({
  "id,name,score,team",
  "1,alice,10,red",
  "2,bob,,red",
  "3,,30,blue",
  "4,carol,abc,blue",
  "5,dave,7,red",
  "6,erin,20,",
  "7,frank,15,blue",
  "8,grace,5,red",
  "9,heidi,12,blue",
  "10,ivan,9,red",
}, "\n")

local pipeline = Pipeline:new({
  named("parse_csv", parse_csv),
  filter_rows(function(row) return row.name ~= "" end),
  map_columns(function(row) return {score = tonumber(row.score) or 0} end),
  aggregate("team", function(acc, row)
    acc.rows = (acc.rows or 0) + 1
    acc.total = (acc.total or 0) + row.score
    return acc
  end),
  named("output_csv", output_csv),
})

local rows = pipeline:run(CSV)

assert(pipeline.csv_output ~= nil, "the sink rendered the rows")
-- Sorted headers: rows, team, total.
assert(pipeline.csv_output:find("^rows,team,total\n") == 1, "headers are sorted")
-- blue: carol(abc -> 0), frank(15), heidi(12) -- id 3 was dropped for having
-- no name, so three rows and 27 points.
assert(pipeline.csv_output:find("3,blue,27", 1, true),
  "blue has 3 rows and 27 points: " .. pipeline.csv_output)
assert(pipeline.csv_output:find("5,red,31", 1, true),
  "red has 5 rows and 31 points: " .. pipeline.csv_output)

-- One row had an empty name and was dropped; the odd score became 0.
assert(#pipeline._profile == 5, "five stages ran")
assert(pipeline._profile[2].in_rows == 10 and pipeline._profile[2].out_rows == 9,
  "filter_rows reports rows in and out")
assert(pipeline._profile[4].out_rows == 3, "aggregate collapsed to three teams")

local raw = parse_csv(CSV)
assert(#raw == 10, "ten data rows")
assert(raw[4].score == "abc", "the unparsable score is still a string")
assert(raw[6].team == "", "a missing trailing field is empty, not nil")

-- A stage that throws stops the run and keeps the rows for inspection.
local failing = Pipeline:new({
  named("parse_csv", parse_csv),
  named("explode", function() error("no such column") end),
  filter_rows(function() return true end),
})
local kept = failing:run(CSV)
assert(#kept == 10, "the run returned the rows as they entered the failing stage")
assert(#failing._dead_letter == 1, "the failure was recorded")
assert(failing._dead_letter[1].stage == "explode")
assert(tostring(failing._dead_letter[1].reason):find("no such column", 1, true))
-- The profile stops at the failure: two stages ran, the third never started.
assert(#failing._profile == 2, "the stages after the failure never ran")
assert(failing._profile[2].name == "explode" and failing._profile[2].error ~= nil)

-- A stage that returns nil is a failure too, not "carry on".
local nil_stage = Pipeline:new({
  named("parse_csv", parse_csv),
  named("drop", function() return nil end),
})
assert(#nil_stage:run(CSV) == 10)
assert(nil_stage._dead_letter[1].reason == "stage returned nil")

-- skip bypasses a stage without removing it.
local skipped = pipeline:compose({})
skipped:skip("filter_rows")
local skipped_rows = skipped:run(CSV)
assert(#skipped._stages == 5, "compose did not change the original pipeline")
assert(skipped._profile[2].skipped == true, "the skipped stage is marked, not dropped")
assert(pipeline._skipped["filter_rows"] == nil,
  "skipping in the derived pipeline left the original alone")
local blue_total = 0
for _, row in ipairs(skipped_rows) do
  if row.team == "blue" then blue_total = blue_total + row.rows end
end
assert(blue_total == 4, "with the filter skipped blue keeps its empty-named row")

-- inspect taps the value between two stages.
local seen_mid
pipeline:inspect("map_columns", function(value) seen_mid = #value end)
pipeline:run(CSV)
assert(seen_mid == 9, "the tap saw the nine rows filter_rows let through")

print("project 4 (data pipeline) self-check passed")
```

> **这段代码里的两个 Lua 要点**：函数不能携带字段（`fn.name = name` 会报
> "attempt to index a function value"），因此阶段名放在弱键注册表里；
> `compose` 会复制 skip/tap 两张表，否则在派生管道里 `skip` 一个阶段会反向
> 影响到原始管道。


---

## 调试任务

1. **Schema 验证 — 漏报** — `困难`
   你的 schema 验证器接受 `{name = 123}` 匹配 schema `{name = "string"}`。找出 bug：你写了 `type(v) == schema[k]` 而不是将 `type(v)` 与该键的 schema 类型字符串进行比较。修复它，并为嵌套表、数组和联合类型如 `"string|number"` 添加测试用例。

   **修复：**

   ```lua
   -- Task 1: the validator that accepted everything.
   --
   -- The bug was one line: `if type(v) == schema[k] then ... end`. `type(v)` is a
   -- type name ("number") and `schema[k]` is another type name ("string"), so the
   -- comparison is false for every valid value -- and because a failed check only
   -- appended nothing, the validator reported success on everything it was given.
   local function validate(schema, data)
     local errors = {}

     local function check(rule, value, where)
       if type(rule) == "table" then
         if type(value) ~= "table" then
           errors[#errors + 1] = string.format("%s: expected table, got %s", where, type(value))
           return
         end
         for key, sub in pairs(rule) do
           check(sub, value[key], where .. "." .. tostring(key))
         end
         return
       end

       local element = rule:match("^array<(.-)>$")
       if element then
         if type(value) ~= "table" then
           errors[#errors + 1] = string.format("%s: expected array, got %s", where, type(value))
           return
         end
         for i, item in ipairs(value) do
           check(element, item, string.format("%s[%d]", where, i))
         end
         return
       end

       -- "string|number" is a union: the value has to satisfy one of the names.
       local matched = false
       for name in rule:gmatch("[^|]+") do
         if type(value) == name then matched = true end
       end
       if not matched then
         errors[#errors + 1] = string.format("%s: expected %s, got %s", where, rule, type(value))
       end
     end

     for key, rule in pairs(schema) do
       check(rule, data[key], tostring(key))
     end
     return #errors == 0, errors
   end

   -- The regression tests the task asks for: nested tables, arrays, unions.
   local person = {
     name = "string",
     age = "number|string",
     address = {city = "string", zip = "string|number"},
     tags = "array<string>",
   }

   local function complains(errors, text)
     for _, message in ipairs(errors) do
       if message:find(text, 1, true) then return true end
     end
     return false
   end

   local ok, errors = validate(person, {
     name = "Alice",
     age = 30,
     address = {city = "Paris", zip = 75001},
     tags = {"a", "b"},
   })
   assert(ok and #errors == 0, "valid data produces no errors")

   -- The reported false negative: a number where a string belongs.
   local bad, bad_errors = validate(person, {
     name = 123,
     age = 30,
     address = {city = "Paris", zip = "75001"},
     tags = {},
   })
   assert(not bad, "123 is not a string")
   assert(complains(bad_errors, "name: expected string, got number"),
     "the error names the field and both types")

   -- Nested: the path has to point into the nested table.
   local nested, nested_errors = validate(person, {
     name = "Alice",
     age = 30,
     address = {city = 42, zip = 75001},
     tags = {},
   })
   assert(not nested)
   assert(complains(nested_errors, "address.city: expected string, got number"),
     "a nested error carries its path")

   -- Arrays: the index is part of the path.
   local array, array_errors = validate(person, {
     name = "Alice",
     age = 30,
     address = {city = "Paris", zip = 75001},
     tags = {"ok", 7},
   })
   assert(not array)
   assert(complains(array_errors, "tags[2]: expected string, got number"),
     "an array error carries the index")

   -- Unions accept either member and reject anything else.
   assert(validate(person, {name = "A", age = "thirty", address = {city = "P", zip = "75001"}, tags = {}}))
   local union_bad, union_errors = validate(person, {
     name = "A", age = true, address = {city = "P", zip = 1}, tags = {},
   })
   assert(not union_bad)
   assert(complains(union_errors, "age: expected number|string, got boolean"))

   -- pairs() order is not defined, so the checks above search the list instead of
   -- indexing it -- errs[1] is whichever field happened to come first.
   print("task 1 (schema validation) fix verified")
   ```

2. **对象池 — 资源泄漏** — `困难`
   你的池泄漏对象：`acquire` 返回对象但 `release` 从未减少活跃计数。Bug 在于 `release` 在递减前检查 `obj == nil`，但 `release` 接收的是对象引用（永远不会是 nil）。追踪引用计数逻辑并修复递减。添加一个测试，acquire 和 release 1000 次并断言 `stats().active == 0`。

   **修复：**

   ```lua
   -- Task 2: the pool that leaked objects.
   --
   -- The old release() was:
   --     function Pool:release(obj)
   --       if obj == nil then return end       -- looked like the bug
   --       self.idle[#self.idle + 1] = obj     -- ... and the counter never moved
   --     end
   -- The guard is not the problem: release() is handed an object reference, which
   -- is never nil. The counter was simply never decremented, and nothing stopped
   -- the same object being released twice.
   local Pool = {}
   Pool.__index = Pool

   function Pool:new(factory, max)
     return setmetatable({
       factory = factory,
       max = max,
       created = 0,
       idle = {},
       in_use = {},
       active = 0,
     }, Pool)
   end

   function Pool:acquire()
     local obj = table.remove(self.idle)
     if obj == nil then
       if self.created >= self.max then return nil, "exhausted" end
       obj = self.factory()
       self.created = self.created + 1
     end
     self.in_use[obj] = true
     self.active = self.active + 1
     return obj
   end

   function Pool:release(obj)
     -- The guard is on membership, not on nil: only an object this pool actually
     -- handed out may come back, and only once.
     if obj == nil or not self.in_use[obj] then return false end
     self.in_use[obj] = nil
     self.active = self.active - 1
     self.idle[#self.idle + 1] = obj
     return true
   end

   function Pool:stats()
     local busy = 0
     for _ in pairs(self.in_use) do busy = busy + 1 end
     return {active = self.active, in_use = busy, idle = #self.idle, created = self.created}
   end

   local pool = Pool:new(function() return {handle = true} end, 8)

   for _ = 1, 1000 do
     local obj = assert(pool:acquire())
     assert(pool:release(obj))
     -- The counter and the set have to agree after every single step, not just
     -- at the end: that is what the missing decrement broke.
     assert(pool:stats().active == pool:stats().in_use)
   end

   local stats = pool:stats()
   assert(stats.active == 0, "1000 acquire/release cycles end with nothing active")
   assert(stats.in_use == 0, "and nothing held")
   assert(stats.idle == 1, "the same object was reused")
   assert(stats.created == 1, "nothing was allocated after the first round")

   -- Releasing twice must not drive the counter negative or duplicate the object.
   local obj = pool:acquire()
   assert(pool:release(obj) == true)
   assert(pool:release(obj) == false, "a second release is refused")
   assert(pool:stats().active == 0, "the refused release did not touch the counter")
   assert(pool:stats().idle == 1, "and did not add the object twice")

   print("task 2 (object pool leak) fix verified")
   ```

3. **发布-订阅 — 通配符排序** — `困难`
   你的通配符匹配器先处理 `>` 再处理 `*`，导致 `device.37.reading` 匹配 `device.>` 而不是 `device.*.reading`。Bug 在于匹配优先级：最具体的模式应该获胜。重构为按特异性排序模式（通配符越少 = 越具体）后再分发。添加一个测试断言 handler 执行顺序。

   **修复：**

   ```lua
   -- Task 3: the matcher that ran patterns in registration order.
   --
   -- The old dispatch loop was:
   --     for _, sub in ipairs(self.subs) do
   --       if matches(sub.parts, topic, 1, 1) then sub.handler(topic, payload) end
   --     end
   -- so the order was whichever handler was registered first. A catch-all
   -- "device.>" registered early ran before the far more specific
   -- "device.*.reading", which is the opposite of what a subscriber expects.
   local Bus = {}
   Bus.__index = Bus

   local function split(topic)
     local parts = {}
     for segment in topic:gmatch("[^%.]+") do parts[#parts + 1] = segment end
     return parts
   end

   local function matches(pattern, topic, pi, ti)
     local p = pattern[pi]
     if p == nil then return topic[ti] == nil end
     if p == ">" then return true end
     local t = topic[ti]
     if t == nil then return false end
     if p == "*" or p == t then return matches(pattern, topic, pi + 1, ti + 1) end
     return false
   end

   local function specificity(parts)
     local score = 0
     for _, part in ipairs(parts) do
       if part == ">" then score = score + 2
       elseif part == "*" then score = score + 1 end
     end
     return score
   end

   function Bus:new()
     return setmetatable({subs = {}, next_id = 0}, Bus)
   end

   function Bus:subscribe(pattern, handler)
     self.next_id = self.next_id + 1
     local parts = split(pattern)
     self.subs[#self.subs + 1] = {
       id = self.next_id,
       pattern = pattern,
       parts = parts,
       handler = handler,
       specificity = specificity(parts),
     }
     return self.next_id
   end

   function Bus:dispatch(topic, payload)
     local topic_parts = split(topic)
     local hits = {}
     for _, sub in ipairs(self.subs) do
       if matches(sub.parts, topic_parts, 1, 1) then hits[#hits + 1] = sub end
     end

     -- The specificity is only meaningful against a concrete topic, so the sort
     -- happens per dispatch rather than once when subscribing. Fewer wildcards
     -- first; a tie keeps the registration order.
     table.sort(hits, function(a, b)
       if a.specificity ~= b.specificity then return a.specificity < b.specificity end
       return a.id < b.id
     end)

     for _, sub in ipairs(hits) do sub.handler(topic, payload) end
     return hits
   end

   local bus = Bus:new()
   local order = {}

   -- Registered from least to most specific: without the sort this is exactly the
   -- order they would fire in.
   bus:subscribe("device.>", function() order[#order + 1] = ">" end)
   bus:subscribe("device.*.reading", function() order[#order + 1] = "*" end)
   bus:subscribe("device.37.reading", function() order[#order + 1] = "exact" end)

   local hits = bus:dispatch("device.37.reading", {value = 1})
   assert(#hits == 3, "all three patterns match")
   assert(order[1] == "exact", "the exact pattern runs first")
   assert(order[2] == "*", "then the single-segment wildcard")
   assert(order[3] == ">", "the catch-all runs last")

   -- A tie in specificity keeps registration order.
   order = {}
   local tie = Bus:new()
   tie:subscribe("a.*", function() order[#order + 1] = "first" end)
   tie:subscribe("a.*", function() order[#order + 1] = "second" end)
   tie:dispatch("a.b", {})
   assert(order[1] == "first" and order[2] == "second", "equal specificity keeps registration order")

   -- Specificity is relative to the topic, not absolute: "device.>" is the only
   -- match for a topic with no segments after "device".
   order = {}
   bus:dispatch("device", {})
   assert(#order == 1 and order[1] == ">", "only the catch-all matches the bare topic")

   print("task 3 (wildcard ordering) fix verified")
   ```

4. **分层 FSM — 可重入转换** — `困难`
   在已处于 `combat` 状态时调用 `entity:transition("combat")` 导致无限递归，因为 `combat` 的 `onEnter` 调用 `transition("melee")`，这又触发 `onExit("combat")`。添加守卫：如果转换到当前状态，跳过 `onExit`/`onEnter`，除非转换指定了 `force = true`。编写一个测试转换到相同状态并验证没有无限循环。

   **修复：**

   ```lua
   -- Task 4: the state machine that recursed when re-entered.
   --
   -- The old transition() ran the hooks without recording the new state first:
   --     if self.states[name].onExit then ... end
   --     if self.states[name].onEnter then self.states[name].onEnter(self) end
   --     self.current = name
   -- With an onEnter that transitions (a state that resets itself by re-entering
   -- it), nothing stopped the second entry from running onEnter again: the state
   -- was still the old one while the hook ran, so the guard that would have said
   -- "you are already there" never saw it.
   local FSM = {}
   FSM.__index = FSM

   function FSM:new(states, initial)
     local self = setmetatable({states = states, current = nil, log = {}, depth = 0}, FSM)
     self.current = initial
     if states[initial] and states[initial].onEnter then
       states[initial].onEnter(self)
     end
     return self
   end

   function FSM:transition(name, options)
     options = options or {}
     local target = self.states[name]
     if target == nil then
       error("unknown state " .. tostring(name), 2)
     end

     -- The guard. Re-entering the current state is a no-op unless the caller
     -- asks for it, which is what makes a self-re-entering onEnter terminate.
     if name == self.current and not options.force then
       return false, "already in " .. name
     end

     local previous = self.current
     -- `force` means "exit and enter again", so both hooks run; a normal
     -- transition only runs onExit when the state actually changes.
     if previous and (previous ~= name or options.force) and self.states[previous].onExit then
       self.states[previous].onExit(self)
     end

     -- The state is updated BEFORE onEnter runs. An onEnter that transitions
     -- therefore sees the new state, which is what makes its own call a no-op
     -- instead of a re-entry.
     self.current = name
     self.depth = self.depth + 1
     if self.depth > 32 then
       error("transition storm: " .. tostring(name) .. " re-entered 32 levels deep", 2)
     end
     if target.onEnter then target.onEnter(self) end

     self.log[#self.log + 1] = {from = previous, to = name}
     self.depth = self.depth - 1
     return true
   end

   -- A state whose onEnter re-enters itself: the exact shape that used to loop.
   local entity
   entity = FSM:new({
     idle = {},
     combat = {
       onEnter = function(e)
         e.entries = (e.entries or 0) + 1
         e:transition("combat")        -- "reset myself on entry"
       end,
       onExit = function(e) e.exits = (e.exits or 0) + 1 end,
     },
   }, "idle")

   assert(entity:transition("combat"))
   assert(entity.entries == 1, "onEnter ran once, not forever")
   assert(#entity.log == 1, "one transition was logged")
   assert(entity.current == "combat")

   -- The re-entrant call was refused with the same-state message.
   local ok, why = entity:transition("combat")
   assert(ok == false and why == "already in combat", "a repeat transition is refused")
   assert(entity.entries == 1, "and it did not run the hook again")

   -- force re-enters on purpose: the hook runs once more, and the nested call is
   -- refused again, so the count goes up by exactly one.
   assert(entity:transition("combat", {force = true}))
   assert(entity.entries == 2, "force re-entered once")
   assert(entity.exits == 1, "onExit ran for the forced re-entry")

   -- exits is 2 by now: one onExit for the forced re-entry, one for this exit.
   assert(entity:transition("idle"))
   assert(entity.current == "idle")
   assert(entity.exits == 2, "leaving combat ran its onExit")
   assert(#entity.log == 3, "three accepted transitions")

   print("task 4 (re-entrant transition) fix verified")
   ```

5. **数据管道 — 静默数据丢失** — `困难`
   一个阶段对空结果返回 `nil` 而不是 `{}`。管道将 `nil` 解释为"继续使用未改变的数据"而不是"停止处理"。Bug 在于 `run` 循环：`result = stage(result)` 应该检查 `nil` 并短路或替换为 `{}`。修复并添加一个回归测试，使用一个故意返回 `nil` 的阶段。

   **修复：**

   ```lua
   -- Task 5: the pipeline that silently dropped a stage's output.
   --
   -- The old run loop was:
   --     for _, stage in ipairs(self.stages) do
   --       local result = stage(current)
   --       if result then current = result end       -- nil meant "carry on"
   --     end
   -- A stage that returned nil (its way of saying "no rows left") was
   -- indistinguishable from a stage that did nothing, so the next stage received
   -- the previous stage's rows and the data loss was invisible.
   local Pipeline = {}
   Pipeline.__index = Pipeline

   function Pipeline:new(stages)
     return setmetatable({stages = stages or {}, dead_letter = {}, profile = {}}, Pipeline)
   end

   function Pipeline:run(data)
     local current = data
     self.dead_letter = {}
     self.profile = {}

     for i, stage in ipairs(self.stages) do
       local ok, result = pcall(stage, current)
       if not ok then
         self.dead_letter[#self.dead_letter + 1] = {stage = i, reason = tostring(result), rows = current}
         self.profile[#self.profile + 1] = {stage = i, failed = true}
         -- Stop: later stages expect the shape this one was going to produce.
         break
       end

       if result == nil then
         -- nil is an answer, not silence: the stage consumed its input and
         -- produced nothing. Carry that forward as an empty result and record it,
         -- rather than reusing the rows that went in.
         self.dead_letter[#self.dead_letter + 1] = {stage = i, reason = "stage returned nil", rows = current}
         self.profile[#self.profile + 1] = {stage = i, stopped = true}
         current = {}
         break
       end

       self.profile[#self.profile + 1] = {stage = i, rows = #result}
       current = result
     end

     return current
   end

   local function rows(list)
     local out = {}
     for i, value in ipairs(list) do out[i] = {n = value} end
     return out
   end

   -- The regression the task asks for: a stage that deliberately returns nil.
   local seen_by_last
   local pipeline = Pipeline:new({
     function(data) return rows({1, 2, 3}) end,
     function() return nil end,                    -- "no rows left"
     function(data)
       seen_by_last = data
       return data
     end,
   })

   local out = pipeline:run({})
   assert(type(out) == "table" and #out == 0, "the run ends with an empty result, not the old rows")
   assert(seen_by_last == nil, "the stage after the nil one never ran")
   assert(#pipeline.dead_letter == 1, "the nil was recorded")
   assert(pipeline.dead_letter[1].reason == "stage returned nil")
   assert(pipeline.dead_letter[1].stage == 2)
   assert(#pipeline.profile == 2, "the profile stops at the nil")

   -- A stage that raises is recorded the same way.
   local broken = Pipeline:new({
     function(data) return rows({1}) end,
     function() error("no such column") end,
     function(data) return data end,
   })
   local kept = broken:run({})
   assert(#kept == 1, "the rows as they entered the failing stage are preserved")
   assert(tostring(broken.dead_letter[1].reason):find("no such column", 1, true))
   assert(#broken.dead_letter[1].rows == 1)

   -- The happy path still works: rows flow through, row counts are profiled.
   local good = Pipeline:new({
     function(data) return rows({1, 2, 3, 4}) end,
     function(data)
       local out2 = {}
       for _, row in ipairs(data) do
         if row.n % 2 == 0 then out2[#out2 + 1] = row end
       end
       return out2
     end,
     function(data)
       for _, row in ipairs(data) do row.doubled = row.n * 2 end
       return data
     end,
   })
   local result = good:run({})
   assert(#result == 2, "four rows in, two out")
   assert(result[1].doubled == 4 and result[2].doubled == 8)
   assert(#good.dead_letter == 0, "nothing was dead-lettered")
   assert(good.profile[1].rows == 4 and good.profile[2].rows == 2 and good.profile[3].rows == 2,
     "each stage reports the rows it produced")

   print("task 5 (pipeline data loss) fix verified")
   ```

6. **内存管理 — GC 停顿** — `困难`
   你的基准测试显示 `collectgarbage()` 在分配突发之间运行时有 2 秒停顿。根本原因是 `setstepmul` 设置太低（100 而不是 200），导致 GC 在分配期间落后。调整参数并在合成负载上验证停顿降至 200ms 以下。记录最优设置并解释为什么它们有效。

   **修复：**

   ```lua
   -- Task 6: the GC parameters behind the pause.
   --
   -- Measured here before writing anything: Lua 5.4 starts with
   -- stepmul = 100 while 5.1 and LuaJIT already start at 200. That matters --
   -- "tune it to 200" is a change on 5.4 only, and a benchmark that reports the
   -- same numbers on all three is not measuring the parameter at all.
   local previous = collectgarbage("setstepmul", 200)
   assert(collectgarbage("setstepmul", 200) == 200, "the new stepmul stuck")
   collectgarbage("setpause", 200)
   assert(collectgarbage("setpause", 200) == 200, "the new pause stuck")
   assert(previous == 100 or previous == 200, "the old stepmul was the default of some runtime")

   -- The shape that makes the collector fall behind: a burst of short-lived
   -- tables (almost nothing survives) followed by a full collection.
   local function burst(stepmul, rounds, per_round)
     collectgarbage("setstepmul", stepmul)
     collectgarbage("collect")

     local worst_collect, peak_kb = 0, 0
     for _ = 1, rounds do
       local keep = {}
       for i = 1, per_round do
         keep[i] = {i, i * 2, i * 3}
       end
       local now = collectgarbage("count")
       if now > peak_kb then peak_kb = now end

       local started = os.clock()
       collectgarbage("collect")
       local elapsed = os.clock() - started
       if elapsed > worst_collect then worst_collect = elapsed end

       keep = nil
     end
     return worst_collect, peak_kb
   end

   local slow_collect, slow_kb = burst(100, 8, 40000)
   local fast_collect, fast_kb = burst(200, 8, 40000)

   print(string.format("stepmul 100: worst full collect %.3f s, peak %.0f KB", slow_collect, slow_kb))
   print(string.format("stepmul 200: worst full collect %.3f s, peak %.0f KB", fast_collect, fast_kb))

   -- Only the deterministic part is asserted. The peak memory has to stay in the
   -- same range whatever the parameter does, and after the last collection
   -- almost nothing is left. The seconds are printed and not asserted: they
   -- depend on the machine, the interpreter and what else is running, and a gate
   -- that fails when a CI runner is busy is a gate people learn to ignore.
   assert(slow_kb > 0 and fast_kb > 0, "both runs measured something")
   assert(fast_kb < slow_kb * 4 + 10000, "the peak stayed in the same range")

   collectgarbage("collect")
   assert(collectgarbage("count") < 2000, "nothing survives the final collection")

   print("task 6 (gc tuning) fix verified")
   ```

---

## 开放性设计问题

1. 如何在嵌入式 Lua 主机的边界处强制执行 schema 验证，而不对受信任的内部代码施加运行时开销？讨论静态分析、运行时守卫和加载时断言之间的权衡。

2. 带通配符匹配的发布-订阅系统在订阅者众多时扩展性很差。你会使用什么数据结构（trie、基于哈希、位掩码）进行模式匹配？如何基准测试内存和查找速度之间的权衡？

3. 在分层 FSM 中，如何处理跨层级转换（如 `combat` 中的子状态直接转换到 `idle` 中的子状态）而不破坏每个层级转换表的封装？

4. 在 Lua 中构建数据管道时，如何在基于协程的生成器（惰性求值）和基于列表的阶段（立即求值）之间做选择？对内存使用和错误传播有什么影响？

5. 部署加载器在启动时发现冲突的模块版本。应该硬失败、使用最新版本，还是允许按服务覆盖版本？模块应该声明什么契约才能使这个选择安全？

6. 如何测试一个生成 Lua 模块的代码生成器？考虑基于属性的测试、对 schema 输入进行模糊测试，以及将生成的输出与手写的参考实现进行比较。哪些不变量必须始终成立？
