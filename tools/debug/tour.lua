-- Text tour, loaded after warp.lua: draw every message, page and choice of the warped scenario through the game's own
-- box and shoot each one. tools/tour.py writes the plan and reads the log.
--   PLAN='<absolute path>'  one message per line, offsets in the rebuilt script (hex): 0E, then its text rows as
--                           start-end (a trailing + = the next row continues on the same screen), then @04 for a
--                           choice and =start for each of its options
--   CH_ID=<scenario>        high half of the logged addresses
-- Shots: pNNNN.png in plan order. Log: TEXT <address> when the game draws a row's first letter, PAGE <n> <message>,
-- CHOICE <n> <message>, TOUR_DONE <pages>.
local mem = PCSX.getMemPtr()
local BUF = 0x07C954
local SCRATCH = 0x06A000            -- unused kanji bitmaps (docs/re/text.md): holds one page wait
local OPEN = SCRATCH + 4             -- and the command that opens the text window (flag 0x801DE5AC)
local plan, starts = {}, {}
for line in assert(io.open(PLAN)):lines() do
  local item = {rows = {}}
  for w in line:gmatch("%S+") do
    local a, b, more = w:match("^(%x+)%-(%x+)(%+?)$")
    if a then
      item.rows[#item.rows + 1] = {tonumber(a, 16), tonumber(b, 16), more == "+"}
      starts[tonumber(a, 16)] = true
    elseif w:sub(1, 1) == "@" then
      item.choice = tonumber(w:sub(2), 16)
    elseif w:sub(1, 1) == "=" then
      starts[tonumber(w:sub(2), 16)] = true
    else
      item.message = tonumber(w, 16)
    end
  end
  plan[#plan + 1] = item
end

local at, k, phase, item = 0, 0, "idle", nil
local pages, shot_at, press_at, give_up, waiting_at = 0, nil, nil, nil, nil
TOURING = false                     -- warp.lua stops mashing once this is set

local function regs() return PCSX.getRegisters().GPR.n end
local function go(address)          -- physical address: the next command the interpreter reads
  local r = regs()
  r.v1 = 0x80000000 + address
  local s4 = r.s4 % 0x200000
  for i = 0, 3 do mem[s4 + i] = math.floor((0x80000000 + address) / 256 ^ i) % 256 end
  return address
end
local function stop_here(kind, p, delay)   -- the game waits for a button at p: shoot, then press
  L.log(string.format("%s %d %X", kind, pages + 1, item.message))
  waiting_at, shot_at = p, L.frame + delay
end
local function next_item()
  at, k = at + 1, 0
  item = plan[at]
  if not item then
    phase = "done"
    L.log("TOUR_DONE " .. pages)
    return L.stop()
  end
  phase = "message"
  return go(BUF + item.message)
end
local function advance()            -- after the message command or a page wait: the next row, choice or message
  if k < #item.rows then
    k, phase = k + 1, "text"
    return go(BUF + item.rows[k][1])
  elseif item.choice then
    phase = "choice"
    return go(BUF + item.choice)
  end
  return next_item()
end

L.on_exec(0x80011E18, function()    -- the interpreter reads the command at v1
  if phase == "done" then return end
  local p = regs().v1 % 0x200000
  if press_at and p ~= waiting_at then press_at = nil end  -- the button was taken
  if phase == "idle" then
    -- the scenario's first message, the end of its opening event (it opens with the player walking), or its fight (0A)
    if not WARPED or not (mem[p] == 0x0E or mem[p] == 0xFF or mem[p] == 0x0A) then return end
    TOURING = true
    mem[SCRATCH], mem[OPEN] = 0x0C, 0xFC
    p = next_item()
  elseif phase == "message" and p == BUF + item.message + 3 and mem[0x1DE5AC] == 0 then
    p = go(OPEN)
  elseif phase == "message" and (p == BUF + item.message + 3 or p == OPEN + 1) or phase == "waiting" and p ~= waiting_at then
    p = advance()
  elseif phase == "chosen" and p ~= waiting_at then
    p = next_item()
  end
  if phase == "text" then
    mem[regs().s4 % 0x200000 + 0x46] = 1   -- the game's own skip flag (0x800143B0): the whole page in one frame
    local row = item.rows[k]
    if p == BUF + row[2] then
      if row[3] then
        k = k + 1
        p = go(BUF + item.rows[k][1])
      elseif p == BUF + (item.choice or 0) then
        phase = "choice"
      else
        if mem[p] ~= 0x0C then p = go(SCRATCH) end
        phase = "waiting"
      end
    end
  end
  if phase == "choice" then
    phase = "chosen"
    stop_here("CHOICE", p, 120)
  elseif (phase == "text" or phase == "waiting") and mem[p] == 0x0C then
    stop_here("PAGE", p, 12)
  end
end)

local function drawn()              -- a2 = the letters about to be drawn (dialogue, options)
  local a = regs().a2 % 0x200000 - BUF
  for start = a, a - 6, -1 do       -- a row can open with colour and speed codes
    if starts[start] then
      starts[start] = nil
      return L.log(string.format("TEXT %X", CH_ID * 0x10000 + start))
    end
  end
end
L.on_exec(0x8001434C, drawn)
L.on_exec(0x8001768C, drawn)

L.on_frame(function(n)
  if phase == "idle" and n > 8000 then error("tour.lua: the scenario never drew a message") end
  if shot_at and n >= shot_at then
    pages, shot_at = pages + 1, nil
    L.shot(string.format("p%04d.png", pages))
    press_at, give_up = n + 2, n + 600
  elseif press_at and n >= press_at then
    if n >= give_up then error(string.format("tour.lua: page %d does not close", pages)) end
    L.press("circle", 4)
    press_at = n + 24               -- a press can be missed: again until the interpreter moves on
  end
end)
