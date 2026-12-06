import pygame
import sys
import heapq
import math
import random
from array import array

WIDTH, HEIGHT = 1050, 680
COLS, ROWS, TILE = 12, 9, 60
OFFSET_X, OFFSET_Y = 30, 100
BACKGROUND = (20, 29, 38)
GRASS_1, GRASS_2 = (126, 166, 85), (113, 153, 74)
WATER, ROAD, FOREST = (65, 139, 185), (173, 157, 126), (45, 100, 55)
BLUE, RED = (65, 140, 240), (225, 75, 75)
WHITE, BLACK = (240, 240, 240), (25, 30, 35)
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
END_TURN = (800, 565, 200, 50)
RECRUIT_BUTTONS = {
    'infantry': (790, 478, 110, 34),
    'tank': (905, 478, 105, 34),
    'sniper': (790, 518, 110, 34),
    'artillery': (905, 518, 105, 34),
}
HQ = {'blue': (1, 1), 'red': (10, 7)}
# HP, base damage, movement, minimum range, maximum range, price
STATS = {
    'infantry': (100, 25, 3, 1, 1, 200),
    'tank': (150, 45, 4, 1, 2, 400),
    'sniper': (70, 45, 2, 2, 3, 300),
    'artillery': (90, 55, 2, 2, 4, 500),
}
COST = {kind: stats[-1] for kind, stats in STATS.items()}
ARMY_LIMIT = 10
terrain = [
    'GGFFGWGGFFGG',
    'GGGGGWGGGGGG',
    'RRRRRBRRRRRR',
    'GFGGGWGGGGFG',
    'GFFGGWGGFGGG',
    'GGGGGWGGFFGG',
    'RRRRRBRRRRRR',
    'GGFGGWGGGGGG',
    'GGGGGWGFFGGG'
]


# Each scenario keeps the same board size and starting armies.
MAPS = {
    'River Crossing': (tuple(terrain), ((3, 1), (4, 4), (7, 4), (8, 7))),
    'Twin Bridges': ((
        'GGFFGGWFFGGG',
        'RRRRRRBRRRRR',
        'GGFGGGWGGFGG',
        'GFGGFGWGGGGG',
        'GGGGGGWGGFGG',
        'GGFFGGWGGGGG',
        'GGGGGGWGGFGG',
        'RRRRRRBRRRRR',
        'GGFFGGWGGFGG',
    ), ((3, 2), (5, 5), (8, 3), (8, 7))),
    'Forest Front': ((
        'GFFGGGGGFFGG',
        'GGGGFFGGGGGG',
        'RRRRRRRRRRRR',
        'GGFGGFFGGFGG',
        'GFFGGGGGGFGG',
        'GGGGFFGGGGGG',
        'RRRRRRRRRRRR',
        'GGGGGFFGGGGG',
        'GFFGGGGGFFGG',
    ), ((3, 1), (4, 4), (7, 4), (8, 7))),
}
DIFFICULTIES = ('Easy', 'Normal', 'Hard')
map_name = 'River Crossing'
difficulty = 'Normal'
# Difficulty changes the computer's economy, not the player's unit stats.
MENU_MAPS = [(65, 200+i*93, 510, 79) for i in range(3)]
MENU_LEVELS = [(615+i*119, 245, 111, 48) for i in range(3)]
START_BUTTON = (615, 420, 349, 62)
QUIT_BUTTON = (615, 494, 349, 45)
MENU_BUTTON = (840, 27, 180, 42)
SOUND_BUTTON = (740, 27, 92, 42)
MENU_SOUND_BUTTON = (785, 550, 179, 42)
sounds = {}
sound_enabled = True


def init_audio():
    # Original synthesized effects; no external sound assets required.
    global sounds
    sounds = {}
    config = pygame.mixer.get_init()
    if not config or config[1] != -16:
        return
    rate, _, channels = config
    rng = random.Random(42)
    specs = {
        'click': (0.065, 740, 460, 0.0, 0.12),
        'move': (0.13, 310, 530, 0.15, 0.14),
        'shot': (0.18, 160, 55, 0.7, 0.23),
        'blast': (0.38, 95, 35, 0.65, 0.28),
        'capture': (0.32, 430, 880, 0.0, 0.16),
        'recruit': (0.18, 470, 710, 0.0, 0.16),
        'turn': (0.24, 330, 660, 0.0, 0.16),
        'victory': (0.65, 440, 880, 0.0, 0.20),
        'defeat': (0.65, 440, 110, 0.0, 0.20),
    }
    try:
        for name, (duration, start, end, noise, volume) in specs.items():
            pcm = array('h')
            length = max(1, int(rate * duration))
            phase = 0.0
            for i in range(length):
                t = i / length
                freq = start + (end - start) * t
                phase += 2 * math.pi * freq / rate
                envelope = min(1.0, i / max(1, rate * 0.008)) * (1-t)**1.5
                wave = (1-noise)*math.sin(phase) + noise*rng.uniform(-1, 1)
                sample = int(32767 * volume * envelope * wave)
                pcm.extend([sample] * channels)
            sounds[name] = pygame.mixer.Sound(buffer=pcm.tobytes())
    except (pygame.error, ValueError):
        sounds = {}


def play_sound(name):
    if sound_enabled and name in sounds:
        try:
            sounds[name].play()
        except pygame.error:
            pass


def toggle_sound():
    global sound_enabled
    sound_enabled = not sound_enabled
    if not sound_enabled and pygame.mixer.get_init():
        pygame.mixer.stop()
    elif sound_enabled:
        play_sound('click')


def sound_label(short=False):
    if not sounds:
        return 'No audio' if short else 'Audio unavailable'
    return ('SFX ON' if sound_enabled else 'SFX OFF') if short else ('Sound: ON (M)' if sound_enabled else 'Sound: OFF (M)')



def make_unit(x, y, team, kind):
    hp, damage, movement, min_range, attack_range, _ = STATS[kind]
    return dict(x=x, y=y, team=team, type=kind, hp=hp, max_hp=hp,
                damage=damage, movement=movement, min_range=min_range, range=attack_range,
                moved=False, attacked=False, xp=0)


def reset_game():
    global units, selected, reachable_tiles, turn, side, winner, ai_queue, next_ai_time, message, funds, outposts, effects, frame_time
    units = [make_unit(1, 2, 'blue', 'infantry'),
             make_unit(2, 3, 'blue', 'infantry'),
             make_unit(1, 5, 'blue', 'tank'),
             make_unit(10, 6, 'red', 'infantry'),
             make_unit(9, 4, 'red', 'infantry'),
             make_unit(10, 3, 'red', 'tank')]
    selected = None
    reachable_tiles = {}
    turn, side, winner = 1, 'blue', None
    ai_queue, next_ai_time = [], 0
    funds = {'blue': 500, 'red': 500}
    outposts = dict.fromkeys(MAPS[map_name][1])
    message = 'Capture outposts with infantry to earn income.'
    effects = []
    frame_time = 0


def position(unit):
    return unit['x'], unit['y']


def get_unit_at(x, y):
    return next((u for u in units if position(u) == (x, y)), None)


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbors(pos):
    for dx, dy in DIRECTIONS:
        x, y = pos[0] + dx, pos[1] + dy
        if 0 <= x < COLS and 0 <= y < ROWS and terrain[y][x] != 'W':
            yield (x, y)


def tile_cost(pos):
    return 2 if terrain[pos[1]][pos[0]] == 'F' else 1


def calculate_movement(unit):
    # Dijkstra: minimum movement cost, with water and occupied tiles blocked.
    if unit['moved']:
        return {}
    start = position(unit)
    costs = {start: 0}
    queue = [(0, start)]
    while queue:
        cost, pos = heapq.heappop(queue)
        if cost != costs[pos]:
            continue
        for nxt in neighbors(pos):
            if get_unit_at(*nxt) is not None:
                continue
            new_cost = cost + tile_cost(nxt)
            if new_cost <= unit['movement'] and new_cost < costs.get(nxt, float('inf')):
                costs[nxt] = new_cost
                heapq.heappush(queue, (new_cost, nxt))
    costs.pop(start)
    return costs


def can_attack(attacker, target):
    return (attacker['team'] != target['team'] and not attacker['attacked']
            and in_attack_range(attacker, position(attacker), position(target)))


def in_attack_range(unit, origin, target):
    return unit['min_range'] <= distance(origin, target) <= unit['range']


def unit_rank(unit):
    xp = unit['xp']
    return 2 if xp >= 7 else 1 if xp >= 3 else 0


def rank_name(unit):
    return ('Recruit', 'Veteran', 'Elite')[unit_rank(unit)]


def gain_xp(unit, amount):
    if unit not in units:
        return ''
    old_rank = unit_rank(unit)
    unit['xp'] += amount
    if unit_rank(unit) > old_rank:
        return f" {unit['type'].title()} promoted to {rank_name(unit)}!"
    return ''


def attack_damage(attacker, target, target_pos=None):
    # Snipers counter infantry; artillery counters armor.
    damage = attacker['damage'] + 5 * unit_rank(attacker)
    if attacker['type'] == 'sniper' and target['type'] == 'infantry':
        damage += 20
    elif attacker['type'] == 'sniper' and target['type'] == 'tank':
        damage -= 25
    elif attacker['type'] == 'artillery' and target['type'] == 'tank':
        damage += 15
    # Cover is determined by the defender's tile, not the attacker's.
    pos = position(target) if target_pos is None else target_pos
    if terrain[pos[1]][pos[0]] == 'F':
        damage = damage * 75 // 100
    elif pos in HQ.values() or pos in outposts:
        damage = damage * 80 // 100
    return max(1, damage)


def combat_preview(attacker, target, origin=None):
    """Return (attack damage, potential counter damage) without changing state."""
    origin = position(attacker) if origin is None else origin
    damage = attack_damage(attacker, target)
    counter = 0
    if target['hp'] > damage and in_attack_range(target, position(target), origin):
        counter = max(1, attack_damage(target, attacker, origin) // 2)
    return damage, counter


def repair_team(team):
    """Friendly buildings restore up to 20 HP at the start of each turn."""
    repaired = 0
    for unit in units:
        if unit['team'] != team:
            continue
        pos = position(unit)
        if pos == HQ[team] or outposts.get(pos) == team:
            amount = min(20, unit['max_hp'] - unit['hp'])
            unit['hp'] += amount
            repaired += amount
    return repaired


def check_winner():
    global winner, message, selected, reachable_tiles
    teams = {u['team'] for u in units}
    if len(teams) == 1:
        winner = next(iter(teams))
        play_sound('victory' if winner == 'blue' else 'defeat')
        selected = None
        reachable_tiles = {}
        message = 'All enemy units eliminated.' if winner == 'blue' else 'Your army has been defeated.'


def income(team):
    base = 150 + 100 * sum(owner == team for owner in outposts.values())
    if team == 'red':
        return base * {'Easy': 70, 'Normal': 100, 'Hard': 140}[difficulty] // 100
    return base


def capture(unit):
    global winner, selected, reachable_tiles, message
    if unit['type'] != 'infantry':
        return
    team, pos = unit['team'], position(unit)
    other = 'red' if team == 'blue' else 'blue'
    if pos == HQ[other]:
        winner = team
        play_sound('victory' if winner == 'blue' else 'defeat')
        selected, reachable_tiles = None, {}
        message = f'{team.title()} captured the enemy headquarters!'
    elif pos in outposts and outposts[pos] != team:
        outposts[pos] = team
        play_sound('capture')
        message = f'{team.title()} captured an outpost! +100 income per turn.'
        message += gain_xp(unit, 2)


def spawn_location(team):
    # Recruit at HQ or on an adjacent free land tile.
    return next((p for p in [HQ[team]] + list(neighbors(HQ[team]))
                 if get_unit_at(*p) is None), None)


def can_recruit(team, kind):
    return (not winner and funds[team] >= COST[kind]
            and sum(u['team'] == team for u in units) < ARMY_LIMIT
            and spawn_location(team) is not None)


def recruit(team, kind):
    global message
    if not can_recruit(team, kind):
        return False
    p = spawn_location(team)
    unit = make_unit(*p, team, kind)
    unit['moved'] = unit['attacked'] = True
    units.append(unit)
    funds[team] -= COST[kind]
    play_sound('recruit')
    message = f'{team.title()} recruited {kind}. Ready next turn.'
    return True


def attack_unit(attacker, target):
    global message, selected, reachable_tiles
    if winner or attacker not in units or target not in units or not can_attack(attacker, target):
        return False
    damage, counter = combat_preview(attacker, target)
    play_sound('blast' if attacker['type'] in ('tank', 'artillery') or damage >= target['hp'] else 'shot')
    effects.append((frame_time, position(attacker), position(target), damage, damage >= target['hp']))
    target['hp'] -= damage
    attacker['attacked'] = attacker['moved'] = True
    message = f"{attacker['team'].title()} {attacker['type']} hit for {damage}."
    killed = target['hp'] <= 0
    if killed:
        units.remove(target)
        message += ' Target destroyed!'
    elif counter:
        effects.append((frame_time + 160, position(target), position(attacker), counter, counter >= attacker['hp']))
        attacker['hp'] -= counter
        message += f' Counter: {counter} damage.'
        if attacker['hp'] <= 0:
            units.remove(attacker)
            message += ' Attacker destroyed!'
            if selected is attacker:
                selected, reachable_tiles = None, {}
    # Award experience only after the exchange, so previews stay accurate.
    if attacker in units:
        message += gain_xp(attacker, 1 + 2 * killed)
    if counter and target in units:
        message += gain_xp(target, 1 + 2 * (attacker not in units))
    check_winner()
    return True


def reset_actions(team):
    for u in units:
        if u['team'] == team:
            u['moved'] = False
            u['attacked'] = False


def start_enemy_turn(now):
    global side, selected, reachable_tiles, ai_queue, next_ai_time, message
    if side != 'blue' or winner:
        return
    side = 'red'
    play_sound('turn')
    selected, reachable_tiles = None, {}
    reset_actions('red')
    funds['red'] += income('red')
    repair_team('red')
    ai_queue = [u for u in units if u['team'] == 'red']
    # One AI purchase per turn; new units cannot act until the next turn.
    red_infantry = sum(u['team'] == 'red' and u['type'] == 'infantry' for u in units)
    counts = {k: sum(u['team'] == 'red' and u['type'] == k for u in units) for k in STATS}
    order = ['infantry', 'tank', 'sniper', 'artillery'] if red_infantry < 2 else sorted(
        ['tank', 'sniper', 'artillery'], key=lambda k: (counts[k], COST[k])) + ['infantry']
    for kind in order:
        if recruit('red', kind):
            break
    next_ai_time = now + 400
    message = 'Enemy is planning its moves...'


def distance_to_attack_tiles(unit, enemies):
    # Reverse Dijkstra, starting from all legal positions in attack range.
    # This lets the AI find a bridge instead of walking into the river.
    blocked = {position(u) for u in units if u is not unit}
    goals = []
    for y in range(ROWS):
        for x in range(COLS):
            p = (x, y)
            if terrain[y][x] != 'W' and p not in blocked and any(
                    in_attack_range(unit, p, position(e)) for e in enemies):
                goals.append(p)
    costs = {p: 0 for p in goals}
    queue = [(0, p) for p in goals]
    heapq.heapify(queue)
    while queue:
        cost, pos = heapq.heappop(queue)
        if cost != costs[pos]:
            continue
        for prev in neighbors(pos):
            if prev in blocked:
                continue
            new_cost = cost + tile_cost(pos)
            if new_cost < costs.get(prev, float('inf')):
                costs[prev] = new_cost
                heapq.heappush(queue, (new_cost, prev))
    return costs


def choose_target(unit, enemies):
    targets = [e for e in enemies if can_attack(unit, e)]
    if not targets:
        return None
    # Prefer nonlethal retaliation, then kills and favorable exchanges.
    def rank(e):
        hit, reply = combat_preview(unit, e)
        return (reply >= unit['hp'], hit < e['hp'], -(min(hit, e['hp']) - reply), e['hp'])
    return min(targets, key=rank)


def distance_to_goals(unit, goals):
    blocked = {position(u) for u in units if u is not unit}
    costs = {p: 0 for p in goals if p not in blocked}
    queue = [(0, p) for p in costs]
    heapq.heapify(queue)
    while queue:
        cost, pos = heapq.heappop(queue)
        if costs[pos] != cost:
            continue
        for prev in neighbors(pos):
            if prev in blocked:
                continue
            new_cost = cost + tile_cost(pos)
            if new_cost < costs.get(prev, float('inf')):
                costs[prev] = new_cost
                heapq.heappush(queue, (new_cost, prev))
    return costs


def enemy_action(unit):
    global message
    enemies = [u for u in units if u['team'] == 'blue']
    if not enemies:
        return
    moves = calculate_movement(unit)
    if unit['type'] == 'infantry':
        # Capture HQ first, then any available outpost this turn.
        goals = [HQ['blue']] + [p for p, owner in outposts.items() if owner != 'red']
        immediate = [p for p in goals if p in moves]
        if immediate:
            best = min(immediate, key=lambda p: (p != HQ['blue'], moves[p], p))
            unit['x'], unit['y'] = best
            unit['moved'] = True
            play_sound('move')
            capture(unit)
            if not winner:
                target = choose_target(unit, enemies)
                if target is not None:
                    attack_unit(unit, target)
            return
    target = choose_target(unit, enemies)
    if target is not None:
        attack_unit(unit, target)
        return
    route_cost = distance_to_attack_tiles(unit, enemies)
    current = position(unit)
    if unit['type'] == 'infantry':
        objectives = [p for p, owner in outposts.items() if owner != 'red'] + [HQ['blue']]
        capture_cost = distance_to_goals(unit, objectives)
        if capture_cost.get(current, float('inf')) <= route_cost.get(current, float('inf')) + 2 and current in capture_cost:
            route_cost = capture_cost
    if moves:
        # Prefer reachable tiles which allow an immediate attack; otherwise
        # minimize remaining path cost to an attack position.
        def rank(p):
            in_range = [e for e in enemies if in_attack_range(unit, p, position(e))]
            if in_range:
                return (0, min((combat_preview(unit, e, p)[1] >= unit['hp'],
                                -(min(combat_preview(unit, e, p)[0], e['hp']) - combat_preview(unit, e, p)[1]))
                               for e in in_range), moves.get(p, 0), p)
            return (1, route_cost.get(p, float('inf')), moves.get(p, 0), p)
        best = min([current] + list(moves), key=rank)
        if best != current:
            unit['x'], unit['y'] = best
            unit['moved'] = True
            play_sound('move')
            message = f"Enemy {unit['type']} advanced."
            capture(unit)
            if winner:
                return
        else:
            message = f"Enemy {unit['type']} held position."
    target = choose_target(unit, enemies)
    if target is not None:
        attack_unit(unit, target)


def update_enemy(now):
    global side, turn, next_ai_time, message
    if side != 'red' or winner or now < next_ai_time:
        return
    if ai_queue:
        unit = ai_queue.pop(0)
        if unit in units:
            enemy_action(unit)
        next_ai_time = now + 600
    else:
        side = 'blue'
        play_sound('turn')
        turn += 1
        reset_actions('blue')
        funds['blue'] += income('blue')
        repaired = repair_team('blue')
        message = f'Your turn. +${income("blue")} income. {repaired} HP repaired.'


def draw_text(text, x, y, color=WHITE, text_font=None):
    screen.blit((text_font or font).render(str(text), True, color), (x, y))


def build_map_surface():
    # A deterministic decorative layer; no effect on terrain or gameplay.
    layer = pygame.Surface((COLS*TILE, ROWS*TILE))
    for y in range(ROWS):
        for x in range(COLS):
            px, py = x*TILE, y*TILE
            tile = terrain[y][x]
            rng = random.Random(x + y*COLS + 45)
            grass = (139, 173, 94) if (x+y)%2 == 0 else (130, 165, 87)
            color = {'W': (57, 137, 168), 'R': (156, 151, 131), 'B': (153, 111, 70)}.get(tile, grass)
            pygame.draw.rect(layer, color, (px,py,TILE,TILE))
            if tile in ('G','F'):
                for _ in range(13):
                    a,b = rng.randrange(4,56), rng.randrange(4,56)
                    pygame.draw.line(layer, (107,145,75), (px+a,py+b), (px+a+2,py+b-3), 1)
            if tile == 'W':
                for i in range(5):
                    a,b = rng.randrange(6,37), rng.randrange(5,56)
                    pygame.draw.line(layer,(91,170,194),(px+a,py+b),(px+a+14,py+b),2)
                pygame.draw.line(layer,(75,155,177),(px+2,py),(px+2,py+60),3)
            elif tile == 'R':
                pygame.draw.rect(layer,(112,112,103),(px,py+5,60,50))
                pygame.draw.line(layer,(203,196,172),(px,py+8),(px+60,py+8),2)
                pygame.draw.line(layer,(203,196,172),(px,py+51),(px+60,py+51),2)
                for a in (5,34):
                    pygame.draw.line(layer,(224,211,169),(px+a,py+30),(px+a+19,py+30),2)
            elif tile == 'B':
                for a in range(0,60,10):
                    pygame.draw.rect(layer,(180,139,85),(px+a,py+5,9,50),border_radius=1)
                for b in (7,51):
                    pygame.draw.line(layer,(90,67,49),(px,py+b),(px+60,py+b),4)
            elif tile == 'F':
                for a,b in ((16,20),(42,30),(23,48)):
                    pygame.draw.ellipse(layer,(82,117,66),(px+a-10,py+b-1,26,12))
                    pygame.draw.rect(layer,(109,78,48),(px+a-3,py+b-4,6,12))
                    pygame.draw.polygon(layer,(45,91,59),[(px+a,py+b-22),(px+a-13,py+b+2),(px+a+13,py+b+2)])
                    pygame.draw.polygon(layer,(66,124,72),[(px+a,py+b-25),(px+a-11,py+b-3),(px+a+9,py+b-3)])
            pygame.draw.rect(layer,(70,96,74),(px,py,60,60),1)
    return layer


def draw_map():
    screen.blit(map_surface,(OFFSET_X,OFFSET_Y))


def draw_movement_range():
    overlay = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    overlay.fill((60, 180, 255, 95))
    for x, y in reachable_tiles:
        px, py = OFFSET_X + x * TILE, OFFSET_Y + y * TILE
        screen.blit(overlay, (px, py))
        pygame.draw.rect(screen, (100, 210, 255), (px + 2, py + 2, TILE - 4, TILE - 4), 2)


def draw_attack_range():
    if selected is not None:
        for u in units:
            if can_attack(selected, u):
                px, py = OFFSET_X + u['x'] * TILE, OFFSET_Y + u['y'] * TILE
                pygame.draw.rect(screen, (255, 65, 65), (px + 2, py + 2, TILE - 4, TILE - 4), 3)


def draw_building(x,y,color,hq=False):
    px,py = OFFSET_X+x*TILE, OFFSET_Y+y*TILE
    pygame.draw.ellipse(screen,(75,99,64),(px+3,py+39,54,17))
    pygame.draw.rect(screen,(85,91,89),(px+9,py+20,43,33),border_radius=4)
    pygame.draw.rect(screen,(213,215,199),(px+9,py+16,39,31),border_radius=3)
    pygame.draw.polygon(screen,color,[(px+5,py+17),(px+17,py+6),(px+46,py+6),(px+54,py+17),(px+45,py+27),(px+12,py+27)])
    pygame.draw.line(screen,tuple(min(255,c+40) for c in color),(px+17,py+8),(px+45,py+8),3)
    pygame.draw.rect(screen,(53,65,71),(px+24,py+32,12,15),border_radius=2)
    pygame.draw.rect(screen,(102,171,188),(px+12,py+32,8,6),border_radius=1)
    pygame.draw.line(screen,BLACK,(px+49,py+30),(px+49,py+2),2)
    pygame.draw.polygon(screen,color,[(px+50,py+2),(px+59,py+7),(px+50,py+12)])
    label = tiny_font.render('HQ' if hq else '$',True,WHITE)
    screen.blit(label,label.get_rect(center=(px+30,py+18)))


def draw_base(x,y,color):
    draw_building(x,y,color,True)


def draw_outposts():
    for (x,y), owner in outposts.items():
        draw_building(x,y,BLUE if owner=='blue' else RED if owner=='red' else (188,151,66))


def draw_units():
    for u in units:
        x,y = OFFSET_X+u['x']*TILE+30, OFFSET_Y+u['y']*TILE+30
        color = BLUE if u['team']=='blue' else RED
        light = tuple(min(255,c+42) for c in color)
        dark = tuple(int(c*.64) for c in color)
        d = 1 if u['team']=='blue' else -1
        pygame.draw.ellipse(screen,(52,76,52),(x-24,y+13,49,13))
        if u is selected:
            pygame.draw.rect(screen,(255,222,96),(x-29,y-29,58,58),3,border_radius=6)
        if u['type'] == 'infantry':
            for a in (-8,8):
                pygame.draw.ellipse(screen,BLACK,(x+a-5,y+12,10,10))
            pygame.draw.rect(screen,dark,(x-13,y-5,26,24),border_radius=8)
            pygame.draw.rect(screen,color,(x-12,y-6,24,19),border_radius=7)
            pygame.draw.circle(screen,(238,196,152),(x,y-8),10)
            pygame.draw.arc(screen,dark,(x-13,y-22,26,25),0,math.pi,10)
            pygame.draw.line(screen,light,(x-9,y-15),(x+7,y-15),2)
            pygame.draw.line(screen,BLACK,(x+d*5,y+7),(x+d*22,y+7),6)
            pygame.draw.circle(screen,(238,196,152),(x+d*9,y+8),4)
        elif u['type'] == 'sniper':
            # Distinct crouched silhouette, hood, long rifle and class badge.
            pygame.draw.ellipse(screen,BLACK,(x-11,y+13,10,8))
            pygame.draw.ellipse(screen,BLACK,(x+1,y+13,10,8))
            pygame.draw.polygon(screen,(34,72,48),[(x-14,y+12),(x-8,y-2),(x+7,y-2),(x+14,y+12)])
            pygame.draw.rect(screen,color,(x-10,y-4,20,14),border_radius=6)
            pygame.draw.circle(screen,(226,188,148),(x,y-11),8)
            pygame.draw.arc(screen,(34,72,48),(x-11,y-22,22,20),0,math.pi,8)
            pygame.draw.line(screen,(220,240,245),(x-4,y-12),(x+5,y-12),2)
            pygame.draw.line(screen,BLACK,(x+d*2,y+2),(x+d*27,y-1),6)
            pygame.draw.line(screen,(90,90,100),(x+d*2,y+1),(x+d*27,y-2),3)
            pygame.draw.rect(screen,(190,214,220),(x+d*10-4,y-6,8,4),border_radius=1)
            pygame.draw.line(screen,BLACK,(x+d*22,y+1),(x+d*18,y+8),2)
            pygame.draw.line(screen,BLACK,(x+d*22,y+1),(x+d*26,y+8),2)
            bx,by = x+19,y-17
            pygame.draw.circle(screen,BLACK,(bx,by),8)
            pygame.draw.circle(screen,WHITE,(bx,by),6,1)
            pygame.draw.line(screen,WHITE,(bx-4,by),(bx+4,by),1)
            pygame.draw.line(screen,WHITE,(bx,by-4),(bx,by+4),1)
        else:
            for a in (-16,10):
                pygame.draw.rect(screen,(38,43,46),(x-22,y+a,44,12),border_radius=4)
                for b in range(-17,20,7):
                    pygame.draw.line(screen,(81,88,89),(x+b,y+a+2),(x+b,y+a+9),2)
            pygame.draw.rect(screen,dark,(x-19,y-12,38,28),border_radius=5)
            pygame.draw.rect(screen,color,(x-19,y-15,38,27),border_radius=5)
            pygame.draw.line(screen,light,(x-14,y-12),(x+14,y-12),2)
            if u['type']=='tank':
                pygame.draw.circle(screen,dark,(x,y),13)
                pygame.draw.circle(screen,light,(x,y-3),10)
                pygame.draw.line(screen,BLACK,(x,y-3),(x+d*27,y-3),9)
                pygame.draw.line(screen,color,(x,y-4),(x+d*26,y-4),5)
            else:
                pygame.draw.rect(screen,dark,(x-13,y-9,25,17),border_radius=4)
                pygame.draw.line(screen,BLACK,(x-d*10,y+5),(x+d*26,y-18),12)
                pygame.draw.line(screen,light,(x-d*10,y+4),(x+d*26,y-19),6)
        ratio = u['hp']/u['max_hp']
        hp_color = (117,225,109) if ratio>.6 else (240,200,60) if ratio>.3 else (240,65,65)
        pygame.draw.rect(screen,BLACK,(x-21,y-28,42,7),border_radius=3)
        pygame.draw.rect(screen,hp_color,(x-19,y-26,max(1,int(38*ratio)),3),border_radius=1)
        # Gold chevrons mark veteran (one) and elite (two) units.
        for i in range(unit_rank(u)):
            bx, by = x-20+i*10, y+20
            pygame.draw.rect(screen,BLACK,(bx-5,by-5,10,10),border_radius=2)
            pygame.draw.lines(screen,(255,211,92),False,[(bx-4,by+2),(bx,by-3),(bx+4,by+2)],2)
        if u['team']==side and u['moved'] and u['attacked']:
            pygame.draw.circle(screen,WHITE,(x+22,y+22),4)


def draw_effects(now):
    # Cosmetic projectile, impact particles and floating damage numbers.
    for effect in effects[:]:
        born, origin, target, damage, destroyed = effect
        age = now-born
        if age < 0:
            continue
        if age>=850:
            effects.remove(effect)
            continue
        ax,ay = OFFSET_X+origin[0]*TILE+30, OFFSET_Y+origin[1]*TILE+30
        bx,by = OFFSET_X+target[0]*TILE+30, OFFSET_Y+target[1]*TILE+30
        if age<110:
            t = age/110
            pygame.draw.line(screen,(255,224,134),(ax,ay),(int(ax+(bx-ax)*t),int(ay+(by-ay)*t)),4)
        if 80<=age<380:
            t=(age-80)/300
            for i in range(9):
                a=i*math.tau/9
                r=4+t*25
                pygame.draw.circle(screen,(255,185,71) if i%2 else (255,234,157),(int(bx+math.cos(a)*r),int(by+math.sin(a)*r)),max(1,int(5*(1-t))))
        if age>=100:
            label=small_font.render(f'-{damage}'+(' KO' if destroyed else ''),True,(255,230,145))
            screen.blit(label,label.get_rect(center=(bx,by-18-int(age/30))))


def draw_ui():
    draw_text('SMOL WARS', 30, 16, WHITE, title_font)
    draw_text('SMALL ARMIES. BIG BATTLES.', 33, 59, (149,175,190), tiny_font)
    draw_text(f'TURN {turn:02d}', 625, 35)
    draw_text(f'{map_name} / {difficulty}', 395, 59, (149,175,190), tiny_font)
    menu_button(MENU_BUTTON, 'MAIN MENU', False)
    menu_button(SOUND_BUTTON, sound_label(True), bool(sounds) and sound_enabled, tiny_font)
    pygame.draw.rect(screen, (35, 45, 58), (780, 100, 240, 540), border_radius=12)
    draw_text('BLUE TURN' if side == 'blue' else 'RED TURN', 800, 120, BLUE if side == 'blue' else RED)
    draw_text('Cover / counters / promotions', 800, 151, WHITE, small_font)
    draw_text(f"Funds: ${funds['blue']}", 800, 185)
    draw_text(f"Income: +${income('blue')}/turn", 800, 215, (145, 220, 135), small_font)
    draw_text(f"Outposts: {sum(v == 'blue' for v in outposts.values())}/{len(outposts)}", 800, 240, WHITE, small_font)
    draw_text(f"Army: {sum(u['team'] == 'blue' for u in units)}/{ARMY_LIMIT}", 800, 270)
    draw_text(f"Enemy units: {sum(u['team'] == 'red' for u in units)}", 800, 298, RED, small_font)
    if selected:
        draw_text(f"{selected['type'].upper()} / {rank_name(selected)}", 800, 332, WHITE, small_font)
        draw_text(f"HP: {selected['hp']}/{selected['max_hp']}   XP: {selected['xp']}", 800, 360, WHITE, small_font)
        draw_text(f"Damage: {selected['damage'] + 5 * unit_rank(selected)} | Range: {selected['min_range']}-{selected['range']}", 800, 384, WHITE, small_font)
        tip = {'sniper': '+20 vs infantry, -25 vs tanks', 'artillery': '+15 damage vs tanks', 'infantry': 'Can capture buildings', 'tank': 'Heavy frontline armor'}[selected['type']]
        mx, my = pygame.mouse.get_pos()
        hovered = get_unit_at((mx-OFFSET_X)//TILE, (my-OFFSET_Y)//TILE)
        if hovered is not None and can_attack(selected, hovered):
            hit, reply = combat_preview(selected, hovered)
            tip = f'Preview: hit {hit} | counter {reply}'
        draw_text(tip, 800, 430, WHITE, tiny_font)
        draw_text(('Move used' if selected['moved'] else 'Move ready') + ' / ' + ('Attack used' if selected['attacked'] else 'Attack ready'), 800, 408, WHITE, small_font)
    else:
        draw_text('Select a friendly unit', 800, 347, WHITE, small_font)
    draw_text('RECRUIT AT HQ', 800, 455, WHITE, small_font)
    for kind, rect in RECRUIT_BUTTONS.items():
        enabled = side == 'blue' and can_recruit('blue', kind)
        pygame.draw.rect(screen, (46, 102, 164) if enabled else (65, 73, 82), rect, border_radius=6)
        label = tiny_font.render(f'{kind.title()} ${COST[kind]}', True, WHITE)
        screen.blit(label, label.get_rect(center=pygame.Rect(rect).center))
    active = side == 'blue' and not winner
    pygame.draw.rect(screen, BLUE if active else (70, 77, 86), END_TURN, border_radius=8)
    label = font.render('END TURN' if active else 'ENEMY TURN' if not winner else 'GAME OVER', True, WHITE)
    screen.blit(label, label.get_rect(center=pygame.Rect(END_TURN).center))
    draw_text(message, 30, 650, WHITE, small_font)
    if winner:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 165))
        screen.blit(overlay, (0, 0))
        pygame.draw.rect(screen, BACKGROUND, (285, 240, 480, 200), border_radius=14)
        title = title_font.render('VICTORY!' if winner == 'blue' else 'DEFEAT', True, BLUE if winner == 'blue' else RED)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 292)))
        line = font.render('R: Replay   |   Esc: Main menu', True, WHITE)
        screen.blit(line, line.get_rect(center=(WIDTH // 2, 365)))


def handle_click(mx, my, now):
    global selected, reachable_tiles, message
    if side != 'blue' or winner:
        return
    if pygame.Rect(END_TURN).collidepoint(mx, my):
        start_enemy_turn(now)
        return
    for kind, rect in RECRUIT_BUTTONS.items():
        if pygame.Rect(rect).collidepoint(mx, my):
            if recruit('blue', kind):
                selected, reachable_tiles = None, {}
            else:
                message = 'Cannot recruit: check funds, army limit or free HQ tiles.'
            return
    gx, gy = (mx - OFFSET_X) // TILE, (my - OFFSET_Y) // TILE
    if not (0 <= gx < COLS and 0 <= gy < ROWS):
        return
    clicked = get_unit_at(gx, gy)
    if clicked and clicked['team'] == 'blue':
        selected = clicked
        play_sound('click')
        reachable_tiles = calculate_movement(selected)
    elif selected and clicked and clicked['team'] == 'red':
        if attack_unit(selected, clicked):
            reachable_tiles = {}
        else:
            message = 'Enemy out of range, or attack already used.'
    elif selected and (gx, gy) in reachable_tiles:
        selected['x'], selected['y'] = gx, gy
        selected['moved'] = True
        play_sound('move')
        reachable_tiles = {}
        message = 'Unit moved. Attack an enemy if in range.'
        capture(selected)
    else:
        selected, reachable_tiles = None, {}


def menu_button(rect, label, active=False, text_font=None):
    color = (47, 111, 179) if active else (43, 58, 73)
    if pygame.Rect(rect).collidepoint(pygame.mouse.get_pos()):
        color = tuple(min(255, c+16) for c in color)
    pygame.draw.rect(screen, color, rect, border_radius=9)
    if active:
        pygame.draw.rect(screen, (125, 202, 255), rect, 2, border_radius=9)
    image = (text_font or font).render(label, True, WHITE)
    screen.blit(image, image.get_rect(center=pygame.Rect(rect).center))


def draw_menu():
    screen.fill(BACKGROUND)
    draw_text('SMOL WARS', 65, 38, WHITE, menu_title_font)
    draw_text('SMALL ARMIES. BIG BATTLES.', 68, 105, (148, 175, 192), font)
    pygame.draw.line(screen, (61, 84, 102), (65, 150), (965, 150), 2)
    draw_text('01  SELECT BATTLEFIELD', 65, 168, WHITE, font)
    descriptions = ['Two routes across a central river', 'A wider front with distant crossings', 'Open roads and dense forest cover']
    colors = {'G': (139,173,94), 'F': (45,100,55), 'W': WATER, 'R': ROAD, 'B': (153,111,70)}
    for i, (name, (layout, _)) in enumerate(MAPS.items()):
        rect = MENU_MAPS[i]
        menu_button(rect, '', name == map_name)
        x, y, _, _ = rect
        for row, line in enumerate(layout):
            for col, tile in enumerate(line):
                pygame.draw.rect(screen, colors[tile], (x+13+col*7,y+8+row*7,7,7))
        draw_text(name, x+115, y+13, WHITE, font)
        draw_text(descriptions[i], x+115, y+44, (180,202,215), small_font)
    draw_text('02  SELECT DIFFICULTY', 615, 168, WHITE, font)
    draw_text('Computer income multiplier', 615, 208, (149,175,190), small_font)
    for level, rect in zip(DIFFICULTIES, MENU_LEVELS):
        menu_button(rect, level, difficulty == level)
    draw_text({'Easy': 'Easy: 70% enemy income', 'Normal': 'Normal: equal economy', 'Hard': 'Hard: 140% enemy income'}[difficulty], 615, 315, WHITE, small_font)
    draw_text('Earn XP in battle. Protect veteran units.', 615, 350, (180,202,215), small_font)
    draw_text('Capture the enemy HQ or defeat its army.', 615, 374, (180,202,215), small_font)
    menu_button(START_BUTTON, 'START BATTLE', True)
    menu_button(QUIT_BUTTON, 'QUIT GAME')
    menu_button(MENU_SOUND_BUTTON, sound_label(), bool(sounds) and sound_enabled, small_font)
    draw_text('Mouse: select, move and attack   |   Esc: return to menu   |   R: replay after battle', 65, 620, (149,175,190), small_font)
    draw_text('v0.10  /  Single-player skirmish', 65, 650, (149,175,190), tiny_font)


def begin_battle():
    global terrain, map_surface
    terrain = list(MAPS[map_name][0])
    reset_game()
    map_surface = build_map_surface()


def main():
    global screen, font, small_font, title_font, tiny_font, map_surface, frame_time, menu_title_font, map_name, difficulty
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    init_audio()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('SMOL WARS')
    clock = pygame.time.Clock()
    font = pygame.font.SysFont('arial', 20, bold=True)
    small_font = pygame.font.SysFont('arial', 16, bold=True)
    tiny_font = pygame.font.SysFont('arial', 13, bold=True)
    title_font = pygame.font.SysFont('arial', 36, bold=True)
    menu_title_font = pygame.font.SysFont('arial', 58, bold=True)
    begin_battle()
    mode = 'menu'
    running = True
    while running:
        now = pygame.time.get_ticks()
        frame_time = now
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    toggle_sound()
                elif event.key == pygame.K_ESCAPE and mode == 'battle':
                    mode = 'menu'
                elif event.key == pygame.K_r and mode == 'battle' and winner:
                    begin_battle()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if mode == 'menu':
                    if pygame.Rect(MENU_SOUND_BUTTON).collidepoint(event.pos):
                        toggle_sound()
                        continue
                    for name, rect in zip(MAPS, MENU_MAPS):
                        if pygame.Rect(rect).collidepoint(event.pos):
                            map_name = name
                            play_sound('click')
                    for level, rect in zip(DIFFICULTIES, MENU_LEVELS):
                        if pygame.Rect(rect).collidepoint(event.pos):
                            difficulty = level
                            play_sound('click')
                    if pygame.Rect(START_BUTTON).collidepoint(event.pos):
                        begin_battle()
                        mode = 'battle'
                        play_sound('turn')
                    elif pygame.Rect(QUIT_BUTTON).collidepoint(event.pos):
                        running = False
                elif pygame.Rect(SOUND_BUTTON).collidepoint(event.pos):
                    toggle_sound()
                elif pygame.Rect(MENU_BUTTON).collidepoint(event.pos):
                    mode = 'menu'
                else:
                    handle_click(*event.pos, now)
        if mode == 'menu':
            draw_menu()
        else:
            update_enemy(now)
            screen.fill(BACKGROUND)
            draw_map()
            draw_movement_range()
            draw_base(*HQ['blue'], BLUE)
            draw_base(*HQ['red'], RED)
            draw_outposts()
            draw_units()
            draw_attack_range()
            draw_effects(now)
            draw_ui()
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()
    sys.exit()


if __name__ == '__main__':
    main()
