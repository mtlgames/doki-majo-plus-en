-- Fast in-game Text Coverage driver for Doki Majo Plus (NDS).
-- Boots cold into adv_talk (warp.lua) with --debugger, feeds every string in COVER_FILE through
-- the real CScriptMsg::Exec (0x0205FA48) -> 0x02054594 ({var:XXXX} expand) -> CMsgWindow::SetText
-- -> CMsgWindow typewriter (0x02053CFC + hook_typewriter_char), logs "TEXT <hex_id>" for textcover.py,
-- and advances after the game reads and types the first bytes of each string (~2 frames/string).
--
-- COVER_FILE format: hex_id<TAB>hex_bytes

if not COVER_FILE or COVER_FILE == "" then
  error("cover_viewer.lua: set --var COVER_FILE='path/to/chunk.tsv'")
end

local SCRATCH_TEXT = 0x023DC000
local MSG_EXEC_PC  = 0x0205FA48

local function peek32(a) return memory.readdwordunsigned(a) end
local function poke(a, v) return memory.writebyte(a, v) end
local function poke32(a, v) return memory.writedword(a, v) end

local function write_hex_cstr(addr, hex)
  local n = 0
  for b in hex:gmatch("%x%x") do
    poke(addr + n, tonumber(b, 16))
    n = n + 1
  end
  poke(addr + n, 0)
  return n
end

local entries = {}
for line in io.lines(COVER_FILE) do
  local clean = line:gsub("\r$", "")
  if clean ~= "" and not clean:match("^#") then
    local hid, hx = clean:match("^([^\t]+)\t([^\t]*)$")
    if hid then
      entries[#entries + 1] = { hid = hid, hex = hx or "" }
    end
  end
end
if #entries == 0 then error("cover_viewer.lua: no entries in " .. tostring(COVER_FILE)) end
L.log("COVER loaded " .. #entries .. " entries")

local idx = 0
local win_ptr = 0
local done = false
local looped_wait = nil
local orig_wait_next = nil
local cur_frames = 0

L.on_exec(MSG_EXEC_PC, function()
  if done then return end
  local node = memory.getregister("arm9.r0")
  local mgr = peek32(node + 0x10)
  win_ptr = mgr + 0xD8

  -- Loop CScriptMsg -> CScriptWaitMsgEnd -> CScriptMsg (skipping CScriptKeyWait tap wait)
  local wait1 = peek32(node + 8)
  if looped_wait == nil and wait1 ~= 0 then
    orig_wait_next = peek32(wait1 + 8)
    poke32(wait1 + 8, node)
    looped_wait = wait1
  end

  idx = idx + 1
  if idx > #entries then
    if looped_wait and orig_wait_next then poke32(looped_wait + 8, orig_wait_next) end
    done = true
    L.log("COVER done " .. #entries .. " entries")
    L.stop()
    return
  end

  local e = entries[idx]
  write_hex_cstr(SCRATCH_TEXT, e.hex)
  poke32(node + 0x24, SCRATCH_TEXT)
  poke(node + 0x14, 0)    -- narration (no speaker nameplate)
  poke(node + 0x15, 255)
  poke32(node + 0x18, 0)
  L.log("TEXT " .. e.hid)
  cur_frames = 0
end)

L.on_frame(function()
  if done or win_ptr == 0 or idx == 0 then return end
  cur_frames = cur_frames + 1
  local total = peek32(win_ptr + 0x65C)
  local pos = peek32(win_ptr + 0x668)
  -- Once the typewriter has read & typed at least the first char (or empty/timeout), complete this line
  if (total == 0) or (pos > 0) or (cur_frames >= 8) then
    poke32(win_ptr + 0x668, total)
    poke32(win_ptr + 0x66C, 1)
  end
end)
