RattlDOOM: Doom in Rattle, with proofs.

  ./rattldoom              title page and menus
  ./rattldoom -skill 2     straight into the first level

Arrows move and turn, Shift runs, comma and period side-step, Ctrl fires, Space opens doors,
1-7 choose a weapon, Tab opens the map, Esc the menu.

It needs 64-bit Linux and a processor with AVX2. Nothing has to be installed.
Sessions and saved games go to ~/.local/share/rattldoom.

lib/rattlive       the game, built with its proofs from commit @COMMIT@
lib/shim           window, keyboard, clock and sound: a small C program outside the proofs, with SDL @SDL@ inside
lib/freedoom1.wad  the levels, pictures and music of Freedoom: Phase 1

Source: https://github.com/SuarezPM/RattlDOOM/tree/@COMMIT@
Licences: licenses/. The game is GPL-2.0-or-later, Freedoom BSD-3-Clause (two of its lumps GPL-2.0-or-later), SDL zlib.
