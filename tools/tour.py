"""Phase 8 QA tour runner for Doki Majo Plus (NDS).

Runs all cold-boot scenes, graphics-text proofs (G1-G37), stress saves, and dialogue/viewer
checks via $SKILL/scripts/pool.py and assembles readable contact sheets for qa_gate.py + vqa.py.

Usage:
    python -X utf8 tools/tour.py --rom build/dokimajo_en.nds --out work/qa/tour
    python -X utf8 tools/tour.py --rom "rom/Doki Majo Plus (Japan).nds" --out work/qa/tour_jp
    python -X utf8 tools/tour.py --rom build/dokimajo_en.nds --out work/qa/tour 02_options_save 17_free_sweet_rooms
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
sys.path.append(SCRIPTS)

import pool  # noqa: E402

EMU_PY = str(Path(SCRIPTS) / "emu.py")
SHEET_PY = str(Path(SCRIPTS) / "sheet.py")
WARP_LUA = str(ROOT / "tools" / "debug" / "warp.lua")
SEARCH_LUA = str(ROOT / "tools" / "debug" / "search.lua")
VIEWER_LUA = str(ROOT / "tools" / "debug" / "viewer.lua")

# Each job runs one cold-boot emu.py invocation into `<out>/_runs/<job>/`
# Fields: scene, frames, shots (comma str), extra_route, sav, debugger, scripts, vars
JOBS: dict[str, dict] = {
    # Title, Options, Game Over (G1, G3, G6, L1)
    "title":            {"scene": "title", "frames": 900, "shots": "890"},
    "title_extra":      {"scene": "title_extra", "frames": 1050, "shots": "1040"},
    "title_extra_p2":   {"scene": "title_extra_p2", "frames": 1150, "shots": "1140"},
    "gameover":         {"scene": "gameover", "frames": 1000, "shots": "990"},
    "option":           {"scene": "option", "frames": 900, "shots": "890"},
    "option_sound":     {"scene": "option_sound", "frames": 900, "shots": "890"},
    # Save / Load + Stress Saves + Prompts (G9, G10, stress_widest, stress_ch1_min, stress_ch5_mid)
    "save_widest":      {"scene": "save", "frames": 900, "shots": "890", "sav": "work/saves/stress_widest.dsv"},
    "load_widest":      {"scene": "load", "frames": 900, "shots": "890", "sav": "work/saves/stress_widest.dsv"},
    "save_confirm":     {"scene": "save", "frames": 1000, "shots": "950", "sav": "work/saves/stress_widest.dsv",
                         "extra_route": "240 -;6 a;60 -"},
    "load_confirm":     {"scene": "load", "frames": 1000, "shots": "950", "sav": "work/saves/stress_widest.dsv",
                         "extra_route": "240 -;6 a;60 -"},
    "chapter_end_save": {"scene": "chapter_end_save", "frames": 900, "shots": "890", "sav": "work/saves/stress_widest.dsv"},
    "clear_save":       {"scene": "clear_save", "frames": 900, "shots": "890", "sav": "work/saves/stress_widest.dsv"},
    "stress_ch1_save":  {"scene": "save", "frames": 900, "shots": "890", "sav": "work/saves/stress_ch1_min.dsv"},
    "stress_ch5_save":  {"scene": "save", "frames": 900, "shots": "890", "sav": "work/saves/stress_ch5_mid.dsv"},
    # Chapter Title Cards (G2: all 9 at frame 1120 after feathers clear)
    "ch1_title":        {"scene": "ch1_title", "frames": 1150, "shots": "1120"},
    "ch2_title":        {"scene": "ch2_title", "frames": 1150, "shots": "1120"},
    "ch3_title":        {"scene": "ch3_title", "frames": 1150, "shots": "1120"},
    "ch4_title":        {"scene": "ch4_title", "frames": 1150, "shots": "1120"},
    "ch5_title":        {"scene": "ch5_title", "frames": 1150, "shots": "1120"},
    "ch6_title":        {"scene": "ch6_title", "frames": 1150, "shots": "1120"},
    "ch7_title":        {"scene": "ch7_title", "frames": 1150, "shots": "1120"},
    "ch8_title":        {"scene": "ch8_title", "frames": 1150, "shots": "1120"},
    "ch9_title":        {"scene": "ch9_title", "frames": 1150, "shots": "1120"},
    # AdvMap Day/Time HUD + Area Banners (G4, G5, G8)
    "map_morning":      {"scene": "adv_map", "frames": 1020, "shots": "730,1000", "vars": {"TIME_SLOT": "0"}},
    "map_afternoon":    {"scene": "adv_map", "frames": 1020, "shots": "730,1000", "vars": {"TIME_SLOT": "1"}},
    "map_afterschool":  {"scene": "adv_map", "frames": 1020, "shots": "730,1000", "vars": {"TIME_SLOT": "2"}},
    "map_midnight":     {"scene": "adv_map", "frames": 1020, "shots": "1000", "vars": {"TIME_SLOT": "3"}},
    "map_area0":        {"scene": "adv_map", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "0"}},
    "map_area1":        {"scene": "adv_map", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "1"}},
    "map_area2":        {"scene": "adv_map", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "2"}},
    "map_area3":        {"scene": "adv_map", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "3"}},
    "map_area4":        {"scene": "adv_map", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "4"}},
    "map_area5":        {"scene": "adv_map", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "5"}},
    "map_beach0":       {"scene": "adv_map_beach", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "0"}},
    "map_beach1":       {"scene": "adv_map_beach", "frames": 1000, "shots": "990", "debugger": True, "vars": {"AREA": "1"}},
    # AdvMenu, Item (widest stress), Data (Panda + Kimo), AdvMove ticker (G5, G7)
    "adv_menu":         {"scene": "adv_menu", "frames": 1000, "shots": "990"},
    "adv_menu_item":    {"scene": "adv_menu_item", "frames": 1100, "shots": "1090", "sav": "work/saves/stress_widest.dsv"},
    "adv_menu_panda":   {"scene": "adv_menu_data", "frames": 1000, "shots": "990", "sav": "work/saves/stress_widest.dsv"},
    "adv_menu_kimo":    {"scene": "adv_menu_data", "frames": 1180, "shots": "1160", "vars": {"KIMO": "1"}},
    "adv_move":         {"scene": "adv_move", "frames": 1000, "shots": "990"},
    # Dialogue, Choice, Backlog, Novel, Search (G11)
    "adv_talk":         {"scene": "adv_talk", "frames": 1000, "shots": "990"},
    "talk_choice":      {"scene": "talk_choice", "frames": 1150, "shots": "1140"},
    "talk_backlog":     {"scene": "talk_backlog", "frames": 1100, "shots": "1090"},
    "talk_novel":       {"scene": "talk_novel", "frames": 1150, "shots": "1120"},
    "search_g11":       {"scene": "adv_talk", "frames": 1120, "shots": "850,970,1060,1090",
                         "debugger": True, "scripts": [SEARCH_LUA]},
    # Trial & Free Trial (G18, G19, G35)
    "trial_maho":       {"scene": "trial_maho", "frames": 1000, "shots": "990"},
    "trial_item":       {"scene": "trial_item", "frames": 1000, "shots": "990"},
    "free_trial_sel":   {"scene": "free_trial_sel", "frames": 1700,
                         "shots": "970,1050,1130,1210,1290,1370,1450,1530,1610",
                         "extra_route": "420 -;6 t157,44;74 -;6 t186,44;74 -;6 t215,44;74 -;6 t111,112;74 -;6 t139,112;74 -;6 t168,112;74 -;6 t195,112;74 -;6 t226,112;74 -"},
    "free_trial_yn":    {"scene": "free_trial_sel", "frames": 1200, "shots": "1120",
                         "extra_route": "420 -;6 a;40 -;6 a;60 -"},
    "free_trial":       {"scene": "free_trial", "frames": 1000, "shots": "990"},
    # Boss, Free Battle, Survival (G13, G24, G25, G26, G27, G28, G29, G30)
    "boss_vs_maho":     {"scene": "boss_vs", "frames": 920, "shots": "880"},
    "boss_vs_yuma":     {"scene": "boss_vs", "frames": 920, "shots": "880", "vars": {"BOSS_ID": "4"}},
    "boss_maho":        {"scene": "boss_maho", "frames": 1100, "shots": "1090"},
    "boss_maria":       {"scene": "boss_maria", "frames": 1250, "shots": "1240"},
    "boss_pause":       {"scene": "free_battle", "frames": 1320, "shots": "1260",
                         "extra_route": "460 -;8 l;60 -;8 start;100 -"},
    "fb_sel_confirm":   {"scene": "free_battle_sel", "frames": 1350, "shots": "980,1300",
                         "extra_route": "420 -;6 down;20 -;6 down;20 -;6 down;20 -;6 down;20 -;6 down;20 -;6 down;20 -;6 down;20 -;6 down;20 -;6 a;60 -"},
    "fb_partners":      {"scene": "free_battle", "frames": 1750,
                         "shots": "1100,1173,1246,1319,1392,1465,1538,1611,1684",
                         "extra_route": "460 -;8 l;60 -;8 right;65 -;8 right;65 -;8 right;65 -;8 right;65 -;8 right;65 -;8 right;65 -;8 right;65 -;8 right;65 -"},
    "survival":         {"scene": "survival", "frames": 1100, "shots": "1090"},
    "survival_rank":    {"scene": "survival_rank", "frames": 1000, "shots": "990"},
    "survival_titles":  {"scene": "survival_titles", "frames": 1200, "shots": "990,1160",
                         "extra_route": "260 -;6 right;60 -"},
    # Sweet Mode & Free Sweet (G14, G15, G16, G17)
    "free_sweet_rooms": {"scene": "free_sweet_sel", "frames": 1800,
                         "shots": "970,1050,1130,1210,1290,1370,1450,1530,1610,1690",
                         "extra_route": "420 -;6 t210,33;74 -;6 t235,58;74 -;6 t235,93;74 -;6 t206,122;74 -;6 t175,142;74 -;6 t143,121;74 -;6 t115,94;74 -;6 t115,58;74 -;6 t141,34;74 -"},
    "free_sweet_reset": {"scene": "free_sweet_sel", "frames": 1200, "shots": "1150",
                         "extra_route": "420 -;6 t143,121;40 -;6 x;60 -"},
    "free_sweet_conf":  {"scene": "free_sweet_sel", "frames": 1200, "shots": "1150",
                         "extra_route": "420 -;6 t175,142;40 -;6 a;60 -"},
    "sweet_maho":       {"scene": "sweet_maho", "frames": 900, "shots": "740,765,790,815"},
    "sweet_dic":        {"scene": "sweet_dic", "frames": 1050, "shots": "990"},
    # Extra Mode, Gallery, Book, Star Radish, Staff Roll (G20, G21, G22, G23, E1, E2)
    "extra_mode":       {"scene": "extra_mode", "frames": 1850, "shots": "741,996,1251,1506,1761"},
    "extra_episode":    {"scene": "extra_episode", "frames": 1150, "shots": "1140"},
    "gallery":          {"scene": "gallery", "frames": 1000, "shots": "990"},
    "gallery_view":     {"scene": "gallery_view", "frames": 1200, "shots": "1000,1160",
                         "extra_route": "260 -;6 a;60 -"},
    "book_profiles":    {"scene": "book", "frames": 1700,
                         "shots": "970,1130,1290,1370,1450,1530,1610",
                         "extra_route": "420 -;6 right;74 -;6 right;74 -;6 right;74 -;6 right;74 -;6 right;74 -;6 right;74 -;6 right;74 -;6 right;74 -"},
    "book_scene":       {"scene": "book_scene", "frames": 1100, "shots": "1040"},
    "shooting":         {"scene": "shooting", "frames": 1100, "shots": "1090"},
    "staffroll":        {"scene": "staffroll", "frames": 1200, "shots": "1150"},
    # Chapter Prologues & Epilogues (Dialogue box crops + G32 Academy plate)
    "ch1_prologue":     {"scene": "ch1_prologue", "frames": 1250, "shots": "1180"},
    "ch1_epilogue":     {"scene": "ch1_epilogue", "frames": 1250, "shots": "1180"},
    "ch2_prologue":     {"scene": "ch2_prologue", "frames": 1250, "shots": "1180"},
    "ch3_prologue":     {"scene": "ch3_prologue", "frames": 1250, "shots": "1180"},
    "ch4_prologue":     {"scene": "ch4_prologue", "frames": 1250, "shots": "1180"},
    "ch5_prologue":     {"scene": "ch5_prologue", "frames": 1250, "shots": "1180"},
    "ch6_prologue":     {"scene": "ch6_prologue", "frames": 1250, "shots": "1180"},
    "ch7_prologue":     {"scene": "ch7_prologue", "frames": 1250, "shots": "1180"},
    "ch8_prologue":     {"scene": "ch8_prologue", "frames": 1250, "shots": "1180"},
    "ch9_prologue":     {"scene": "ch9_prologue", "frames": 1250, "shots": "1180"},
    "ch9_epilogue":     {"scene": "ch9_epilogue", "frames": 1250, "shots": "1180"},
}

# Viewer IDs for zoomed 2x dialogue box sheet (widest lines + Phase 6/7 fixes + 90px nameplates)
VIEWER_WIDEST_IDS = [
    "s:ScriptCharaData/Chapter02/00/08_3_035:00FE",
    "s:ScriptCharaData/Chapter08/99/00_0_004:05EC",
    "s:ScriptSceneData/Chapter07/17_00/02_020:08A8",
    "s:ScriptCharaData/Chapter08/30/01_3_587:0095",
    "s:ScriptCharaData/Chapter08/00/08_4_000:0644",
    "s:Sweet/Chara00/00_401:1739",
    "s:Logue/Chapter03/10_0_000:031C",
    "s:ScriptCharaData/Chapter08/99/00_0_004:05AB",
]

# Contact sheet definitions: sheet_name -> (list of (job, shot_file), sheet_py_args)
# Text-bearing screens are cropped to their active DS screen (top 0,0,256,192 or bottom 0,192,256,192)
# at --zoom 2 so every 8px DS glyph renders at 16px height and is readable letter-by-letter in EN|JP pairs.
SHEETS: dict[str, tuple[list[tuple[str, str]], list[str]]] = {
    "01_title_gameover": (
        [("title", "f000890.png"), ("title_extra", "f001040.png"),
         ("title_extra_p2", "f001140.png"), ("gameover", "f000990.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "02_options_save_widest": (
        [("option", "f000890.png"), ("option_sound", "f000890.png"),
         ("save_widest", "f000890.png"), ("load_widest", "f000890.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "03_save_prompts": (
        [("save_confirm", "f000950.png"), ("load_confirm", "f000950.png"),
         ("chapter_end_save", "f000890.png"), ("clear_save", "f000890.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "04_chapters_1_4": (
        [("ch1_title", "f001120.png"), ("ch2_title", "f001120.png"),
         ("ch3_title", "f001120.png"), ("ch4_title", "f001120.png")],
        ["--cols", "2", "--div", "1"],
    ),
    "05_chapters_5_9": (
        [("ch5_title", "f001120.png"), ("ch6_title", "f001120.png"),
         ("ch7_title", "f001120.png"), ("ch8_title", "f001120.png"),
         ("ch9_title", "f001120.png")],
        ["--cols", "3", "--div", "1"],
    ),
    "06_map_day_clock": (
        [("map_morning", "f000730.png"), ("map_afternoon", "f000730.png"),
         ("map_afterschool", "f000730.png"), ("map_midnight", "f001000.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "07_map_areas_1": (
        [("map_area0", "f000990.png"), ("map_area1", "f000990.png"),
         ("map_area2", "f000990.png"), ("map_area3", "f000990.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "08_map_areas_2": (
        [("map_area4", "f000990.png"), ("map_area5", "f000990.png"),
         ("map_beach0", "f000990.png"), ("map_beach1", "f000990.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "09_adv_menus": (
        [("adv_menu", "f000990.png"), ("adv_menu_item", "f001090.png"),
         ("adv_menu_panda", "f000990.png"), ("adv_menu_kimo", "f001160.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "10_stress_saves": (
        [("stress_ch1_save", "f000890.png"), ("stress_ch5_save", "f000890.png"),
         ("save_widest", "f000890.png"), ("adv_move", "f000990.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "11_talk_choice_backlog": (
        [("adv_talk", "f000990.png"), ("talk_choice", "f001140.png"),
         ("talk_backlog", "f001090.png"), ("talk_novel", "f001120.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "12_search_g11": (
        [("search_g11", "f000850.png"), ("search_g11", "f000970.png"),
         ("search_g11", "f001060.png"), ("search_g11", "f001090.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "13_trial_witchcheck": (
        [("trial_maho", "f000990.png"), ("trial_item", "f000990.png"),
         ("free_trial_yn", "f001120.png"), ("free_trial", "f000990.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "14_free_trial_names_1_4": (
        [("free_trial_sel", f"f{f:06d}.png") for f in (970, 1050, 1130, 1210)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "14b_free_trial_names_5_9": (
        [("free_trial_sel", f"f{f:06d}.png") for f in (1290, 1370, 1450, 1530, 1610)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "15_boss_vs_battle": (
        [("boss_vs_maho", "f000880.png"), ("boss_vs_yuma", "f000880.png"),
         ("boss_maho", "f001090.png"), ("boss_pause", "f001260.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "15b_boss_hints_top": (
        [("boss_maho", "f001090.png"), ("boss_maria", "f001240.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "16_free_battle_confirm": (
        [("fb_sel_confirm", "f000980.png"), ("fb_sel_confirm", "f001300.png"),
         ("survival", "f001090.png"), ("survival_rank", "f000990.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "17_boss_partners_1_4": (
        [("fb_partners", f"f{f:06d}.png") for f in (1100, 1173, 1246, 1319)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "17b_boss_partners_5_9": (
        [("fb_partners", f"f{f:06d}.png") for f in (1392, 1465, 1538, 1611, 1684)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "18_boss_partner_names": (
        [("fb_partners", f"f{f:06d}.png") for f in (1100, 1392, 1465, 1684)],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "19_survival_titles": (
        [("survival_titles", "f000990.png"), ("survival_titles", "f001160.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "1", "--div", "1"],
    ),
    "20_free_sweet_rooms_1_4": (
        [("free_sweet_rooms", f"f{f:06d}.png") for f in (970, 1050, 1130, 1210)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "20b_free_sweet_rooms_5_8": (
        [("free_sweet_rooms", f"f{f:06d}.png") for f in (1290, 1370, 1450, 1530)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "21_free_sweet_rooms_9_10": (
        [("free_sweet_rooms", f"f{f:06d}.png") for f in (1610, 1690)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "22_free_sweet_modals": (
        [("free_sweet_reset", "f001150.png"), ("free_sweet_conf", "f001150.png"),
         ("free_sweet_rooms", "f000970.png"), ("free_sweet_rooms", "f001370.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "22b_sweet_dic_top": (
        [("sweet_dic", "f000990.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "1", "--div", "1"],
    ),
    "23_sweet_ecg_zoom": (
        [("sweet_maho", f"f{f:06d}.png") for f in (740, 765, 790, 815)],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "24_extra_mode": (
        [("extra_mode", "f000741.png"), ("extra_mode", "f001251.png"),
         ("extra_episode", "f001140.png"), ("gallery", "f000990.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "24b_extra_top_gallery": (
        [("extra_mode", "f000741.png"), ("extra_mode", "f001251.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "24c_gallery_view": (
        [("gallery_view", "f001000.png"), ("gallery_view", "f001160.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "25_book_profiles": (
        [("book_profiles", "f000970.png"), ("book_profiles", "f001130.png"),
         ("book_profiles", "f001370.png"), ("book_profiles", "f001530.png")],
        ["--crop", "0,0,256,192", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "25b_book_scene": (
        [("book_scene", "f001040.png")],
        ["--crop", "0,192,256,192", "--zoom", "2", "--cols", "1", "--div", "1"],
    ),
    "26_minigame_credits": (
        [("shooting", "f001090.png"), ("staffroll", "f001150.png")],
        ["--cols", "2", "--div", "1"],
    ),
    # Dialogue box zoomed 2x crops (crop=0,284,256,100)
    "27_prologues_1_4_dlg": (
        [("ch1_prologue", "f001180.png"), ("ch1_epilogue", "f001180.png"),
         ("ch2_prologue", "f001180.png"), ("ch3_prologue", "f001180.png"),
         ("ch4_prologue", "f001180.png")],
        ["--crop", "0,284,256,100", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
    "28_prologues_5_9_dlg": (
        [("ch5_prologue", "f001180.png"), ("ch6_prologue", "f001180.png"),
         ("ch7_prologue", "f001180.png"), ("ch8_prologue", "f001180.png"),
         ("ch9_prologue", "f001180.png"), ("ch9_epilogue", "f001180.png")],
        ["--crop", "0,284,256,100", "--zoom", "2", "--cols", "2", "--div", "1"],
    ),
}


def file_sha1(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def run_job(name: str, spec: dict, rom: Path, runs_dir: Path, timeout: int) -> int:
    job_dir = runs_dir / name
    job_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-X", "utf8", EMU_PY, str(rom),
        "--out", str(job_dir),
        "--script", WARP_LUA,
    ]
    if spec.get("debugger"):
        cmd.append("--debugger")
    for extra_scr in spec.get("scripts", []):
        cmd += ["--script", extra_scr]
    cmd += ["--var", f"SCENE='{spec['scene']}'"]
    if spec.get("extra_route"):
        cmd += ["--var", f"EXTRA_ROUTE='{spec['extra_route']}'"]
    for k, v in spec.get("vars", {}).items():
        cmd += ["--var", f"{k}={v}"]
    if spec.get("sav"):
        cmd += ["--sav", str(ROOT / spec["sav"])]
    cmd += ["--frames", str(spec["frames"]), "--shots", spec["shots"]]
    return pool.run_cmd(cmd, job_dir / "emu.log", timeout=timeout)


def build_viewer_sheet(rom: Path, out_dir: Path, rom_hash: str) -> int:
    """Build 29_widest_and_fixes_dlg.png via view_strings.py (EN ROM only; JP uses raw JP bytes)."""
    runs_dir = out_dir / "_runs" / "viewer_widest"
    sheet_path = out_dir / "29_widest_and_fixes_dlg.png"
    marker = runs_dir / "done"
    if pool.current(marker, rom_hash) and sheet_path.is_file():
        return 0
    runs_dir.mkdir(parents=True, exist_ok=True)
    is_en = "dokimajo_en" in rom.name.lower()
    if is_en:
        cmd = [
            sys.executable, "-X", "utf8", str(ROOT / "tools" / "debug" / "view_strings.py"),
            "--rom", str(rom), "--out", str(runs_dir), "--ids", *VIEWER_WIDEST_IDS,
        ]
        rc = pool.run_cmd(cmd, runs_dir / "viewer.log", timeout=180)
        if rc != 0:
            return rc
    else:
        # Build a JP TSV from the original ROM bytes for the exact same IDs so vqa.py can pair EN|JP!
        import ndspy.rom
        sys.path.insert(0, str(ROOT / "tools"))
        import scriptfmt
        r = ndspy.rom.NintendoDSRom.fromFile(str(rom))
        rows = {}
        wanted = set(VIEWER_WIDEST_IDS)
        for rel in sorted({k.rsplit(":", 1)[0].removeprefix("s:") for k in VIEWER_WIDEST_IDS}):
            src = "_Data/Script/" + rel + ".dat"
            data = r.getFileByName(src)
            entries = json.loads((ROOT / "script/script" / (rel + ".json")).read_text(encoding="utf-8"))["entries"]
            names = {}
            for e, sp in zip(entries, scriptfmt.parse_file(src, data), strict=True):
                raw = data[sp["offset"]:sp["offset"] + sp["length"]]
                cmd_key = sp.get("sub_id"), sp.get("cmd")
                if sp["kind"] == "custom_name":
                    names[cmd_key] = raw.hex()
                if e["id"] in wanted:
                    spk = sp["window_flag"] - 1
                    nm = names[cmd_key] if sp.get("has_custom_name") else ""
                    rows[e["id"]] = f"{e['id']}\t{spk}\t{raw.hex()}\t{nm}\t{sp['speaker_id']}\n"
        tsv = runs_dir / "jp_widest.tsv"
        tsv.write_text("".join(rows[k] for k in VIEWER_WIDEST_IDS), encoding="utf-8", newline="\n")
        cmd = [
            sys.executable, "-X", "utf8", str(ROOT / "tools" / "debug" / "view_strings.py"),
            "--rom", str(rom), "--out", str(runs_dir), "--tsv", str(tsv),
        ]
        rc = pool.run_cmd(cmd, runs_dir / "viewer.log", timeout=180)
        if rc != 0:
            return rc
    src_sheet = runs_dir / "viewer_sheet.png"
    if not src_sheet.is_file():
        return 1
    sheet_path.write_bytes(src_sheet.read_bytes())
    pool.mark(marker, rom_hash)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "build" / "dokimajo_en.nds"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "tour"))
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("sheets", nargs="*", help="optional sheet names to run (default: all)")
    a = ap.parse_args(argv)

    rom = Path(a.rom).resolve()
    out_dir = Path(a.out).resolve()
    runs_dir = out_dir / "_runs"
    out_dir.mkdir(parents=True, exist_ok=True)

    rom_hash = file_sha1(rom)
    target_sheets = a.sheets or (list(SHEETS.keys()) + ["29_widest_and_fixes_dlg"])
    need_jobs = sorted({j for s in target_sheets if s in SHEETS for j, _ in SHEETS[s][0]})

    def key_for(job_name: str) -> str:
        spec = JOBS[job_name]
        payload = json.dumps({"rom": rom_hash, "spec": spec}, sort_keys=True)
        return hashlib.sha1(payload.encode()).hexdigest()[:16]

    print(f"tour: rom={rom.name} ({rom_hash}), out={out_dir}, sheets={len(target_sheets)}, jobs={len(need_jobs)}, workers={a.jobs}", flush=True)
    res = pool.run_pool(
        need_jobs,
        lambda n: run_job(n, JOBS[n], rom, runs_dir, a.timeout),
        workers=a.jobs,
        key=key_for,
        marker=lambda n: runs_dir / n / "done",
        cost=lambda n: JOBS[n]["frames"] * (3 if JOBS[n].get("debugger") else 1),
    )
    failed = {k: v for k, v in res.items() if v.startswith("FAIL")}
    print(f"tour jobs: ok={sum(v=='ok' for v in res.values())}, skipped={sum(v=='skipped' for v in res.values())}, failed={len(failed)}", flush=True)
    if failed:
        for k, v in failed.items():
            print(f"  FAIL {k}: {v}", file=sys.stderr)
        return 1

    # Assemble contact sheets
    for sname in target_sheets:
        if sname == "29_widest_and_fixes_dlg":
            rc = build_viewer_sheet(rom, out_dir, rom_hash)
            if rc != 0:
                print(f"  FAIL viewer sheet {sname}: rc={rc}", file=sys.stderr)
                return 1
            print(f"  sheet {sname}.png ok", flush=True)
            continue
        tiles, sargs = SHEETS[sname]
        img_paths = [str(runs_dir / j / f) for j, f in tiles]
        missing = [p for p in img_paths if not Path(p).is_file()]
        if missing:
            print(f"  FAIL {sname}: missing shots {missing}", file=sys.stderr)
            return 1
        out_png = out_dir / f"{sname}.png"
        r = subprocess.run([sys.executable, "-X", "utf8", SHEET_PY, *img_paths, "--out", str(out_png), *sargs], cwd=ROOT)
        if r.returncode != 0:
            print(f"  FAIL sheet.py on {sname}", file=sys.stderr)
            return 1
    print(f"tour complete: {len(target_sheets)} sheets in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
