-- Menu tour, loaded after warp.lua (tools/tour_screens.py runs it). Every system text through the game's own screens.
--   MENU='save'    from the first message of s01: save to an empty card, then over that save. Prompts, slot list, save
--                  list, overwrite question. CHAPTER=n: story variable 100, the chapter the save names.
--   MENU='load'    no SCENE: the title screen, LOAD, the first save, and what the game opens with (the recap).
--   MENU='labels'  the save list, the title of the first save forced to records FROM..TO of the EXE's progress and
--                  chapter labels. Needs a card with a save.
--   MENU='messages'  the save list, its prompt replaced by card message FROM..TO, for memory card slot SLOT (0, 1).
--   MENU='items'   the item menu (s10_menu) holding items FROM..TO, the cursor moved over each one.
-- Log: TEXT <EXE file offset + 0x1000000> the first time a string is drawn, UI <shot> <offset> <x> <y> <colour> for
-- every string drawn lately when a shot is taken.
local ram = PCSX.getMemPtr()
local function regs() return PCSX.getRegisters().GPR.n end
local OWNED = 0x1DFD7C              -- one count per item record
local SLOT_AT = 0x6E218             -- gp - 0x7F00: the card slot the messages name
local CHAPTER_AT = 0x1DF97C         -- story variable 100
local seen, screen, due, index = {}, {}, {}, FROM or 0

local function later(n, fn) due[#due + 1] = {L.frame + n, fn} end
local taken = {}
local function shoot(name)            -- again under the same name (a press the game missed): name-2, name-3
  taken[name] = (taken[name] or 0) + 1
  if taken[name] > 1 then name = name .. "-" .. taken[name] end
  L.shot(name)
  for _, d in pairs(screen) do
    if d[1] >= L.frame - 60 then L.log(string.format("UI %s %X %d %d %d", name, d[2], d[3], d[4], d[5])) end
  end
end
local busy, stepping = false, false
local function step(delay, fn)      -- one pending action at a time
  if busy then return end
  busy = true
  later(delay, function() busy = false; fn() end)
end
local function press_after(delay, key, name)
  step(delay, function()
    if name then shoot(name) end
    L.press(key, 5)
  end)
end

-- What to do when a string comes up: offset -> function
local on = {}
if MENU == "save" then
  on[0x3EB14] = function() press_after(30, "circle", "vibration") end
  on[0x5D838] = function() press_after(10, "circle", "confirm") end
  on[0x5D860] = function() step(40, function() shoot("format"); L.stop() end) end  -- a card that isn't formatted
  on[0x5D878] = function() press_after(30, "circle", "slot") end
  on[0x5D894] = function() press_after(40, "circle", "list") end
  on[0x5D8CC] = function() step(40, function() shoot("replace"); L.stop() end) end
elseif MENU == "load" then
  local title
  L.on_exec(0x80037E20, function()  -- the title screen's pictures: DATA.DAT group 6 chunk 2
    if regs().a1 == 6 and regs().a2 == 2 and not title then
      title = L.frame
      later(700, function() L.shot("title_load"); L.press("right", 5) end)  -- a card with a save: LOAD comes first
      later(760, function() L.shot("title_start"); L.press("left", 5) end)
      later(820, function() L.press("circle", 5) end)
    end
  end)
  L.on_frame(function(n)            -- skip the logos and the opening movie, which comes after that load
    if (not title or n < title + 400) and n % 60 == 0 then L.press("circle", 6) end
  end)
  on[0x5D878] = function() press_after(30, "circle", "load_slot") end
  on[0x5D894] = function() press_after(40, "circle", "load_list") end
elseif MENU == "labels" or MENU == "messages" then
  on[0x5D838] = function() press_after(20, "circle") end
  on[0x5D878] = on[0x5D838]
  -- The list is drawn anew every frame: stay on it and change what it draws.
  on[0x5D894] = function()
    if stepping then return end
    stepping, TOURING = true, true  -- TOURING: warp.lua stops pressing circle
    if MENU == "messages" then      -- the call that draws this prompt now draws card message a0
      local call = (regs().ra - 8) % 0x200000
      for i, byte in ipairs({0x4E, 0x1B, 0x01, 0x0C}) do ram[call + i - 1] = byte end  -- jal 0x80046D38
      PCSX.invalidateCache()
    end
    local function next_one()
      shoot(string.format("%s%02d", MENU == "labels" and "label" or "message" .. SLOT + 1 .. "_", index))
      index, screen = index + 1, {}
      if index > TO then return L.stop() end
      later(14, next_one)           -- redraws come 2 to 9 frames apart
    end
    later(60, next_one)             -- the list has faded in
  end
end

L.on_exec(0x800116CC, function()    -- draws string a2 at a0, a1; colour at 16(sp)
  local r = regs()
  local offset = r.a2 % 0x200000 - 0xF800
  if not seen[offset] then
    seen[offset] = true
    L.log(string.format("TEXT %X", 0x1000000 + offset))
  end
  screen[r.a1 % 256 * 256 + r.a0 % 256] = {L.frame, offset, r.a0, r.a1, ram[r.sp % 0x200000 + 16]}
  if on[offset] then on[offset]() end
end)

if MENU == "labels" then
  L.on_exec(0x800464A0, function() regs().s1 = index end)
elseif MENU == "messages" then
  L.on_exec(0x80046D38, function()  -- a0 = message number
    if not stepping then return end
    regs().a0 = index
    local slot = ram[SLOT_AT]
    ram[SLOT_AT] = SLOT
    later(0, function() ram[SLOT_AT] = slot end)
  end)
end

if MENU ~= "items" and MENU ~= "load" then  -- open the save screen from the first message (op 39 02 00)
  local started
  L.on_exec(0x80011E18, function()
    local p = regs().v1 % 0x200000
    if not started and WARPED and ram[p] == 14 then
      started, TOURING = true, true
      for i = 0, 5, 3 do ram[p + i], ram[p + i + 1], ram[p + i + 2] = 0x39, 2, 0 end  -- and once more
      if CHAPTER then ram[CHAPTER_AT] = CHAPTER end
    end
  end)
end

L.on_frame(function(n)
  for i = #due, 1, -1 do
    if n >= due[i][1] then table.remove(due, i)[2]() end
  end
  if MENU == "items" then
    if n == 7250 then
      for i = 1, 63 do ram[OWNED + i] = (i >= FROM and i <= TO) and 1 or 0 end
    end
    local k = n - 7440
    if k >= 0 and k % 32 == 0 then
      k = k / 32
      if k > 0 then
        shoot(string.format("item%02d", FROM + k - 1))
        if FROM + k > TO then return L.stop() end
      end
      if k > 0 then L.press(k % 6 == 0 and "down" or math.floor(k / 6) % 2 == 0 and "right" or "left", 5) end
    end
  end
end)
