# Release playtest log

## 1.0 candidate, 2026-12-29

Track 1 SHA-1 `659ced7b85caa32e588313c3cd0477a8648c7824`

Three Codex playtesters used PCSX-Redux and `play.py` to sample all 15 groups in [the synopsis](synopsis.md).
Each started from a fresh warp on the same English build. Local evidence in `work/playtest/SESSION/`
includes input logs, states, screenshots and reports. See `tools/debug/playtest.py` for the starting routes.
The last step is the saved step after any rewind.

| Chapter | Session | Last step | What the tester saw |
|---|---|---|---|
| 1 | s00 | 0002 | Ayaka's map recap led to the house exterior twice. Up during the recap left the marker in place. |
| 2 | s01 | 0004 | Three new subtitles during the motorcycle vision, including the two-line caption. |
| 3 | s04 | 0005 | Walked to the office divider, opened the item menu and returned to the office. |
| 4 | s05 | 0002 | Three pages of hallway dialogue about the Locker Key and Shima's uniform. |
| 5 | s06 | 0002 | Opened the English item menu from the police office after a short fade. |
| 6 | s10 | 0004 | Read the partner-switching tutorial and three pages of Eiji and Shima's conversation. |
| 7 | s11 | 0005 | Walked past Shima in the alley, opened the menu and returned to the field. |
| 8 | s13 | 0002 | Examined the First Division desks. All three lines of Shima's description fit. |
| 9 | s16 | 0005 | The elevator scene faded into Shima's phone call. The restaurant name fit on line three. |
| 10 | s18 | 0003 | Read the classroom conversation about PAL tapes through the change in Ayaka's expression. |
| 11 | s19 | 0004 | Selected “The method of murder” from three options. Shima identified the knife. |
| 12 | s24 | 0005 | Advanced the tunnel dialogue through Emi's call for help. |
| 13 | s29 | 0003 | Moved the menu cursor and returned to the lab hallway. |
| 14 | s31 | 0004 | Moved Eiji, opened the item menu and returned to the new position. |
| 15 | s10_menu | 0004 | Moving to an empty slot cleared the photo label. Moving back restored it. Cross returned to the field. |

All 15 reports were clear. No bugs to export or waive. Each route covers a short interaction.
The warps omit earlier inventory and story flags. These checks did not test using the photos on a
target, every branch, audio by ear, real hardware or an uninterrupted playthrough.
