-- In-game String Viewer for Doki Majo Plus (NDS).
-- Run with warp.lua (SCENE='ch1_prologue') and --debugger so the CScriptMsg::Exec hook fires every time:
--   emu.py ROM --out work/qa/view --debugger --script tools/debug/warp.lua --script tools/debug/viewer.lua \
--          --var "SCENE='ch1_prologue'" --var "VIEW_FILE='work/qa/view/strings.tsv'" --frames 8000
--
-- VIEW_FILE format (UTF-8, tab-separated, '#' comments):
--   id<TAB>speaker_id<TAB>hex_bytes[<TAB>custom_name_hex]
--   - speaker_id: -1 for none, 0..102 for CharaName.dat index
--   - hex_bytes: raw Shift-JIS/ASCII + 1B control codes as lowercase/uppercase hex
--   - custom_name_hex (optional): raw Shift-JIS/ASCII hex for custom speaker nameplate
--
-- For each entry:
--   1. Hooks CScriptMsg::Exec (0x0205FA48), self-loops the CScriptMsg node ([r0 + 8] = r0),
--      writes the entry's bytes into scratch RAM (0x023DC000), and updates [r0 + 0x24]/[r0 + 0x15].
--   2. Logs "TEXT <id>" (compatible with textcover.py).
--   3. Waits for CMsgWindow typewriter completion ([win + 0x668] >= [win + 0x65C]), shoots the frame,
--      and taps the dialogue box (t128,160) to advance to the next entry.
--   4. Calls L.stop() once every entry has been shown and shot.

if not VIEW_FILE or VIEW_FILE == "" then
  error("viewer.lua: set --var VIEW_FILE='path/to/strings.tsv'")
end

local SCRATCH_TEXT = 0x023DC000  -- 1 KiB scratch buffer below Main Arena Hi (0x023E0000)
local SCRATCH_NAME = 0x023DC400  -- 256 B scratch buffer for custom speaker name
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

-- Parse VIEW_FILE
local entries = {}
for line in io.lines(VIEW_FILE) do
  local clean = line:gsub("\r$", "")
  if clean ~= "" and not clean:match("^#") then
    local cols = {}
    for part in (clean .. "\t"):gmatch("([^\t]*)\t") do
      cols[#cols + 1] = part
    end
    if #cols >= 3 and cols[1] ~= "" and cols[3] ~= "" then
      entries[#entries + 1] = {
        id = cols[1],
        spk = tonumber(cols[2]) or -1,
        hex = cols[3],
        name_hex = (cols[4] and cols[4] ~= "") and cols[4] or nil,
        extra = tonumber(cols[5]),
      }
    end
  end
end
if #entries == 0 then error("viewer.lua: no entries in " .. tostring(VIEW_FILE)) end
L.log("VIEWER loaded " .. #entries .. " entries from " .. VIEW_FILE)

local idx = 0
local win_ptr = 0
local state = "wait_exec"   -- wait_exec -> typing -> settle -> advancing -> done
local state_frames = 0
local cur_entry = nil
local orig_wait_next = nil
local looped_wait = nil

L.on_exec(MSG_EXEC_PC, function()
  if state == "done" then return end
  local node = memory.getregister("arm9.r0")
  local mgr = peek32(node + 0x10)
  win_ptr = mgr + 0xD8

  -- Loop after the wait-for-tap node (node -> CScriptWaitMsgEnd -> CScriptKeyWait -> node)
  -- so every message finishes typing 100%, settles on screen, gets shot, then advances on tap!
  local wait1 = peek32(node + 8)
  local wait2 = (wait1 ~= 0) and peek32(wait1 + 8) or 0
  if looped_wait == nil and wait2 ~= 0 then
    orig_wait_next = peek32(wait2 + 8)
    poke32(wait2 + 8, node)
    looped_wait = wait2
  end

  idx = idx + 1
  if idx > #entries then
    if looped_wait and orig_wait_next then poke32(looped_wait + 8, orig_wait_next) end
    state = "done"
    L.log("VIEWER done " .. #entries .. " entries")
    L.stop()
    return
  end

  cur_entry = entries[idx]
  write_hex_cstr(SCRATCH_TEXT, cur_entry.hex)
  poke32(node + 0x24, SCRATCH_TEXT)
  local spk = cur_entry.spk
  if cur_entry.name_hex then
    poke(node + 0x14, 1)  -- nameplate visible for custom name
    poke(node + 0x15, 0)
    write_hex_cstr(SCRATCH_NAME, cur_entry.name_hex)
    poke32(node + 0x18, 1)
    poke32(node + 0x20, SCRATCH_NAME)
  elseif spk < 0 then
    poke(node + 0x14, 0)  -- hide speaker nameplate (narration)
    poke(node + 0x15, 255)
    poke32(node + 0x18, 0)
  else
    poke(node + 0x14, (spk + 1) % 256)  -- CharaName.dat index = [node+0x14] - 1
    poke(node + 0x15, spk % 256)
    poke32(node + 0x18, 0)
  end

  -- ID-based captures also carry the original two message header bytes.
  -- The second byte does not select the displayed nameplate.
  if cur_entry.extra then
    poke(node + 0x14, spk + 1)
    poke(node + 0x15, cur_entry.extra)
  end
  L.log("TEXT " .. cur_entry.id)
  state = "typing"
  state_frames = 0
end)

L.on_frame(function(n)
  if state == "done" then return end
  state_frames = state_frames + 1

  if state == "typing" then
    local total = peek32(win_ptr + 0x65C)
    local pos = peek32(win_ptr + 0x668)
    if total > 0 and pos >= total then
      state = "settle"
      state_frames = 0
    elseif state_frames >= 360 then
      state = "settle"
      state_frames = 0
    end
  elseif state == "settle" then
    -- Wait 4 frames so VRAM/BG blit settles completely before shooting
    if state_frames >= 4 then
      local safe = cur_entry.id:gsub("[^%w_%-]", "_")
      L.shot(string.format("s%04d_%s.png", idx, safe))
      if idx >= #entries then
        state = "done"
        L.log("VIEWER done " .. #entries .. " entries")
        L.stop()
      else
        state = "advancing"
        state_frames = 0
        L.press("t128,160", 6)
        L.press("-", 6)
      end
    end
  elseif state == "advancing" then
    -- If the first tap was absorbed while settling, tap again every 16 frames
    if state_frames >= 16 and state_frames % 16 == 0 and L.route_done() then
      L.press("t128,160", 6)
      L.press("-", 6)
    end
  end
end)
