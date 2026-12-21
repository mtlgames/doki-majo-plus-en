-- Debug warp for Doki Majo Plus (NDS): from a cold boot, wait for CProcMainTitle (proc_id=3),
-- write scene parameters into g_GameData (0x0217E550), and trigger the game's own CProc transition
-- via [g_CurrentProc + 8] = proc_id.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ch1_title'" --frames 1100 --sheet
--   options, each --var NAME=1: GOD (pin battle HP), NOENC (reserved), FAST (fast text, all unlocks/items)
--   adv_map: --var TIME_SLOT=0 (morning), 1 (afternoon), 2 (after school), 3 (midnight).
--   Capture frame 730 for the day banner and 1000 for the clock.
--   adv_map: --debugger --var AREA=0..5 selects the banner. adv_map_beach accepts 0..1.
--   adv_menu_data: --var KIMO=1 fills the 20 Kimo slots and opens their tab.
--   scene_states.py regen also passes SCENE_FLAG/SCENE_VAL (RAM byte proving the scene is reached): logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time that check flips, and the last line must be SCENE_OK.
-- Addresses are ARM9 CPU bus addresses (0x02000000 main RAM). Lua 5.1 safe (DeSmuME).

local function peek(a) return memory.readbyteunsigned(a) end
local function poke(a, v) return memory.writebyte(a, v) end
local function peek16(a) return memory.readwordunsigned(a) end
local function poke16(a, v) return memory.writeword(a, v) end
local function peek32(a) return memory.readdwordunsigned(a) end
local function poke32(a, v) return memory.writedword(a, v) end

-- PROJECT 1: RAM byte that equals SAFE_VAL when the game is idle on CProcMainTitle
local SAFE_ADDR, SAFE_VAL = 0x0217E53C, 0x03  -- g_CurrentProcId == 3 (CProcMainTitle)
local CUR_PROC_PTR = 0x0217E540               -- g_CurrentProc (CProc*)

-- Key g_GameData (0x0217E550) addresses:
--   Options (0x0217E550, 8 B):
--     0x0217E550: touch mode, 0x0217E551: double-touch speed, 0x0217E552: battle diff, 0x0217E553: trial disp
--     0x0217E554..0x0217E557: sound volumes / msg sound
--   System save (0x0217E558, 0x4C0 B):
--     0x0217E8C8..0x0217E8DB: Sweet room high scores / states (u16[10])
--     0x0217E918..0x0217E91E: 7 main-title Extra mode unlock flags
--     0x0217E91F:             Extra / Gallery master unlock
--     0x0217E920..0x0217E93D: Extra episode unlock flags (18+ bytes)
--     0x0217E93E..0x0217E9DD: Gallery CG unlock flags (160 bytes)
--     0x0217E9DE..0x0217EA17: Survival title/rank & extra unlock flags
--   Slot save (0x0217EA18, 0x42C B):
--     0x0217EAF0..0x0217EC1B: Story/event flags (0x12C bytes)
--     0x0217EDF0..0x0217EDFE: Inventory item IDs (15 slots)
--     0x0217EDFF:             Inventory item count
--     0x0217EE00:             Day (0..N)
--     0x0217EE01:             Time of day (0=Morning, 1=Afternoon, 2=After School)
--     0x0217EE02:             Chapter ID (0..8 -> Ch. 1..9; 8 = Summer Vacation beach map)
--     0x0217EE03:             Logue mode (1=Prologue 00_00, 0=Epilogue 10_00)
--     0x0217EE04:             Clear state flag
--     0x0217EE05:             Clear count (0..99)
--     0x0217EE06:             Boss battle ID (0..17)
--     0x0217EE07..0x0217EE0F: Partner unlock flags (9 bytes, 0..8)
--     0x0217EE10..0x0217EE18: Partner party active flags (9 bytes, 0..8)
--     0x0217EE1A..0x0217EE41: Sweet room unlock flags (40 bytes)
--   Transition params (0x0217EF1C..0x0217F22F):
--     0x0217EF1C (u32):       Has save data flag (shows Continue on MainTitle when != 0)
--     0x0217EF20 (u8):        AdvTalk chara/script type (0x63 = ScriptSceneData)
--     0x0217EF24 (u32):       AdvTalk script mode (1 = scene script)
--     0x0217EF28 (u8):        AdvTalk sub-ID
--     0x0217EF29 (u8):        Logue sub-param
--     0x0217EF42..0x0217EF44: AdvTalk SceneData (a, b, c -> /_Data/Scene/SceneData/%02d_%02d/%02d.dat)
--     0x0217EF45..0x0217EF46: AdvMove field IDs (area, sub)
--     0x0217EF4C (u8):        Trial character ID (0..10)
--     0x0217EF4D (u8):        Sweet character ID (0..9)
--     0x0217EF54 (u8):        AdvMapMove cursor area ID
--     0x0217EF58 (s16):       Previous proc_id

local function unlock_all()
  -- System save Free Sweet room unlocks (copied by 0x0206d83c into slot_save + 0x402)
  for a = 0x0217E6D4, 0x0217E6FB do poke(a, 1) end
  -- MainTitle Extra flags + Extra Episodes + Gallery CGs + Survival titles
  for a = 0x0217E918, 0x0217EA17 do poke(a, 1) end
  -- Slot save Free Sweet rooms unlocked (0x0217EE1A..0x0217EE41)
  for a = 0x0217EE1A, 0x0217EE41 do poke(a, 1) end
  -- All 9 partners unlocked & first 3 active
  for i = 0, 8 do
    poke(0x0217EE07 + i, 1)
    poke(0x0217EE10 + i, (i < 3) and 1 or 0)
  end
  -- Free Battle opponent unlock flags (slot_save + 0x3BC = 0x0217EDD4..0x0217EDE5, 18 bytes)
  for a = 0x0217EDD4, 0x0217EDE5 do poke(a, 1) end
  -- Show Continue on MainTitle
  poke32(0x0217EF1C, 1)
end

local function fill_items()
  for i = 0, 9 do
    poke(0x0217EDF0 + i, i + 1)
  end
  poke(0x0217EDFF, 10)
end

local function queue_route_str(s)
  if not s or s == "" then return end
  for step in s:gmatch("[^;]+") do
    local n, spec = step:match("^%s*(%d+)%s+(%S+)%s*$")
    if n and spec then L.press(spec, tonumber(n)) end
  end
end

-- PROJECT 2: per scene, the proc_id, RAM writes, unlock/item flags, and optional post-warp input route
local SCENES = {
  -- Title, Options, Save/Load
  title            = { proc = 3,  unlock = true },
  title_extra      = { proc = 3,  unlock = true, route = "250 -;8 t128,112;20 -;8 t128,112;60 -" },
  title_extra_p2   = { proc = 3,  unlock = true, route = "250 -;8 t128,112;20 -;8 t128,112;60 -;8 right;60 -" },
  option           = { proc = 28, unlock = true },
  option_sound     = { proc = 28, unlock = true, route = "120 -;8 t170,45;60 -" },
  save             = { proc = 9,  unlock = true, mem = { [0x0217EE02] = 0, [0x0217EE00] = 1, [0x0217EE01] = 0 } },
  load             = { proc = 12, unlock = true },
  chapter_end_save = { proc = 10, unlock = true, mem = { [0x0217EE02] = 0 } },
  clear_save       = { proc = 22, unlock = true, mem = { [0x0217EE02] = 8 } },

  -- Chapter Title Cards (Ch. 1..9)
  ch1_title        = { proc = 14, mem = { [0x0217EE02] = 0 } },
  ch2_title        = { proc = 14, mem = { [0x0217EE02] = 1 } },
  ch3_title        = { proc = 14, mem = { [0x0217EE02] = 2 } },
  ch4_title        = { proc = 14, mem = { [0x0217EE02] = 3 } },
  ch5_title        = { proc = 14, mem = { [0x0217EE02] = 4 } },
  ch6_title        = { proc = 14, mem = { [0x0217EE02] = 5 } },
  ch7_title        = { proc = 14, mem = { [0x0217EE02] = 6 } },
  ch8_title        = { proc = 14, mem = { [0x0217EE02] = 7 } },
  ch9_title        = { proc = 14, mem = { [0x0217EE02] = 8 } },

  -- Chapter Prologues & Epilogues (CProcLogue = 13)
  ch1_prologue     = { proc = 13, mem = { [0x0217EE02] = 0, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch1_epilogue     = { proc = 13, mem = { [0x0217EE02] = 0, [0x0217EE03] = 0, [0x0217EF29] = 0 } },
  ch2_prologue     = { proc = 13, mem = { [0x0217EE02] = 1, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch3_prologue     = { proc = 13, mem = { [0x0217EE02] = 2, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch4_prologue     = { proc = 13, mem = { [0x0217EE02] = 3, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch5_prologue     = { proc = 13, mem = { [0x0217EE02] = 4, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch6_prologue     = { proc = 13, mem = { [0x0217EE02] = 5, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch7_prologue     = { proc = 13, mem = { [0x0217EE02] = 6, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch8_prologue     = { proc = 13, mem = { [0x0217EE02] = 7, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch9_prologue     = { proc = 13, mem = { [0x0217EE02] = 8, [0x0217EE03] = 1, [0x0217EF29] = 0 } },
  ch9_epilogue     = { proc = 13, mem = { [0x0217EE02] = 8, [0x0217EE03] = 0, [0x0217EF29] = 0 } },

  -- Adventure Map, Field Move, In-Game Menu & Dialogue
  adv_map          = { proc = 5,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE00] = 0, [0x0217EE01] = 0, [0x0217EF54] = 0 } },
  adv_map_beach    = { proc = 5,  items = true, mem = { [0x0217EE02] = 8, [0x0217EE00] = 0, [0x0217EE01] = 0, [0x0217EF54] = 0 } },
  adv_menu         = { proc = 5,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE00] = 0, [0x0217EE01] = 0 }, route = "180 -;8 x;60 -" },
  adv_menu_item    = { proc = 5,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE00] = 0, [0x0217EE01] = 0 }, route = "180 -;8 x;45 -;8 t178,56;20 -;8 t178,56;60 -" },
  adv_menu_data    = { proc = 5,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE00] = 0, [0x0217EE01] = 0 }, route = "180 -;8 x;45 -;8 t76,56;20 -;8 t76,56;60 -" },
  adv_move         = { proc = 6,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE00] = 0, [0x0217EE01] = 0, [0x0217EF45] = 0, [0x0217EF46] = 0 } },
  adv_talk         = { proc = 4,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE01] = 0, [0x0217EC1C] = 1, [0x0217EF20] = 0, [0x0217EF28] = 0, [0x0217EF40] = 0, [0x0217EF41] = 0, [0x0217EF42] = 0, [0x0217EF43] = 0, [0x0217EF44] = 0 }, mem32 = { [0x0217EF24] = 0, [0x0217EF38] = 0, [0x0217EF3C] = 1 } },
  talk_choice      = { proc = 4,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE01] = 3, [0x0217EC1C + 89] = 1, [0x0217EF20] = 89, [0x0217EF28] = 3, [0x0217EF40] = 0, [0x0217EF41] = 0, [0x0217EF42] = 0, [0x0217EF43] = 0, [0x0217EF44] = 0 }, mem32 = { [0x0217EF24] = 0, [0x0217EF38] = 0, [0x0217EF3C] = 1 }, route = "320 -;8 t128,160;45 -;8 t128,160;60 -" },
  talk_backlog     = { proc = 4,  items = true, mem = { [0x0217EE02] = 0, [0x0217EE01] = 0, [0x0217EC1C] = 1, [0x0217EF20] = 0, [0x0217EF28] = 0, [0x0217EF40] = 0, [0x0217EF41] = 0, [0x0217EF42] = 0, [0x0217EF43] = 0, [0x0217EF44] = 0 }, mem32 = { [0x0217EF24] = 0, [0x0217EF38] = 0, [0x0217EF3C] = 1 }, route = "320 -;8 start;60 -" },
  talk_novel       = { proc = 4,  items = true, mem = { [0x0217EE02] = 8, [0x0217EE01] = 0, [0x0217EC1C + 99] = 0, [0x0217EF20] = 99, [0x0217EF28] = 0, [0x0217EF40] = 4, [0x0217EF41] = 0, [0x0217EF42] = 0, [0x0217EF43] = 0, [0x0217EF44] = 0 }, mem32 = { [0x0217EF24] = 0, [0x0217EF38] = 0, [0x0217EF3C] = 1 } },

  -- Witch-Check Trial & Free Trial
  trial_maho       = { proc = 8,  items = true, mem = { [0x0217EE02] = 0, [0x0217EF4C] = 0 } },
  trial_item       = { proc = 8,  items = true, mem = { [0x0217EE02] = 0, [0x0217EF4C] = 0 }, route = "240 -;8 t140,180;60 -" },
  free_trial_sel   = { proc = 16, unlock = true },
  free_trial       = { proc = 24, unlock = true, items = true, mem = { [0x0217EF4C] = 0 } },

  -- Boss Battle, Free Battle, Survival
  boss_vs          = { proc = 7,  unlock = true, mem = { [0x0217EE02] = 0, [0x0217EE06] = 0 } },
  boss_maho        = { proc = 7,  unlock = true, mem = { [0x0217EE02] = 0, [0x0217EE06] = 0 } },
  boss_maria       = { proc = 7,  unlock = true, mem = { [0x0217EE02] = 1, [0x0217EE06] = 1 } },
  boss_pause       = { proc = 25, unlock = true, mem = { [0x0217EE06] = 0 }, route = "320 -;8 start;40 -;8 t16,16;40 -" },
  free_battle      = { proc = 25, unlock = true, mem = { [0x0217EE06] = 0 } },
  free_battle_sel  = { proc = 4,  unlock = true, mem = { [0x0217EE02] = 0, [0x0217EF42] = 10, [0x0217EF43] = 9, [0x0217EF44] = 0 }, mem32 = { [0x0217EF84] = 1 } },
  survival         = { proc = 19, unlock = true },
  survival_rank    = { proc = 17, unlock = true },
  survival_titles  = { proc = 17, unlock = true, route = "180 -;8 r;60 -" },

  -- Sweet Mode & Free Sweet
  free_sweet_sel   = { proc = 32, unlock = true },
  sweet_maho       = { proc = 30, unlock = true, mem = { [0x0217EF4D] = 0 } },
  sweet_dic        = { proc = 30, unlock = true, mem = { [0x0217EF4D] = 0 }, route = "180 -;8 t16,52;60 -" },

  -- Extra Modes & Minigame (with list entries opened)
  extra_mode       = { proc = 18, unlock = true },
  extra_episode    = { proc = 18, unlock = true, route = "180 -;8 a;30 -;8 a;160 -" },
  gallery          = { proc = 23, unlock = true },
  gallery_view     = { proc = 23, unlock = true, route = "180 -;8 a;60 -" },
  book             = { proc = 31, unlock = true },
  book_scene       = { proc = 31, unlock = true, route = "180 -;8 t156,108;45 -;8 t156,108;45 -" },
  shooting         = { proc = 29, unlock = true },

  -- End / Flow Screens
  gameover         = { proc = 15, mem = { [0x0217EE02] = 0 } },
  staffroll        = { proc = 21, mem = { [0x0217EE02] = 8 } },
}

-- PROJECT 3: trigger the game's own clean CProc transition
if (SCENE == "adv_map" or SCENE == "adv_map_beach") and AREA ~= nil then
  local last = SCENE == "adv_map" and 5 or 1
  assert(AREA >= 0 and AREA <= last and AREA % 1 == 0, "invalid AREA")
  -- At map entry, locked destinations fall back to the first open area.
  -- Enable the requested record just before the game reads its cursor.
  L.on_exec(0x0202D3A4, function()
    local records = peek32(memory.getregister("arm9.r4") + 0x414)
    poke32(records + AREA * 0x51C + 0x8C, 1)
    poke(0x0217EF54, AREA)
  end)
end

local function trigger(sc)
  if sc.unlock then unlock_all() end
  if sc.items then fill_items() end
  if sc.mem then
    for a, v in pairs(sc.mem) do poke(a, v) end
  end
  if sc.mem32 then
    for a, v in pairs(sc.mem32) do poke32(a, v) end
  end
  if sc.proc == 7 and BOSS_ID ~= nil then
    assert(BOSS_ID >= 0 and BOSS_ID <= 17 and BOSS_ID % 1 == 0, "invalid BOSS_ID")
    poke(0x0217EE06, BOSS_ID)
  end
  if SCENE == "adv_map" and TIME_SLOT ~= nil then
    assert(TIME_SLOT == 0 or TIME_SLOT == 1 or TIME_SLOT == 2 or TIME_SLOT == 3, "invalid TIME_SLOT")
    poke(0x0217EE01, TIME_SLOT)
  end
  if SCENE == "adv_menu_data" and KIMO then
    for a = 0x0217EDC0, 0x0217EDD3 do poke(a, 1) end
  end
  local cur = peek32(CUR_PROC_PTR)
  if cur ~= 0 and sc.proc ~= nil then
    poke32(cur + 8, sc.proc)
  end
  if sc.route then queue_route_str(sc.route) end
  if EXTRA_ROUTE then queue_route_str(EXTRA_ROUTE) end
  if SCENE == "adv_menu_data" and KIMO then
    queue_route_str("32 -;6 t167,50;39 -;6 t167,50;60 -")
  end
end

-- PROJECT 4: opt-in cheats, applied every frame
local function cheats()
  local pid = peek(SAFE_ADDR)
  if FAST then
    poke(0x0217E550, 0)
  end
  if GOD then
    -- Keep all active partners' HP topped up at 100 during Boss / FreeBattle / Survival
    if pid == 7 or pid == 19 or pid == 25 then
      local cur = peek32(CUR_PROC_PTR)
      if cur >= 0x02000000 and cur < 0x02400000 then
        local bmgr = peek32(cur + 0x10)
        if bmgr >= 0x02000000 and bmgr < 0x02400000 then
          local cnt = peek(bmgr + 0x11)
          if cnt > 0 and cnt <= 9 then
            for i = 0, cnt - 1 do
              poke16(bmgr + 0x40 + i * 2, 100)
            end
          end
        end
      end
    end
  end
end

local warped = SCENE == nil or SCENE == ""  -- no SCENE: only cheats and flag check (scene_states.py --sav-cases)
if not warped and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local safe_ticks = 0
local last

L.on_frame(function(n)
  cheats()
  if not warped and peek(SAFE_ADDR) == SAFE_VAL then
    safe_ticks = safe_ticks + 1
    if safe_ticks >= 15 then
      trigger(SCENES[SCENE])
      warped = true
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
