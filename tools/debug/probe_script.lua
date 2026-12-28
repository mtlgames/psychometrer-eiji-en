-- Recon: script VM bases at the jump handler and the text step. emu.py ... --debugger --script this
local function r(i) return PCSX.getRegisters().GPR.n[i] % 2^32 end
local mem = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x200000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
local n = 0
L.on_exec(0x80011e14, function()  -- dispatch (delay slot reads the opcode from v1)
  n = n + 1
  if n % 40 ~= 1 or n > 400 then return end
  local gp, sp = r("gp"), u32(r("s4"))
  L.log(string.format("f%d gp=%08X ptr=%08X tbl=%08X base=%08X 7f90=%08X 7f84=%08X 7f40=%08X", L.frame, gp, sp,
    u32(gp - 0x7f8c), u32(gp - 0x7f88), u32(gp - 0x7f90), u32(gp - 0x7f84), u32(gp - 0x7f40)))
end)
