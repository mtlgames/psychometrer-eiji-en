-- Recon: which draw routine gets each character. emu.py ... --debugger --script tools/debug/probe_text.lua
-- 80039D70: a2 = string pointer. 8003A480: a0 = SJIS code, ra = caller.
local seen = {}
local function r(i) return PCSX.getRegisters().GPR.n[i] % 2^32 end
local function once(key, s) if not seen[key] then seen[key] = true; L.log(s) end end
L.on_exec(0x80039D78, function()
  local p, ra = r("a2"), r("ra")
  once("s" .. p, string.format("f%d draw39d70 ra=%08X a2=%08X", L.frame, ra, p))
end)
L.on_exec(0x8003A480, function()
  local ra, c = r("ra"), r("a0")
  once("g" .. ra, string.format("f%d sjis2idx ra=%08X a0=%04X", L.frame, ra, c))
end)
