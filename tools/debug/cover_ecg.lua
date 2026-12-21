-- Fast in-game Sweet ECG (opcode 0xCC) Text Coverage driver for Doki Majo Plus (NDS).
-- Boots cold into sweet_maho (warp.lua) with --debugger, hooks CScriptSetSweetAkujiVoice::Exec
-- at 0x021204E0, feeds every ECG phrase's real NCER cell bytes into 0x02119918, and logs "TEXT <hex_id>".
--
-- COVER_FILE format: hex_id<TAB>cell_hex_bytes

if not COVER_FILE or COVER_FILE == "" then
  error("cover_ecg.lua: set --var COVER_FILE='path/to/ecg.tsv'")
end

local SCRATCH_ECG = 0x023DC000
local ECG_CALL_PC = 0x021204E0

local function peek32(a) return memory.readdwordunsigned(a) end
local function poke(a, v) return memory.writebyte(a, v) end
local function poke32(a, v) return memory.writedword(a, v) end

local function write_hex_bytes(addr, hex)
  local n = 0
  for b in hex:gmatch("%x%x") do
    poke(addr + n, tonumber(b, 16))
    n = n + 1
  end
  return n
end

local entries = {}
for line in io.lines(COVER_FILE) do
  local clean = line:gsub("\r$", "")
  if clean ~= "" and not clean:match("^#") then
    local hid, hx = clean:match("^([^\t]+)\t([^\t]*)$")
    if hid and hx and #hx > 0 then
      entries[#entries + 1] = { hid = hid, hex = hx }
    end
  end
end
if #entries == 0 then error("cover_ecg.lua: no entries in " .. tostring(COVER_FILE)) end
L.log("COVER_ECG loaded " .. #entries .. " entries")

local idx = 0
local orig_next = nil
local done = false

L.on_exec(ECG_CALL_PC, function()
  if done then return end
  local node = memory.getregister("arm9.r4")
  if orig_next == nil then
    orig_next = peek32(node + 8)
    poke32(node + 8, node) -- self-loop opcode CC node through real 0x02119918
  end
  idx = idx + 1
  if idx > #entries then
    poke32(node + 8, orig_next)
    done = true
    L.log("COVER_ECG done " .. #entries .. " entries")
    L.stop()
    return
  end
  local e = entries[idx]
  local n = write_hex_bytes(SCRATCH_ECG, e.hex)
  poke(node + 0x16, n)
  poke32(node + 0x18, SCRATCH_ECG)
  L.log("TEXT " .. e.hid)
end)
