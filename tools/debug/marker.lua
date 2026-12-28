-- PCSX-Redux, after warp.lua. Log unique menu draws and exercise the game's save opcode.
local ram = PCSX.getMemPtr()
local function regs() return PCSX.getRegisters().GPR.n end
local seen = {}
local shots = {}
local names = {
  [0x8004e314]="prompt", [0x8006d038]="confirm", [0x8006d078]="card",
  [0x8006d0cc]="overwrite", [0x8006d7d0]="progress", [0x8006dc53]="chapter",
  [0x8006d383]="item", [0x8006e094]="chapter34"
}
L.on_exec(0x800116cc, function()
  local r = regs()
  local key = string.format("%x %x %d,%d x%d", r.ra, r.a2, r.a0, r.a1, r.a3)
  if not seen[key] then
    L.log("UI " .. key .. " frame " .. L.frame)
    seen[key] = true
  end
  local name = names[tonumber(r.a2)]
  if name and not shots[name] then
    shots[name] = L.frame + 9
  end
end)
L.on_frame(function(n)
  for name, frame in pairs(shots) do
    if frame == n then L.shot(name) end
  end
end)
-- The next 34 records have the same stride. Prove their fit in the save list
-- using the first chapter index on a separate run, without modifying card data.
L.on_exec(0x800464a0, function()
  if CHAPTER then regs().s1 = CHAPTER == 1 and 35 or CHAPTER end  -- CHAPTER=68: record 34
end)
-- Allow a two-page message to advance naturally while warp.lua waits for its last page.
local nextpage
if FIRST_PAGE then
  L.on_exec(0x80011e18, function()
    if not nextpage and regs().v1 % 0x200000 == 0x7c954 + FIRST_PAGE then nextpage = L.frame + 30 end
  end)
  L.on_frame(function(n)
    if nextpage == n then
      L.shot("first")
      L.press("circle", 6)
    end
  end)
end
-- TITLE: save as slot C, episode 12, to prove where the card title's slot letter and both digits land.
if TITLE then
  -- second byte of full-width C, on whichever of the two slot branches runs
  L.on_exec(0x80048020, function() regs().v0 = 0x62 end)
  L.on_exec(0x8004802c, function() regs().v0 = 0x62 end)
  L.on_exec(0x80048050, function() regs().v1 = 12 end)    -- the episode, just loaded
end
local started
L.on_exec(0x80017654, function()
  L.log("Option frame " .. L.frame)
end)
if SAVE then
  L.on_exec(0x80011e18, function()
    local p = regs().v1 % 0x200000
    if not started and ram[p] == 14 and L.frame > 1500 then
      started = true
      ram[p], ram[p+1], ram[p+2] = 0x39, 2, 0
      L.log("SAVE frame " .. L.frame)
    end
  end)
end
