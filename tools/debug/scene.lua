-- Loaded after warp.lua: play one event of the warped scenario, or a few commands of our own, and log what is loaded.
--   JUMP=0x7CD         offset in the rebuilt script; the event plays on with circle pressed for it
--   CODE='29 10 00'    script commands (docs/re/text.md "Script interpreter"), then a page wait that is never answered.
--                      29 room door enters a room, 29 FE view changes the camera, 05 00 n shows still n (group 3
--                      chunk), 3E n loads bundle n, 2B 00 00 opens the city map (scenario 0, needs RECAP).
--   STAFF=1            return FF from the interpreter: the game plays the staff roll. Logs where its song starts.
--   EARLY=1            start with the scenario's first command, before any actor stands in the picture. Otherwise with
--                      its first message, the end of its opening event, or its fight.
--   PRESS='600 right,660 right'  presses, in frames after the start
-- Shots: emu.py --shot-every. Log: SCENE frame, LOAD <group> <chunk> frame, SAID <offset> frame.
local mem = PCSX.getMemPtr()
local BUF, SCRATCH = 0x07C954, 0x06A010
local started, over
local function regs() return PCSX.getRegisters().GPR.n end

L.on_exec(0x80011E18, function()
  local r = regs()
  local p = r.v1 % 0x200000
  if started then
    if mem[p] == 0x0E then L.log(string.format("SAID %X frame %d", p - BUF, L.frame)) end
    return
  end
  if not WARPED or not (EARLY or mem[p] == 0x0E or mem[p] == 0xFF or mem[p] == 0x0A) then return end
  started = L.frame
  L.log("SCENE frame " .. L.frame)
  if CODE or PRESS or STAFF then TOURING = true end  -- warp.lua stops pressing circle
  local address = JUMP and BUF + JUMP
  if CODE then
    address = SCRATCH
    local i = 0
    for byte in (CODE .. " 0C"):gmatch("%x%x") do
      mem[SCRATCH + i], i = tonumber(byte, 16), i + 1
    end
  end
  if not address then return end
  r.v1 = 0x80000000 + address
  local s4 = r.s4 % 0x200000
  for i = 0, 3 do mem[s4 + i] = math.floor((0x80000000 + address) / 256 ^ i) % 256 end
end)
if STAFF then
  local function finish()           -- where the scenario loop has the interpreter's result in v0
    if started and not over then
      over = true
      regs().v0 = 0xFF
      L.log("STAFF ROLL frame " .. L.frame)
    end
  end
  for _, at in ipairs({0x800435D8, 0x80043B64, 0x80043C60}) do L.on_exec(at, finish) end
  L.on_exec(0x80022F0C, function()  -- plays the song from the disc's track list: minute, second, frame in BCD
    local at = regs().a1 % 0x200000
    L.log(string.format("SONG %02X:%02X:%02X frame %d", mem[at], mem[at + 1], mem[at + 2], L.frame))
  end)
end
L.on_exec(0x80037E20, function()
  if WARPED then L.log(string.format("LOAD %d %d frame %d", regs().a1, regs().a2, L.frame)) end
end)
local presses = {}
for at, key in (PRESS or ""):gmatch("(%d+) (%w+)") do presses[tonumber(at)] = key end
L.on_frame(function(n)
  local key = started and presses[n - started]
  if key then L.press(key, 5) end
end)
