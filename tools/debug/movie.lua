-- Shoot chosen movie pictures, by the frame number english.asm draws on.
--   emu.py CUE --debugger --script tools/debug/movie.lua --var "PICTURES={[1030]=true}" [--var MOVIE=3]
-- MOVIE plays that movie (1-21) in place of the next one the game starts, from a cold boot the opening.
local mem = PCSX.getMemPtr()
local function u32(a) a = a % 0x200000; return mem[a] + mem[a+1]*256 + mem[a+2]*65536 + mem[a+3]*16777216 end
local due, swapped = {}, false
L.on_exec(0x8003b114, function()
  L.log(string.format("MOVIE %d frame %d", PCSX.getRegisters().GPR.n.a0, L.frame))
  if MOVIE and not swapped then
    swapped = true
    local r = PCSX.getRegisters().GPR.n
    r.a0, r.a1, r.a2 = MOVIE, u32(0x8004fe54 + 4 * MOVIE) + 0x4198, u32(0x8004fc74 + 4 * MOVIE) - 5
  end
end)
L.on_exec(0x8003b6d0, function()
  local picture = u32(u32(0x80076118 - 0x7ec8) + 8) - 2
  local movie = PCSX.getRegisters().GPR.n.s0
  if PICTURES[picture] then
    due[L.frame + 2] = string.format("m%02d_%04d.png", movie, picture)
    L.log(string.format("PICTURE %d movie %d frame %d", picture, movie, L.frame))
  end
end)
L.on_frame(function(n)
  if due[n] then L.shot(due[n]) end
end)
