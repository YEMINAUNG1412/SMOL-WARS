# SMOL WARS

**Small armies. Big battles.**

Version: v0.10 · Standalone desktop edition

SMOL WARS is a single-player, turn-based 2D tactical strategy game for the Fall 2026 term project. It is inspired by Epic Little War Game. The player commands the blue army against a computer-controlled red army, captures territory, earns resources and recruits units. Victory comes from capturing the enemy headquarters with infantry or eliminating the opposing army.

## Features

- 12 × 9 tile battlefield with weighted movement, water, forests, roads and bridges.
- Three selectable maps: River Crossing, Twin Bridges and Forest Front.
- Three difficulty levels, based on enemy income (70%, 100%, 140%).
- Four unit classes with distinct movement, attack range and damage.
- Territory capture, turn-based income and recruitment at headquarters.
- Computer opponent that prioritizes finishing attacks and navigates toward enemy units and capture objectives.
- Procedurally drawn graphics, projectile effects, damage numbers and synthesized sound effects.
- Main menu, victory/defeat screen and replay.
- Terrain defense, automatic counterattacks, combat prediction and healing at friendly buildings.
- Unit experience, veteran and elite promotions, and a distinct sniper silhouette with a crosshair badge.

## Demo

### Main menu

![Map and difficulty selection](screenshots/menu.png)

### Battlefield

![Battlefield and unit movement range](screenshots/battle.png)

### Combat

![Combat prediction and tactical combat](screenshots/combat.png)

## Installation

Development environment: Windows, Python 3.9.6 and Pygame 2.6.1.

```bash
python -m pip install -r requirements.txt
python main.py
```

No external image or audio files are required. Audio is optional if the mixer cannot initialize.

## How to play

1. Select a battlefield and difficulty, then click Start Battle.
2. Left-click a friendly unit. Blue highlights indicate reachable tiles.
3. Click a reachable tile to move. Water blocks movement, occupied tiles block passage and forests cost two movement points; other traversable tiles cost one.
4. Click an enemy outlined in red to attack. A unit can move once and attack once per turn; attacking ends its movement.
5. Move infantry onto neutral or enemy outposts to capture them and increase income. Only infantry can capture buildings.
6. Use the recruitment buttons to buy units. New units spawn at the headquarters or an adjacent free land tile and become available next turn.
7. Click End Turn to let the computer act. Capture the opposing HQ with infantry or destroy all its units to win.

| Control | Action |
|---|---|
| Left mouse button | Select, move, attack and use menu buttons |
| M | Toggle sound effects |
| Esc | Return to main menu |
| R | Replay after victory or defeat |

## Unit statistics

| Unit | HP | Base damage | Movement | Range | Cost |
|---|---:|---:|---:|---:|---:|
| Infantry | 100 | 25 | 3 | 1 | 200 |
| Tank | 150 | 45 | 4 | 1–2 | 400 |
| Sniper | 70 | 45 | 2 | 2–3 | 300 |
| Artillery | 90 | 55 | 2 | 2–4 | 500 |

Snipers gain 20 damage against infantry and lose 25 against tanks. Artillery gains 15 damage against tanks. Attack range is measured using Manhattan distance. No line-of-sight blocking is implemented.

## Advanced tactics and experience

- Forests reduce incoming damage by 25%; headquarters and outposts reduce it by 20%. Forest cover takes precedence if both apply.
- A surviving defender automatically counterattacks for half its calculated damage when the attacker is within the defender’s attack range. Hover over an attackable opponent to preview both damage values.
- Units at friendly HQ or captured outposts restore up to 20 HP at the beginning of their team’s turn.
- Surviving units earn 1 XP for an attack or counterattack, 2 additional XP for a kill, and 2 XP for capturing an outpost.

| Rank | XP | Damage bonus |
|---|---:|---:|
| Recruit | 0–2 | 0 |
| Veteran | 3–6 | +5 |
| Elite | 7+ | +10 |

Promotions are marked with gold chevrons and shown in the selected unit panel. Both teams use the same progression rules.

## Economy

Both sides start with 500 credits and three units. The normal income is 150 per turn from HQ plus 100 per controlled outpost. Each map has four outposts. The enemy receives the selected difficulty multiplier and can recruit one unit per turn; the player can recruit while funds, free spawn tiles and the army limit permit. Each team has a maximum of ten units.

## Technical design

All game logic is in `main.py`. Units are represented by dictionaries and the map by a grid of terrain characters.

- `calculate_movement()` uses Dijkstra's shortest-path algorithm with a priority queue (`heapq`) to determine minimum movement costs within the unit's allowance.
- `distance_to_attack_tiles()` and `distance_to_goals()` use reverse multi-source Dijkstra searches to guide the opponent toward reachable objectives.
- `choose_target()` ranks targets by retaliation risk, kills and favorable damage exchanges; `enemy_action()` evaluates capture opportunities, attack range and remaining path costs. This is a rule-based AI, not machine learning.
- `start_enemy_turn()` and `update_enemy()` manage turn transitions, enemy recruitment and timed AI actions.
- `attack_unit()` applies damage and counterattacks, removes defeated units, awards XP and records visual effects.
- `capture()`, `income()` and `recruit()` manage the economy and conquest.
- Pygame handles input, rendering and sound. Sound effects are synthesized using sine waves, noise and amplitude envelopes.

## Project structure

```text
main.py           # Game source code
requirements.txt  # Pygame dependency
README.md         # Project documentation
LICENSE           # MIT license for project contributions
CREDITS.md        # Dependencies and acknowledgements
AI_USAGE.md       # AI-assisted development disclosure
.gitignore        # Local files excluded from Git
screenshots/      # Actual gameplay screenshots
```

## Development and testing

The project began as a Godot 3D prototype and was redesigned in Python/Pygame to prioritize complete gameplay. The desktop release candidate is v0.10, including the advanced combat and veteran systems. The separate experimental web edition is not included in this submission. The student selected the project concept and direction, configured the local environment, integrated code, debugged issues and tested the game iteratively. ChatGPT generated substantial portions of the implementation and documentation. See [AI_USAGE.md](AI_USAGE.md) for details.

The student reported passing final local tests for menu launch, movement/selection sounds, attack sounds, capture/recruitment sounds, mute and gameplay. The v0.10 source also passed a syntax check and non-graphical AI smoke tests covering all nine map/difficulty combinations. Final desktop visual/audio and complete-battle checks should be performed before submission. Known scope limitations: single-player skirmish only; no network multiplayer, campaign, save/load or learning-based AI.

## Credits and license

- Project maintainer: Ye Min Aung (Fall 2026 term project).
- Gameplay inspiration: *Epic Little War Game* by Rubicon Development. This project is independent and does not use that game's source code or proprietary assets.
- Python and Pygame 2.6.1 (LGPL 2.1); see [CREDITS.md](CREDITS.md).
- OpenAI ChatGPT: substantial AI-assisted implementation, debugging and documentation; see [AI_USAGE.md](AI_USAGE.md).

Project contributions are offered under the [MIT License](LICENSE), to the extent the maintainer has rights to license them. Third-party dependencies retain their own licenses.
