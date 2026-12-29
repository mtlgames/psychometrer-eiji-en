-- Debug warp: from a cold boot, swap the scenario number the game is about to load (docs/re/text.md "Scenes").
--   emu.py CUE --out work/qa/warp --debugger --script tools/debug/warp.lua --var "SCENE='s10'" \
--     --var "MASH=60" --var "MASH_KEY='circle'" --frames 9000 --sheet
-- SCENE: s00..s35 (DATA.DAT group 4 chunk = one scenario script). CH=N overrides the number.
local RECORD = 0x1D9EE8        -- scenario record; +0xE = scenario being loaded, +0x20 = count of scenarios
local mem = PCSX.getMemPtr()
local menu = SCENE and SCENE:match("_menu$")   -- sNN_menu: play to the field, then open the item menu (triangle)
local ch = CH or (SCENE and tonumber((SCENE:gsub("_menu$", "")):match("^s(%d+)$")))
if SCENE and SCENE ~= "" and not ch then error("warp.lua: no scene " .. SCENE) end
-- circle every 60 frames passes prompts, the title, movies and dialogue (scene_states.py can't pass --mash)
local press = ch and not NOMASH

local warped = false
if ch then
  -- 0x8002259C(record, scenario): loads group 4 chunk `scenario` (the boot passes 1)
  L.on_exec(0x8002259C, function()
    if warped then return end
    warped, WARPED = true, true        -- WARPED and TOURING: shared with tour.lua
    PCSX.getRegisters().GPR.n.a1 = ch
    mem[RECORD + 0x20], mem[RECORD + 0x21] = ch, 0
    L.log("WARP " .. SCENE .. " frame " .. L.frame)
  end)
end
-- s00 is the city map's script (scene.lua's CODE='2B 00 00' opens the map itself). On the map it plays the recap of the
-- chapter in story variable 100: RECAP=2,3,6,8,9,11-13,15,17-21,23. A plain warp into s00 stays black without one.
if ch == 0 or RECAP then
  L.on_exec(0x800129F8, function() mem[0x1DF97C] = RECAP or 6 end)  -- op 15, a test of story variables
end

-- String viewer: VIEW='0x1234,0x2000' (offsets of message ops 0x0E in the warped scenario's script buffer, see
-- tools/strings.py). The game's next message is swapped for each one in turn, drawn by its own box and shot as
-- v<offset>.png when it waits for a button.
local BUF = 0x07C954             -- script buffer (file chunk + 0x10220)
local targets, ti, stop_at, shot_at, seen = {}, 0, nil, nil, false
for o in (VIEW or ""):gmatch("[^,]+") do targets[#targets + 1] = assert(tonumber(o), "warp.lua: bad VIEW " .. o) end
-- Optional explicit stop offsets from the rebuilt script, including 04 (choices, last target only).
local stops = {}
for o in (STOPS or ""):gmatch("[^,]+") do stops[#stops + 1] = BUF + assert(tonumber(o)) end

local function end_of(off)      -- address of the 0x0C that closes the message at `off`
  local i = BUF + off + 3
  while mem[i] ~= 0x0C do
    local c = mem[i]
    i = i + ((c >= 0x81 and c <= 0x9F or c >= 0xE0 and c <= 0xEA) and 2 or 1)
    if i > BUF + off + 600 then error(string.format("warp.lua: no 0x0C after message %X", off)) end
  end
  return i
end

if #targets > 0 then
  -- 0x80011E18: the interpreter has v1 = script pointer (also at *s4) and is about to read the opcode
  L.on_exec(0x80011E18, function()
    if not warped then return end
    local r = PCSX.getRegisters().GPR.n
    local p = r.v1 % 0x200000
    if ti == 0 and mem[p] == 0x0E or stop_at and p == stop_at + 1 then
      ti = ti + 1
      if not targets[ti] then
        stop_at = nil
        L.log("VIEW_DONE " .. #targets)
        return
      end
      stop_at, seen = stops[ti] or end_of(targets[ti]), false
      local a = 0x80000000 + BUF + targets[ti]
      r.v1 = a
      local s4 = r.s4 % 0x200000
      for k = 0, 3 do mem[s4 + k] = math.floor(a / 256 ^ k) % 256 end
    elseif p == stop_at and not seen then
      seen, shot_at = true, L.frame + (mem[p] == 4 and 120 or 30)
    end
  end)
end

local last
L.on_frame(function(n)
  if shot_at and n >= shot_at then
    L.shot(string.format("v%05X.png", targets[ti]))
    L.log(string.format("VIEW %X frame %d", targets[ti], n))
    shot_at = nil
    if mem[stop_at] == 4 then
      L.log("CHOICE " .. mem[stop_at + 2])
      L.stop()
    else
      L.press("circle", 6)
    end
  end
  -- in VIEW mode the mashing stops at the first swapped message; the viewer presses after each shot
  if press and n % 60 == 0 and ti == 0 and not TOURING and L.route_done() and not (menu and n > 7000) then L.press("circle", 6) end
  if menu and n == 7300 then L.press("triangle", 8) end
  if SCENE_FLAG then
    local ok = warped and mem[SCENE_FLAG % 0x200000] == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
