-- Recon: every DATA.DAT load and scene change. emu.py ... --debugger --script tools/debug/probe_load.lua
local mem = PCSX.getMemPtr()
local function r(i) return PCSX.getRegisters().GPR.n[i] % 2^32 end
local function u16(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 end
L.on_exec(0x80037E20, function()
  L.log(string.format("f%d load group=%d index=%d dest=%08X ra=%08X", L.frame, r("a1"), r("a2"), r("a0"), r("ra")))
end)
L.on_exec(0x800162CC, function()
  local a, t = r("a0"), {}
  for i = 0, 7 do t[#t + 1] = string.format("%04X", u16(a + 2 * i)) end
  L.log(string.format("f%d scene ra=%08X rec=%s", L.frame, r("ra"), table.concat(t, " ")))
end)
