# chopsticks2v2.py
# 단축키 오버레이, F11 전체화면, 규칙 가시성, 타이틀 단순 볼드 적용

import pygame
import sys, os, json, time, re, math
from collections import defaultdict

# ============================== SETTINGS ======================================
BASE_WIDTH, BASE_HEIGHT = 1180, 760   # 기본 창 크기
WIDTH, HEIGHT = BASE_WIDTH, BASE_HEIGHT
FPS = 60

# 팀 시계(기본값)
DEFAULT_BASE_TIME = 180  # 초
DEFAULT_INCREMENT = 2    # 초
TIMEOUT_LOSS = True

# 고정 색(테마 비의존)
WHITE=(245,245,245); BLACK=(22,22,22); GRAY=(145,145,145)
RED=(222,84,84); BLUE=(75,120,230); GREEN=(60,180,110); YELLOW=(240,210,80)

# 테마 시스템 -------------------------------------------------
THEMES = {
    "Classic": {"BG": (250,250,253), "PANEL": (242,244,248), "DARK": (36,44,62), "LIGHT": (226,230,236), "animated": None},
    "Midnight": {"BG": (20,22,27), "PANEL": (34,38,46), "DARK": (230,235,245), "LIGHT": (70,76,92), "animated": None},
    "Solar": {"BG": (253,251,235), "PANEL": (250,244,207), "DARK": (47,41,30), "LIGHT": (240,228,173), "animated": None},
    "Forest": {"BG": (236,245,239), "PANEL": (214,235,220), "DARK": (24,56,40), "LIGHT": (191,219,199), "animated": None},
    "Contrast": {"BG": (255,255,255), "PANEL": (230,230,230), "DARK": (0,0,0), "LIGHT": (210,210,210), "animated": None},
    "Neon": {"BG": (12,14,20), "PANEL": (24,28,40), "DARK": (235,240,255), "LIGHT": (80,90,120), "animated": "neon"},
    "Ocean": {"BG": (16,44,66), "PANEL": (26,62,92), "DARK": (230,240,255), "LIGHT": (86,130,163), "animated": "ocean"},
    "Candy": {"BG": (255,246,252), "PANEL": (250,232,244), "DARK": (60,34,58), "LIGHT": (240,205,230), "animated": "candy"},
    "CRT": {"BG": (16,16,16), "PANEL": (32,32,32), "DARK": (230,230,230), "LIGHT": (70,70,70), "animated": "crt"},
    "Sunset": {"BG": (28,18,24), "PANEL": (44,30,38), "DARK": (245,235,225), "LIGHT": (88,54,62), "animated": "sunset"},
    "Matrix": {"BG": (6,10,6), "PANEL": (16,22,16), "DARK": (210,255,210), "LIGHT": (40,60,40), "animated": "matrix"},
    "Aurora": {"BG": (10,14,24), "PANEL": (22,26,40), "DARK": (225,240,255), "LIGHT": (64,78,110), "animated": "aurora"},
    "Lava": {"BG": (30,10,6), "PANEL": (44,18,10), "DARK": (255,230,210), "LIGHT": (100,40,24), "animated": "lava"},
    "Vaporwave": {"BG": (230,240,255), "PANEL": (212,224,250), "DARK": (40,40,80), "LIGHT": (196,210,245), "animated": "vapor"},
    "Snow": {"BG": (238,243,252), "PANEL": (224,234,248), "DARK": (34,42,62), "LIGHT": (206,220,242), "animated": "snow"},
    "Rainbow": {"BG": (18,18,22), "PANEL": (28,28,36), "DARK": (240,240,255), "LIGHT": (70,70,90), "animated": "rainbow"},
    "Paper": {"BG": (250,249,246), "PANEL": (240,238,232), "DARK": (40,38,34), "LIGHT": (220,216,206), "animated": None},
    "Terminal": {"BG": (0,0,0), "PANEL": (8,8,8), "DARK": (120,255,120), "LIGHT": (50,90,50), "animated": None},
    "Desert": {"BG": (250,238,210), "PANEL": (238,224,196), "DARK": (80,58,36), "LIGHT": (222,206,176), "animated": "desert"},
}
CURRENT_THEME = "Classic"

# 밝기(배경/패널만 스케일, 텍스트 색은 유지하여 가독성 보장)
BRIGHTNESS_MIN = 0.6
BRIGHTNESS_MAX = 1.4
CURRENT_BRIGHTNESS = 1.0

def _scale_col(c, f): return tuple(max(0, min(255, int(round(x*f)))) for x in c)

def apply_theme(name):
    global BG, PANEL, DARK, LIGHT, THEME_ANIM, TEXT
    cfg = THEMES.get(name, THEMES["Classic"])
    DARK  = cfg["DARK"]; LIGHT = cfg["LIGHT"]
    BG    = _scale_col(cfg["BG"], CURRENT_BRIGHTNESS)
    PANEL = _scale_col(cfg["PANEL"], CURRENT_BRIGHTNESS)
    THEME_ANIM = cfg.get("animated")
    lum = (0.299*BG[0] + 0.587*BG[1] + 0.114*BG[2])
    TEXT = (20,20,28) if lum>160 else (235,238,245)

def set_theme(name):
    global CURRENT_THEME
    CURRENT_THEME = name; apply_theme(name)

def set_brightness(factor):
    global CURRENT_BRIGHTNESS
    CURRENT_BRIGHTNESS = max(BRIGHTNESS_MIN, min(BRIGHTNESS_MAX, float(factor)))
    apply_theme(CURRENT_THEME)

apply_theme(CURRENT_THEME)

TEAM_COLOR = {0:BLUE,1:RED,2:BLUE,3:RED}
HAND_W, HAND_H = 128, 78
PANEL_W = 410
HISTORY_FILE = "kifu_history.json"

# ----- Scene switch input guard -----
SCENE_CHANGED_AT = 0.0
INPUT_GUARD_SEC = 0.15

# ============================== CLIPBOARD =====================================
try:
    import pyperclip
    def copy_to_clip(text):
        try: pyperclip.copy(text); return True
        except Exception: return False
    def paste_from_clip():
        try: return pyperclip.paste()
        except Exception: return ""
except Exception:
    def copy_to_clip(text):
        try:
            if not pygame.scrap.get_init(): pygame.scrap.init()
            pygame.scrap.put(pygame.SCRAP_TEXT, text.encode("utf-8"))
            return True
        except Exception: return False
    def paste_from_clip():
        try:
            if not pygame.scrap.get_init(): pygame.scrap.init()
            raw = pygame.scrap.get(pygame.SCRAP_TEXT)
            return raw.decode("utf-8") if raw else ""
        except Exception: return ""

# ============================== STORAGE =======================================
def load_history():
    if not os.path.exists(HISTORY_FILE): return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list): return data
    except Exception: pass
    return []

def save_history(lst):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, indent=2)
    except Exception: pass

SAVED_KIFUS = load_history()

# ============================== PYGAME INIT ===================================
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Chopsticks 2 vs 2 — Team (Kifu/Analysis)")
clock = pygame.time.Clock()
font       = pygame.font.SysFont("malgungothic", 22, bold=False)
font_small = pygame.font.SysFont("malgungothic", 18)
font_mini  = pygame.font.SysFont("malgungothic", 16)
font_big   = pygame.font.SysFont("malgungothic", 34, bold=True)
title_font = pygame.font.SysFont("malgungothic", 52, bold=True)  # 단순 굵은 타이틀

# 전체화면/단축키 오버레이 플래그
FULLSCREEN=False
SHOW_HELP=False

def toggle_fullscreen():
    global FULLSCREEN, screen, WIDTH, HEIGHT
    FULLSCREEN = not FULLSCREEN
    if FULLSCREEN:
        screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)
        WIDTH, HEIGHT = screen.get_size()
    else:
        screen = pygame.display.set_mode((BASE_WIDTH, BASE_HEIGHT))
        WIDTH, HEIGHT = BASE_WIDTH, BASE_HEIGHT

# ============================== UI HELPERS ====================================
def fit_font(text, rect_w, base_font):
    size = base_font.get_height()
    f = base_font
    img = f.render(text, True, TEXT)
    while img.get_width() > rect_w - 14 and size > 10:
        size -= 1
        f = pygame.font.SysFont("malgungothic", size)
        img = f.render(text, True, TEXT)
    return f

def draw_text(surf, text, pos, color=None, font_obj=None, center=False):
    if font_obj is None: font_obj = font
    if color is None: color = TEXT
    img = font_obj.render(text, True, color)
    rect = img.get_rect()
    if center: rect.center = pos
    else: rect.topleft = pos
    surf.blit(img, rect)
    return rect

def draw_title(text, center):
    """단순 굵은 타이틀(모든 테마에서 또렷)"""
    col = (16,24,40) if (0.299*BG[0]+0.587*BG[1]+0.114*BG[2])>160 else (240,244,252)
    img = title_font.render(text, True, col)
    r = img.get_rect(center=center)
    screen.blit(img, r)
    return r

def scaled_rect(rect, factor):
    cx, cy = rect.center
    w = int(rect.width * factor); h = int(rect.height * factor)
    return pygame.Rect(cx - w//2, cy - h//2, w, h)

def fmt_time_unit(seconds: int) -> str:
    s = int(seconds)
    if s >= 3600 and s % 3600 == 0: return f"{s//3600}h"
    if s >= 60:
        return f"{s//60}min {s%60}s" if s % 60 else f"{s//60}min"
    return f"{s}s"

def bg_fill():
    """테마별 배경(애니메이션 포함)"""
    screen.fill(BG)
    if THEME_ANIM is None: return
    t = time.time()
    if THEME_ANIM == "neon":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(0, WIDTH+HEIGHT, 32):
            a = int(90 + 80*math.sin((t*1.4 + i*0.02)))
            pygame.draw.line(s, (80,255,180,a), (i,0), (0,i), 8)
        screen.blit(s, (0,0))
    elif THEME_ANIM == "ocean":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 18):
            a = int(40 + 40*math.sin(t*0.8 + y*0.06))
            pygame.draw.rect(s, (40,120,200,a), (0,y,WIDTH,16))
        screen.blit(s, (0,0))
    elif THEME_ANIM == "candy":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for x in range(0, WIDTH, 60):
            for y in range(0, HEIGHT, 60):
                r = 12 + 6*math.sin((t + (x+y)*0.01))
                pygame.draw.circle(s, (255,120,200,70), (x+30,y+30), int(r))
        screen.blit(s, (0,0))
    elif THEME_ANIM == "crt":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 3):
            a = 28 + int(10*math.sin(t*8 + y*0.2))
            pygame.draw.line(s, (0,0,0,a), (0,y), (WIDTH,y), 1)
        offset = int(2*math.sin(t*2))
        if offset:
            s2 = screen.copy(); screen.blit(s2, (offset,0))
        screen.blit(s, (0,0))
    elif THEME_ANIM == "sunset":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(12):
            c = (255, 100+int(90*math.sin(t*0.6+i)), 80, 40)
            y = int(HEIGHT/2 + 80*math.sin(t*0.5 + i))
            pygame.draw.circle(s, c, (WIDTH//2, y), 240+i*16)
        screen.blit(s,(0,0))
    elif THEME_ANIM == "matrix":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for x in range(0, WIDTH, 18):
            y = int((t*120 + x*9) % (HEIGHT+60)) - 60
            pygame.draw.line(s, (120,255,150,120), (x,y-40), (x,y), 2)
        screen.blit(s,(0,0))
    elif THEME_ANIM == "aurora":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(6):
            col = (120+20*i, 200, 255, 70)
            y = int(120 + 60*math.sin(t*0.7+i))
            pygame.draw.ellipse(s, col, ( -200, y+i*40, WIDTH+400, 120))
        screen.blit(s,(0,0))
    elif THEME_ANIM == "lava":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 20):
            a = 80 + int(50*math.sin(t + y*0.05))
            pygame.draw.rect(s, (255,80,20,a), (0,y,WIDTH,18))
        screen.blit(s,(0,0))
    elif THEME_ANIM == "vapor":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(-HEIGHT, WIDTH, 32):
            pygame.draw.line(s, (200,160,255,70), (i+int(t*40)%32,0), (i+HEIGHT+int(t*40)%32,HEIGHT), 14)
        screen.blit(s,(0,0))
    elif THEME_ANIM == "snow":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(160):
            x = int((i*37 + (t*30+i*13)) % WIDTH)
            y = int((i*53 + t*60) % HEIGHT)
            pygame.draw.circle(s, (255,255,255,120), (x,y), 2)
        screen.blit(s,(0,0))
    elif THEME_ANIM == "rainbow":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(HEIGHT):
            r = int(127+128*math.sin(0.02*y+t))
            g = int(127+128*math.sin(0.02*y+t+2))
            b = int(127+128*math.sin(0.02*y+t+4))
            pygame.draw.line(s, (r,g,b,40), (0,y), (WIDTH,y), 1)
        screen.blit(s,(0,0))
    elif THEME_ANIM == "desert":
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 16):
            a = 40 + int(30*math.sin(t*0.8 + y*0.08))
            pygame.draw.rect(s, (210,180,120,a), (0,y,WIDTH,12))
        screen.blit(s,(0,0))

class Button:
    def __init__(self, rect, text, bg=None, fg=None, on_click=None, font_obj=None):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.bg = bg if bg is not None else LIGHT
        self.fg = fg if fg is not None else BLACK  # 버튼 텍스트는 항상 검정
        self.on_click = on_click
        self.base_font = font_obj if font_obj else font
        self.press_until = 0.0

    def draw(self, surf):
        f = fit_font(self.text, self.rect.width, self.base_font)
        r = self.rect
        if time.time() < self.press_until:
            r = scaled_rect(self.rect, 0.86)
        pygame.draw.rect(surf, self.bg, r, border_radius=10)
        pygame.draw.rect(surf, GRAY, r, 2, border_radius=10)
        draw_text(surf, self.text, r.center, self.fg, f, center=True)

    def handle(self, ev):
        if time.time() - SCENE_CHANGED_AT < INPUT_GUARD_SEC: return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.rect.collidepoint(ev.pos):
                self.press_until = time.time() + 0.12
                if self.on_click: self.on_click()

class InputBox:
    def __init__(self, rect, text=""):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.active = False
        self.color_inactive = GRAY; self.color_active = BLACK
        self.color = self.color_inactive

    def draw(self, surf):
        r = self.rect
        pygame.draw.rect(surf, WHITE, r, border_radius=8)
        pygame.draw.rect(surf, self.color, r, 2, border_radius=8)
        f = fit_font(self.text if self.active or self.text else "", r.width, font_small)
        draw_text(surf, self.text, (r.x+8, r.y+7), BLACK, f)

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(ev.pos)
            self.color = self.color_active if self.active else self.color_inactive
        if ev.type == pygame.KEYDOWN and self.active:
            if ev.key == pygame.K_RETURN: return "enter"
            if ev.key == pygame.K_ESCAPE: return "esc"
            if ev.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            elif ev.key == pygame.K_TAB: return None
            else:
                if ev.unicode: self.text += ev.unicode
        return None

# ============================== RULES/ENGINE ==================================
def partner_of(p): return (p + 2) % 4
def team_of(p): return 0 if p in (0,2) else 1
def player_alive(hands, p): L,R = hands[p]; return (L>0) or (R>0)
def all_dead(hands): return all(L==0 and R==0 for (L,R) in hands)
def team_dead(hands, team_id):
    ids = (0,2) if team_id==0 else (1,3)
    return all(hands[i][0]==0 and hands[i][1]==0 for i in ids)
def next_alive(hands, cur):
    if all_dead(hands): return cur
    for k in range(1,5):
        t = (cur + k) % 4
        if player_alive(hands, t): return t
    return cur
def pos_key(hands, turn): return (turn, tuple(hands))

def legal_attack(hands, attacker, att_hand, target, tgt_hand):
    if attacker == target: return False
    if not player_alive(hands, attacker): return False
    if not player_alive(hands, target): return False
    a = hands[attacker][0] if att_hand=='L' else hands[attacker][1]
    b = hands[target][0]   if tgt_hand=='L' else hands[target][1]
    return a>0 and b>0

def apply_attack(hands, attacker, att_hand, target, tgt_hand):
    nh = [list(x) for x in hands]
    a = nh[attacker][0] if att_hand=='L' else nh[attacker][1]
    b = nh[target][0]   if tgt_hand=='L' else nh[target][1]
    s = a + b
    killed = s>=5
    if killed:
        if tgt_hand=='L': nh[target][0]=0
        else: nh[target][1]=0
    else:
        if tgt_hand=='L': nh[target][0]=s
        else: nh[target][1]=s
    return [tuple(x) for x in nh], killed

def legal_split(hands, p, target_pair):
    cur = hands[p]
    if cur==(0,0): return False
    tL,tR = target_pair
    if min(tL,tR)<0 or max(tL,tR)>4: return False
    if (tL,tR)==cur: return False
    if (tL,tR)==(cur[1],cur[0]): return False
    return (tL+tR)==(cur[0]+cur[1])

def apply_split(hands, p, target_pair):
    nh = [list(x) for x in hands]
    nh[p][0], nh[p][1] = target_pair
    return [tuple(x) for x in nh]

def split_notation(p, after): return f"{p+1}{after[0]}{after[1]}"
def attack_notation(a, ah, t, th, killed): return f"{a+1}{ah}{'x' if killed else ''}{t+1}{th}"

def step_from_notation(hands, turn, tok):
    atk = re.match(r'^([1-4])([LR])x?([1-4])([LR])$', tok)
    spl = re.match(r'^([1-4])([0-4]{2})$', tok)
    if atk:
        a,ah,t,th = atk.groups(); a=int(a)-1; t=int(t)-1
        if a!=turn or not legal_attack(hands,a,ah,t,th): return hands, turn, False
        nh, _k = apply_attack(hands,a,ah,t,th)
        nturn = next_alive(nh, turn)
        return nh, nturn, True
    if spl:
        p,hh = spl.groups(); p=int(p)-1
        if p!=turn: return hands, turn, False
        target=(int(hh[0]),int(hh[1]))
        if not legal_split(hands,p,target): return hands, turn, False
        nh = apply_split(hands,p,target)
        nturn = next_alive(nh, turn)
        return nh, nturn, True
    return hands, turn, False

# ============================== KIFU PARSER ===================================
def tokenize_kifu(s):
    raw = s.replace("\r"," ").replace("\n"," ")
    toks=[]
    for tok in raw.split():
        if tok.endswith('.'): continue
        toks.append(tok)
    return toks

def parse_and_apply_tokens(tokens):
    hands=[(1,1),(1,1),(1,1),(1,1)]
    turn=0
    while not player_alive(hands, turn): turn = next_alive(hands, turn)
    states=[(tuple(hands), turn)]; moves=[]; seen=defaultdict(int)
    seen[pos_key(hands, turn)]+=1; end_reason=None
    atk_re=re.compile(r'^([1-4])([LR])x?([1-4])([LR])$')
    spl_re=re.compile(r'^([1-4])([0-4]{2})$')
    for i,tok in enumerate(tokens):
        m1=atk_re.match(tok); m2=spl_re.match(tok)
        if m1:
            a,ah,t,th=m1.groups(); a=int(a)-1; t=int(t)-1
            if a!=turn or not legal_attack(hands,a,ah,t,th): break
            hands,killed=apply_attack(hands,a,ah,t,th)
            moves.append(f"{attack_notation(a,ah,t,th,killed)}")
        elif m2:
            p,hh=m2.groups(); p=int(p)-1
            if p!=turn: break
            target=(int(hh[0]), int(hh[1]))
            if not legal_split(hands,p,target): break
            hands=apply_split(hands,p,target)
            moves.append(f"{split_notation(p,target)}")
        else: break

        t0_dead=team_dead(hands,0); t1_dead=team_dead(hands,1)
        if t0_dead and not t1_dead: end_reason="win_team1"; states.append((tuple(hands),turn)); break
        if t1_dead and not t0_dead: end_reason="win_team0"; states.append((tuple(hands),turn)); break
        if t0_dead and t1_dead: end_reason="draw_both_dead"; states.append((tuple(hands),turn)); break

        turn = next_alive(hands, turn)
        k=pos_key(hands,turn); seen[k]+=1
        if seen[k]>=3: end_reason="draw_repeat"; states.append((tuple(hands),turn)); break
        states.append((tuple(hands),turn))
    return states, moves, end_reason

# ============================== GAME MODEL (PLAY) =============================
def hand_rects():
    cx, cy = (WIDTH - PANEL_W)//2, HEIGHT//2
    gap = 200 if WIDTH>1100 else 160
    centers=[(cx-gap,cy-gap),(cx+gap,cy-gap),(cx+gap,cy+gap),(cx-gap,cy+gap)]
    rects=[]
    W = 128 if WIDTH>1100 else 110
    H = 78 if HEIGHT>700 else 68
    for (x,y) in centers:
        rL=pygame.Rect(x-W-10, y-H//2, W, H)
        rR=pygame.Rect(x+10, y-H//2, W, H)
        rects.append((rL,rR))
    return rects

class Game:
    def __init__(self):
        self.team_base = [DEFAULT_BASE_TIME, DEFAULT_BASE_TIME]  # [Blue, Red]
        self.team_inc  = [DEFAULT_INCREMENT, DEFAULT_INCREMENT]
        self.was_in_play = False
        self.reset()

    def set_time_control(self, blue_time, blue_inc, red_time, red_inc):
        self.team_base = [max(0,int(blue_time)), max(0,int(red_time))]
        self.team_inc  = [max(0,int(blue_inc)), max(0,int(red_inc))]

    def reset(self):
        self.hands=[(1,1),(1,1),(1,1),(1,1)]
        self.turn=0
        while not player_alive(self.hands,self.turn):
            self.turn=next_alive(self.hands,self.turn)
        self.cycle_anchor = self.turn
        self.message=""; self.outcome=None
        self.selected=None

        self.team_time = [float(self.team_base[0]), float(self.team_base[1])]
        self.last_tick = time.time()
        self.paused=False

        self.seen=defaultdict(int); self.seen[pos_key(self.hands,self.turn)]+=1

        self.cycle_no=1
        self.kifu_lines=["1."]
        self.curr_moves=[]
        self.kifu_scroll=0

        self.split_input=None
        self.hand_press = {}

        if hasattr(self,'_ended_once'): delattr(self,'_ended_once')

    def tick(self, scene):
        if scene!="play": self.last_tick=time.time(); return
        if self.paused or self.outcome is not None:
            self.last_tick=time.time(); return
        now=time.time(); dt=now-self.last_tick; self.last_tick=now
        cur_team = team_of(self.turn)
        self.team_time[cur_team] = max(0.0, self.team_time[cur_team]-dt)
        if TIMEOUT_LOSS and self.team_time[cur_team]<=0.0 and self.outcome is None:
            self.outcome=f"timeout_team{cur_team}"; self.message="시간 초과"

    def _maybe_flush_cycle(self):
        if not player_alive(self.hands, self.cycle_anchor):
            self.cycle_anchor = next_alive(self.hands, self.cycle_anchor)
        if self.turn == self.cycle_anchor and self.curr_moves:
            self.kifu_lines[-1]=f"{self.cycle_no}. "+" ".join(self.curr_moves)
            self.cycle_no+=1; self.curr_moves=[]
            self.kifu_lines.append(f"{self.cycle_no}.")
            self.kifu_scroll=max(0,len(self.kifu_lines)-1)

    def add_attack_note(self,a,ah,t,th,killed): self.curr_moves.append(attack_notation(a,ah,t,th,killed))
    def add_split_note(self,p,after): self.curr_moves.append(split_notation(p,after))

    def full_kifu_text(self):
        lines=list(self.kifu_lines)
        if self.curr_moves: lines[-1]=f"{self.cycle_no}. "+" ".join(self.curr_moves)
        return "\n".join([ln.strip() for ln in lines if ln.strip()])

    def agree_draw(self):
        if self.outcome is None:
            self.outcome = "draw_agreed"
            self.message = "무승부 합의"

    def resign_current_team(self):
        if self.outcome is not None: return
        loser = team_of(self.turn)
        self.outcome = f"resign_team{loser}"
        self.message = "기권"

    def note_hand_press(self, p, h):
        self.hand_press[(p,h)] = time.time() + 0.12

    def _give_increment(self, team_id):
        self.team_time[team_id] += float(self.team_inc[team_id])

    def try_attack_click(self, clicked):
        if self.outcome is not None: return
        p,h = clicked
        self.note_hand_press(p,h)

        cur = self.turn
        if self.selected is None:
            if p!=cur:
                self.message="자기 차례의 자신의 손을 선택하세요."; return
            val = self.hands[p][0] if h=='L' else self.hands[p][1]
            if val<=0: self.message="죽은 손은 선택 불가."; return
            self.selected=(p,h)
            self.message=f"P{p+1} {h} 선택 → 타겟 클릭"; return

        a,ah = self.selected
        if p==cur:
            val = self.hands[p][0] if h=='L' else self.hands[p][1]
            if val>0:
                self.selected=(p,h)
                self.message=f"P{p+1} {h}로 변경 → 타겟 클릭"
            else:
                self.message="죽은 손은 선택 불가."
            return

        t,th = p,h
        if not legal_attack(self.hands, a, ah, t, th):
            self.message="불법 공격."; return
        self.selected=None
        self._apply_attack(a,ah,t,th)

    def _apply_attack(self,a,ah,t,th):
        self.hands, killed = apply_attack(self.hands,a,ah,t,th)
        self.add_attack_note(a,ah,t,th,killed)
        self._give_increment(team_of(a))

        t0=team_dead(self.hands,0); t1=team_dead(self.hands,1)
        if t0 and not t1: self.outcome="win_team1"
        elif t1 and not t0: self.outcome="win_team0"
        elif t0 and t1: self.outcome="draw_both_dead"

        if self.outcome is None:
            self.turn = next_alive(self.hands,self.turn)
            k=pos_key(self.hands,self.turn); self.seen[k]+=1
            if self.seen[k]>=3: self.outcome="draw_repeat"
            self._maybe_flush_cycle()

    def open_split(self):
        if self.outcome is not None: return
        if self.split_input is None:
            self.split_input = InputBox((WIDTH-PANEL_W+16, 540, PANEL_W-32, 40))
            self.split_input.active=True; self.split_input.color=self.split_input.color_active

    def do_split_from_text(self):
        if self.split_input is None: return
        txt=self.split_input.text
        digits=[int(ch) for ch in txt if ch.isdigit()]
        if len(digits)<2: self.message="예) 2 0 / 13 / 40"; return
        target=(digits[0],digits[1]); p=self.turn
        if not legal_split(self.hands,p,target): self.message="불법 분할."; return
        self.hands=apply_split(self.hands,p,target)
        self.add_split_note(p,target)
        self._give_increment(team_of(p))
        self.turn=next_alive(self.hands,self.turn)
        self.split_input=None
        k=pos_key(self.hands,self.turn); self.seen[k]+=1
        if self.seen[k]>=3 and self.outcome is None: self.outcome="draw_repeat"
        self._maybe_flush_cycle()

    def cancel_split(self): self.split_input=None

    def end_copy_and_history(self):
        text=self.full_kifu_text(); copy_to_clip(text)
        ts=time.strftime("%Y-%m-%d %H:%M:%S")
        SAVED_KIFUS.append({"id": (SAVED_KIFUS[-1]["id"]+1 if SAVED_KIFUS else 1),
                            "ts": ts, "text": text})
        save_history(SAVED_KIFUS)

# ============================== ANALYSIS (STATE) ==============================
class AnalysisState:
    def __init__(self):
        self.phase = 'menu'
        self.menu_btns = []
        self.input_box = InputBox((40, 180, WIDTH-80, 44))
        self.input_btns = []
        self.history_items = []
        self.history_btns = []
        self.base_states = []
        self.base_moves = []
        self.cursor = 0
        self.anchor = 0
        self.cont_moves = []
        self.cont_states = []
        self.moves_scroll = 0
        self.selected_hand = None
        self.hand_press = {}
        self.split_input = None
        self.message = ""

    def combined_moves(self):
        return self.base_moves[:self.anchor] + self.cont_moves

    def state_at_pos(self, pos):
        if pos <= self.anchor:
            return self.base_states[pos]
        else:
            idx = pos - self.anchor
            if 0 <= idx <= len(self.cont_states)-1:
                return self.cont_states[idx]
            return self.cont_states[-1]

    def recompute_cont_states(self):
        if not self.base_states: return
        hands, turn = self.base_states[self.anchor]
        self.cont_states = [(hands, turn)]
        for mv in self.cont_moves:
            hands, turn, ok = step_from_notation(hands, turn, mv)
            if not ok: break
            self.cont_states.append((hands, turn))

    def set_from_kifu_text(self, text):
        tokens = tokenize_kifu(text)
        states, moves, _reason = parse_and_apply_tokens(tokens)
        if not states:
            self.message = "기보 파싱 실패"; return False
        self.base_states = states; self.base_moves = moves
        self.anchor = len(moves); self.cont_moves = []
        self.recompute_cont_states()
        self.cursor = len(self.combined_moves())
        self.phase = 'active'; self.message = "기보 로드 완료"
        return True

    def goto_menu(self): self.phase='menu'; self.message=""
    def start_input(self): self.phase='input'; self.input_box.text=""
    def start_history(self): self.phase='history'

ANALYSIS = AnalysisState()

# ============================== SETTINGS STATE ================================
class SettingsState:
    def __init__(self):
        self.tab = "theme"  # 'theme' | 'brightness' | 'rules'
        self.slider_rect = pygame.Rect(WIDTH//2-220, 360, 440, 8)
        self.knob_radius = 10
        self.theme_scroll = 0  # 행 단위
        self.rules_scroll = 0  # px 단위

SETTINGS = SettingsState()

# ============================== TIME/SCENE FLOW ===============================
class TimeSetupState:
    def __init__(self):
        self.stage = 'choice'
        self.ib_blue_time = InputBox((0,0,120,40)); self.ib_blue_time.text=str(DEFAULT_BASE_TIME)
        self.ib_blue_inc  = InputBox((0,0,120,40)); self.ib_blue_inc.text=str(DEFAULT_INCREMENT)
        self.ib_red_time  = InputBox((0,0,120,40));  self.ib_red_time.text=str(DEFAULT_BASE_TIME)
        self.ib_red_inc   = InputBox((0,0,120,40));  self.ib_red_inc.text=str(DEFAULT_INCREMENT)

TIMESET = TimeSetupState()

def parse_int_safe(s, default):
    try:
        digits="".join(ch for ch in s if ch.isdigit())
        if digits=="": return default
        return max(0, int(digits))
    except: return default

SCENE="lobby"
game=Game()

def go_play(reset=False):
    global SCENE, SCENE_CHANGED_AT
    SCENE = "play"; SCENE_CHANGED_AT = time.time()
    if reset or not game.was_in_play:
        game.reset()
    game.was_in_play = True

def handle_game_from_lobby():
    if game.was_in_play and game.outcome is None:
        go_play(reset=False)
    else:
        open_time_choice()

# ============================== DRAW HELPERS ==================================
def draw_black_scrollbar(view_rect, total_lines, first_line_index, lines_visible):
    pygame.draw.rect(screen, _scale_col((245,245,245), CURRENT_BRIGHTNESS), view_rect, border_radius=8)
    pygame.draw.rect(screen, GRAY, view_rect, 2, border_radius=8)
    if total_lines <= lines_visible: return None
    track = pygame.Rect(view_rect.right-10, view_rect.y+4, 6, view_rect.height-8)
    pygame.draw.rect(screen, (210,210,210), track, border_radius=3)
    ratio = lines_visible / float(total_lines)
    h = max(20, int(track.height * ratio))
    max_first = max(1, total_lines - lines_visible)
    top_ratio = first_line_index / float(max_first)
    top = int(track.y + (track.height - h) * top_ratio)
    slider = pygame.Rect(track.x, top, track.width, h)
    pygame.draw.rect(screen, BLACK, slider, border_radius=3)
    return slider

def draw_scrollbar_px(view_rect, content_h, scroll_px):
    pygame.draw.rect(screen, _scale_col((245,245,245), CURRENT_BRIGHTNESS), view_rect, border_radius=8)
    pygame.draw.rect(screen, GRAY, view_rect, 2, border_radius=8)
    if content_h <= view_rect.height: return None
    track = pygame.Rect(view_rect.right-10, view_rect.y+4, 6, view_rect.height-8)
    pygame.draw.rect(screen, (210,210,210), track, border_radius=3)
    ratio = view_rect.height / float(content_h)
    h = max(20, int(track.height * ratio))
    max_scroll = max(1, content_h - view_rect.height)
    top_ratio = scroll_px / float(max_scroll)
    top = int(track.y + (track.height - h) * top_ratio)
    slider = pygame.Rect(track.x, top, track.width, h)
    pygame.draw.rect(screen, BLACK, slider, border_radius=3)
    return slider

def build_cycle_lines_detailed(moves):
    hands=[(1,1),(1,1),(1,1),(1,1)]
    turn=0
    while not player_alive(hands, turn):
        turn = next_alive(hands, turn)
    anchor = turn

    lines=[]  # [ [(token, pos_after), ...], ... ]
    current=[]
    pos=0
    for mv in moves:
        nh, nt, ok = step_from_notation(hands, turn, mv)
        if not ok: break
        hands, turn = nh, nt
        pos += 1
        current.append((mv, pos))
        if not player_alive(hands, anchor):
            anchor = next_alive(hands, anchor)
        if turn == anchor:
            lines.append(current); current=[]
    if current: lines.append(current)
    return lines

# ============================== DRAW: PLAY ====================================
def draw_play(g:Game):
    bg_fill()
    draw_title("Chopsticks 2 vs 2", (WIDTH//2, 28))

    table=pygame.Rect(30,50,WIDTH-PANEL_W-60,HEIGHT-80)
    pygame.draw.rect(screen,_scale_col((235,238,245), CURRENT_BRIGHTNESS),table,border_radius=16)
    pygame.draw.rect(screen,(210,214,226),table,2,border_radius=16)

    rects=hand_rects()
    now=time.time()
    for p in range(4):
        color=TEAM_COLOR[p]; rL,rR=rects[p]
        for h,rr in (('L',rL),('R',rR)):
            val=g.hands[p][0] if h=='L' else g.hands[p][1]
            alive=val>0
            fill = WHITE if alive else (230,230,230)
            if g.selected and g.turn==p:
                sp,sh = g.selected
                if sp==p and sh==h: fill=(250,245,170)
            rr_draw = rr
            if (p,h) in g.hand_press and now<g.hand_press[(p,h)]:
                rr_draw = scaled_rect(rr, 0.86)
            pygame.draw.rect(screen, fill, rr_draw, border_radius=12)
            pygame.draw.rect(screen, color, rr_draw, 3, border_radius=12)
            draw_text(screen, f"P{p+1} {h}: {val}", rr_draw.center, None, font_small, center=True)

    if g.outcome is None:
        p=g.turn; rL,rR=rects[p]
        glow=pygame.Rect(rL.x-8, rL.y-12, rR.right-rL.left+16, HAND_H+24)
        pygame.draw.rect(screen, YELLOW, glow, 3, border_radius=12)
        draw_text(screen, f"TURN: P{p+1}", (table.centerx, table.top-26), None, font_big, center=True)

    draw_text(screen,"Team P1,P3 (BLUE)",(table.left+14,table.top+10),BLUE,font_small)
    draw_text(screen,"Team P2,P4 (RED)",(table.right-170,table.top+10),RED,font_small)

    # 팀 타이머
    for p in range(4):
        t=g.team_time[team_of(p)]; m=int(t)//60; s=int(t)%60
        rL,rR=rects[p]; cx=(rL.x+rR.right)//2
        ypos = rL.top-28 if p in (0,1) else rL.bottom+8
        draw_text(screen, f"P{p+1} {m:02d}:{s:02d}", (cx,ypos), TEAM_COLOR[p], font_small, center=True)

    # 오른쪽 패널
    panel=pygame.Rect(WIDTH-PANEL_W,0,PANEL_W,HEIGHT)
    pygame.draw.rect(screen,PANEL,panel)
    pygame.draw.line(screen,(210,214,226),(WIDTH-PANEL_W,0),(WIDTH-PANEL_W,HEIGHT),2)

    # 시간 설정 요약
    draw_text(screen,f"BLUE T+Inc: {fmt_time_unit(int(g.team_base[0]))} + {fmt_time_unit(int(g.team_inc[0]))}",
              (WIDTH-PANEL_W+16,18),BLUE,font_small)
    draw_text(screen,f"RED  T+Inc: {fmt_time_unit(int(g.team_base[1]))} + {fmt_time_unit(int(g.team_inc[1]))}",
              (WIDTH-PANEL_W+16,40),RED,font_small)

    # Kifu view
    draw_text(screen,"기보 (스크롤):",(WIDTH-PANEL_W+16,72),BLACK,font_small)
    view=pygame.Rect(WIDTH-PANEL_W+12,98,PANEL_W-24,260)
    pygame.draw.rect(screen,WHITE,view,border_radius=8)
    pygame.draw.rect(screen,GRAY,view,2,border_radius=8)
    lines=list(g.kifu_lines)
    if g.curr_moves: lines[-1]=f"{g.cycle_no}. "+" ".join(g.curr_moves)
    max_lines=11
    start=max(0,len(lines)-max_lines-g.kifu_scroll)
    end=max(0,len(lines)-g.kifu_scroll)
    y=view.y+8
    for ln in lines[start:end]:
        draw_text(screen, ln, (view.x+10,y), BLACK, font_small)
        y+=22

    # 버튼들
    buttons=[]
    btn_y1 = view.bottom + 10
    buttons.append(Button((WIDTH-PANEL_W+16,btn_y1,160,36),"무승부 합의",fg=BLACK,on_click=g.agree_draw))
    buttons.append(Button((WIDTH-PANEL_W+200,btn_y1,180,36),"기권",fg=BLACK,bg=(245,230,230),on_click=g.resign_current_team))
    btn_y2 = btn_y1 + 46
    buttons.append(Button((WIDTH-PANEL_W+16,btn_y2,110,36),"분할",fg=BLACK,bg=(230,245,230),on_click=g.open_split))
    buttons.append(Button((WIDTH-PANEL_W+136,btn_y2,110,36),"적용",fg=BLACK,bg=(230,245,230),on_click=g.do_split_from_text))
    buttons.append(Button((WIDTH-PANEL_W+256,btn_y2,110,36),"취소",fg=BLACK,bg=(245,230,230),on_click=g.cancel_split))

    if g.split_input:
        g.split_input.rect.topleft = (WIDTH-PANEL_W+16, btn_y2+46)
        g.split_input.rect.size    = (PANEL_W-32, 40)
        g.split_input.draw(screen)
        draw_text(screen,"예) '2 0' / '13' / '40'", (WIDTH-PANEL_W+20, btn_y2+90), BLACK, font_mini)

    buttons.append(Button((WIDTH-PANEL_W+16,HEIGHT-98,110,38),"새판",fg=BLACK,on_click=lambda:g.reset()))
    buttons.append(Button((WIDTH-PANEL_W+136,HEIGHT-98,130,38),"복사",fg=BLACK,on_click=lambda:copy_to_clip(g.full_kifu_text())))
    buttons.append(Button((WIDTH-PANEL_W+276,HEIGHT-98,110,38),"로비",fg=BLACK,on_click=lambda:switch_scene("lobby")))

    for b in buttons: b.draw(screen)
    return buttons, view

# ============================== DRAW: LOBBY/SETTINGS ==========================
def draw_lobby():
    bg_fill()
    draw_title("Chopsticks 2 vs 2", (WIDTH//2, 96))
    draw_text(screen,"게임 / 분석 / 설정",(WIDTH//2,144),BLACK,font,center=True)

    bw,bh=260,64; base=240
    btn_game = Button((WIDTH//2-bw//2, base, bw, bh), "게임",
                      bg=(230,245,230), fg=BLACK, on_click=lambda: handle_game_from_lobby())
    btn_ana  = Button((WIDTH//2-bw//2, base+84, bw, bh), "분석",
                      bg=(230,235,250), fg=BLACK, on_click=lambda: analysis_menu())
    btn_set  = Button((WIDTH//2-bw//2, base+168, bw, bh), "설정",
                      bg=(230,230,230), fg=BLACK, on_click=lambda: switch_scene("settings"))
    for b in (btn_game,btn_ana,btn_set): b.draw(screen)
    draw_text(screen,f"저장된 경기: {len(SAVED_KIFUS)}",(WIDTH//2,base+256),BLACK,font_small,center=True)
    return [btn_game,btn_ana,btn_set]

def draw_rule_section(surface_rect, start_y):
    """규칙 카드형(항상 검정 텍스트, 잘 보이도록). 반환: 총 그린 높이"""
    x=surface_rect.x+16; w=surface_rect.width-32; y=start_y
    def section(title,color,lines):
        nonlocal y
        header_h=36; pad=12
        h = header_h + pad + 26*len(lines) + 10
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(screen, WHITE, rect, border_radius=12)
        pygame.draw.rect(screen, GRAY, rect, 2, border_radius=12)
        header = pygame.Rect(rect.x, rect.y, rect.width, header_h)
        pygame.draw.rect(screen, color, header, border_radius=12)
        draw_text(screen, title, (header.x+12, header.y+6), (255,255,255), font_small)
        yy = header.bottom + 8
        for ln in lines:
            draw_text(screen, "• " + ln, (rect.x+12, yy), BLACK, font_small); yy += 26
        y = rect.bottom + 12

    section("1) 구성", BLUE, [
        "플레이어 4명, 시계 방향 A(1)–B(2)–C(3)–D(4).",
        "팀: Blue(1,3) vs Red(2,4). 모두 (1,1)에서 시작.",
        "양손이 0인 플레이어는 턴을 건너뜀.",
    ])
    section("2) 공격", RED, [
        "내 손 + 대상 손 = 합. 5 이상이면 대상 손 0(사망).",
        "1~4면 대상 손이 그 합으로 변경.",
        "자기 자신 공격 금지. 같은 팀 공격/처형 허용.",
    ])
    section("3) 분할", GREEN, [
        "자기 두 손의 합을 보존하며 분배만 바꿈.",
        "허용: 2 2→1 3, 4→2 2, 4→4 0 등.",
        "금지: 좌우 스왑(2 0→0 2), 동일 상태(2 2→2 2).",
    ])
    section("4) 종료", YELLOW, [
        "승리: 상대 팀 네 손 모두 0.",
        "무승부: 동일 포지션 3회 반복 / 양측 전멸 / 합의.",
        "시간 초과·기권 포함(설정 적용 시).",
    ])
    section("5) 기보", BLUE, [
        "사이클 라인: 생존 앵커에게 턴이 돌아오면 줄바꿈.",
        "공격: '1L2R' / 처형 시 '1Lx2R'.",
        "분할: '203', '14'(4로 모음) 등.",
    ])
    return y - start_y

def draw_settings():
    bg_fill()
    draw_title("설정", (WIDTH//2, 78))

    # 탭 버튼
    tab_buttons=[]
    tbw,tbh=160,46
    base_y=110; sx=WIDTH//2 - (tbw*3 + 20*2)//2
    tabs=[("테마 변경","theme"),("밝기 설정","brightness"),("규칙","rules")]
    for i,(label,tabid) in enumerate(tabs):
        btn=Button((sx+i*(tbw+20),base_y,tbw,tbh),label,
                   fg=BLACK,
                   bg=(LIGHT if SETTINGS.tab!=tabid else _scale_col(LIGHT,0.9)),
                   on_click=lambda t=tabid:setattr(SETTINGS,'tab',t))
        tab_buttons.append(btn); btn.draw(screen)

    content = pygame.Rect(40, base_y+70, WIDTH-80, HEIGHT-(base_y+90))
    pygame.draw.rect(screen, PANEL, content, border_radius=12)
    pygame.draw.rect(screen, GRAY, content, 2, border_radius=12)

    btns=[]
    if SETTINGS.tab=="theme":
        names=list(THEMES.keys())
        cols=2; bw, bh = 320, 56
        inner = content.inflate(-24, -24)
        rows = (len(names)+cols-1)//cols
        visible_rows = max(1, (inner.height)//(bh+18))
        start_row = SETTINGS.theme_scroll
        end_row = min(rows, start_row + visible_rows)
        draw_black_scrollbar(content, rows, start_row, visible_rows)

        y0 = inner.y
        for row in range(start_row, end_row):
            yy = y0 + (row-start_row)*(bh+18)
            for c in range(cols):
                idx = row*cols + c
                if idx >= len(names): break
                x = inner.x + c*(bw+40)
                name = names[idx]
                btns.append(Button((x,yy,bw,bh), f"{name}", fg=BLACK,
                                   on_click=lambda n=name: set_theme(n)))
        for b in btns: b.draw(screen)
        draw_text(screen,f"현재 테마: {CURRENT_THEME}", (content.centerx, content.bottom-40), BLACK, font_small, center=True)

    elif SETTINGS.tab=="brightness":
        draw_text(screen,"배경/패널 밝기", (content.centerx, content.y+24), BLACK, font_small, center=True)
        SETTINGS.slider_rect.centerx = content.centerx
        SETTINGS.slider_rect.y = content.y + 80
        pygame.draw.rect(screen, WHITE, (SETTINGS.slider_rect.x, SETTINGS.slider_rect.y-6, SETTINGS.slider_rect.width, 20), border_radius=10)
        pygame.draw.rect(screen, GRAY, SETTINGS.slider_rect, 2, border_radius=6)
        k = (CURRENT_BRIGHTNESS - BRIGHTNESS_MIN) / (BRIGHTNESS_MAX - BRIGHTNESS_MIN)
        knob_x = SETTINGS.slider_rect.x + int(k * SETTINGS.slider_rect.width)
        pygame.draw.circle(screen, _scale_col(LIGHT,0.9), (knob_x, SETTINGS.slider_rect.y+SETTINGS.slider_rect.height//2), SETTINGS.knob_radius)
        draw_text(screen, f"{CURRENT_BRIGHTNESS:.2f}", (content.centerx, SETTINGS.slider_rect.bottom+16), BLACK, font_small, center=True)
        draw_text(screen, "트랙 아무 곳이나 클릭하거나 휠로 조절할 수 있습니다.", (content.centerx, SETTINGS.slider_rect.bottom+44), BLACK, font_mini, center=True)

    elif SETTINGS.tab=="rules":
        inner = content.inflate(-16,-16)
        clip = screen.get_clip()
        screen.set_clip(inner)
        start_y = inner.y - SETTINGS.rules_scroll
        total_h = draw_rule_section(inner, start_y)
        screen.set_clip(clip)
        draw_scrollbar_px(content, total_h, SETTINGS.rules_scroll)

    btn_back = Button((WIDTH//2-120, HEIGHT-64, 240, 46), "로비", fg=BLACK, on_click=lambda:switch_scene("lobby"))
    btn_back.draw(screen)
    return tab_buttons + btns + [btn_back], content

# ============================== ANALYSIS SCREENS ==============================
def analysis_menu():
    switch_scene("analysis"); ANALYSIS.goto_menu()

def draw_analysis_menu():
    bg_fill()
    draw_title("분석 시작",(WIDTH//2,100))
    btn_input = Button((WIDTH//2-180,220,360,64),"기보 입력(붙여넣기 가능)", fg=BLACK, bg=(230,235,250),
                       on_click=lambda: ANALYSIS.start_input())
    btn_hist  = Button((WIDTH//2-180,304,360,64),"히스토리 로드",
                       fg=BLACK, bg=(245,238,220), on_click=lambda: ANALYSIS.start_history())
    btn_lobby = Button((WIDTH//2-120,HEIGHT-100,240,48),"로비", fg=BLACK, on_click=lambda:switch_scene("lobby"))
    for b in (btn_input, btn_hist, btn_lobby): b.draw(screen)
    ANALYSIS.menu_btns=[btn_input, btn_hist, btn_lobby]
    return ANALYSIS.menu_btns

def draw_analysis_input():
    bg_fill()
    draw_title("분석 - 기보 입력",(WIDTH//2,60))
    draw_text(screen,"기보 텍스트를 붙여넣고 '로드'를 누르세요.",(WIDTH//2,100),BLACK,font_small,center=True)
    ANALYSIS.input_box.rect = pygame.Rect(40, 140, WIDTH-80, 44)
    ANALYSIS.input_box.draw(screen)
    btn_load  = Button((WIDTH//2-180,200,160,46),"로드", fg=BLACK,
                       on_click=lambda: ANALYSIS.set_from_kifu_text(ANALYSIS.input_box.text))
    btn_paste = Button((WIDTH//2+20,200,160,46),"붙여넣기", fg=BLACK,
                       on_click=lambda: ANALYSIS.input_box.__setattr__('text', paste_from_clip()))
    btn_back  = Button((WIDTH//2-90,HEIGHT-100,180,46),"뒤로", fg=BLACK, on_click=lambda: ANALYSIS.goto_menu())
    for b in (btn_load,btn_paste,btn_back): b.draw(screen)
    ANALYSIS.input_btns=[btn_load,btn_paste,btn_back]
    if ANALYSIS.message: draw_text(screen, ANALYSIS.message, (WIDTH//2, 260), RED, font_small, center=True)
    return ANALYSIS.input_btns

def draw_analysis_history():
    bg_fill()
    draw_title("분석 - 히스토리 로드",(WIDTH//2,60))
    box=pygame.Rect(60,120,WIDTH-120,HEIGHT-220)
    pygame.draw.rect(screen,WHITE,box,border_radius=12)
    pygame.draw.rect(screen,GRAY,box,2,border_radius=12)
    yy=box.y+12
    ANALYSIS.history_items=[]
    items = list(reversed(SAVED_KIFUS[-40:]))
    for item in items:
        title = item["text"].splitlines()[0] if item["text"] else "(빈 기보)"
        label = f"#{item['id']} {item['ts']}  {title[:40]}"
        r = draw_text(screen, label, (box.x+14, yy), BLACK, font_small)
        del_rect = pygame.Rect(box.right-50, yy-2, 32, 24)
        pygame.draw.rect(screen,(245,230,230),del_rect,border_radius=6)
        draw_text(screen,"X",del_rect.center,RED,font_small,center=True)
        ANALYSIS.history_items.append((r.inflate(6,6), del_rect, item))
        yy += 28
        if yy > box.bottom-40: break
    btn_back = Button((WIDTH//2-90,HEIGHT-80,180,46),"뒤로", fg=BLACK, on_click=lambda: ANALYSIS.goto_menu())
    btn_back.draw(screen)
    ANALYSIS.history_btns=[btn_back]
    if ANALYSIS.message: draw_text(screen, ANALYSIS.message, (WIDTH//2, 96), RED, font_small, center=True)
    return ANALYSIS.history_btns

def draw_board_in_area(area_rect, hands, turn, selected, hand_press):
    pad=20
    inner=area_rect.inflate(-pad*2, -pad*2)
    pygame.draw.rect(screen,_scale_col((235,238,245), CURRENT_BRIGHTNESS),inner,border_radius=14)
    pygame.draw.rect(screen,(210,214,226),inner,2,border_radius=14)
    draw_text(screen, f"Turn: P{turn+1}", (inner.centerx, inner.y-22), BLACK, font_small, center=True)

    gapx = inner.width//4; gapy = inner.height//4
    centers = [
        (inner.centerx - gapx, inner.centery - gapy),
        (inner.centerx + gapx, inner.centery - gapy),
        (inner.centerx + gapx, inner.centery + gapy),
        (inner.centerx - gapx, inner.centery + gapy),
    ]
    W = min(120, max(86, inner.width//8)); H = min(75,  max(54, inner.height//8))
    hand_rect_map=[]
    now=time.time()
    for p,(x,y) in enumerate(centers):
        rL=pygame.Rect(x-W-10, y-H//2, W, H)
        rR=pygame.Rect(x+10,   y-H//2, W, H)
        for h,rr in (('L',rL),('R',rR)):
            val=hands[p][0] if h=='L' else hands[p][1]
            alive=val>0
            fill = WHITE if alive else (230,230,230)
            if selected and turn==p:
                sp,sh = selected
                if sp==p and sh==h: fill=(250,245,170)
            rr_draw = rr
            if (p,h) in hand_press and now<hand_press[(p,h)]:
                rr_draw = scaled_rect(rr, 0.86)
            pygame.draw.rect(screen, fill, rr_draw, border_radius=12)
            pygame.draw.rect(screen, TEAM_COLOR[p], rr_draw, 3, border_radius=12)
            draw_text(screen, f"P{p+1} {h}:{val}", rr_draw.center, None, font_small, center=True)
            hand_rect_map.append((p,h,rr))
    return hand_rect_map

def draw_analysis_active():
    bg_fill()
    draw_title("분석 모드", (WIDTH//2, 28))

    left = pygame.Rect(20, 60, WIDTH - PANEL_W - 40, HEIGHT - 80)
    pygame.draw.rect(screen, WHITE, left, border_radius=12)
    pygame.draw.rect(screen, GRAY, left, 2, border_radius=12)
    right = pygame.Rect(WIDTH-PANEL_W, 0, PANEL_W, HEIGHT)
    pygame.draw.rect(screen, PANEL, right)
    pygame.draw.line(screen,(210,214,226),(WIDTH-PANEL_W,0),(WIDTH-PANEL_W,HEIGHT),2)

    combined = ANALYSIS.combined_moves()
    pos = min(max(0, ANALYSIS.cursor), len(combined))
    hands, turn = ANALYSIS.state_at_pos(pos)

    board_area = left.inflate(-16, -16); board_area.y += 18; board_area.height -= 90
    hand_rect_map = draw_board_in_area(board_area, hands, turn, ANALYSIS.selected_hand, ANALYSIS.hand_press)

    controls=[]
    draw_text(screen, ANALYSIS.message[:54], (left.x+16, left.bottom-66), BLACK, font_small)
    btn_back = Button((left.x+16, left.bottom-48, 100, 36), "뒤로", fg=BLACK, on_click=lambda: ANALYSIS.goto_menu())
    controls.append(btn_back)
    if ANALYSIS.split_input is None:
        ANALYSIS.split_input = None
        btn_open = Button((left.x+126, left.bottom-48, 96, 36), "분할", fg=BLACK, bg=(230,245,230), on_click=lambda: open_analysis_split())
        controls.append(btn_open)
    else:
        ANALYSIS.split_input.draw(screen)
        btn_apply = Button((left.x+126, left.bottom-48, 96, 36), "적용", fg=BLACK, bg=(230,245,230), on_click=lambda: apply_analysis_split())
        btn_cancel= Button((left.x+226, left.bottom-48, 96, 36), "취소", fg=BLACK, bg=(245,230,230), on_click=lambda: cancel_analysis_split())
        controls.extend([btn_apply, btn_cancel])

    draw_text(screen,"Moves (사이클/수 단위 클릭 가능 • Ctrl+Z:Undo • Del:분기삭제)",(right.x+16,12),BLACK,font_small)
    view = pygame.Rect(right.x+12, 36, PANEL_W-24, HEIGHT-52)

    lines = build_cycle_lines_detailed(combined)
    total = len(lines)
    line_h = 22
    max_lines = max(1, view.height // line_h - 1)
    start = max(0, min(total-max_lines, ANALYSIS.moves_scroll))
    end   = min(total, start + max_lines)
    draw_black_scrollbar(view, total if total>0 else 1, start, max_lines)

    move_token_rects=[]
    moves_line_rects=[]
    y = view.y + 6
    for i in range(start, end):
        toks = lines[i]
        x = view.x + 8
        num_rect = draw_text(screen, f"{i+1}. ", (x, y), BLACK, font_mini)
        x = num_rect.right + 2
        end_pos = 0
        for tok, pos_after in toks:
            color = (40,200,120) if pos_after==pos else BLACK
            r = draw_text(screen, tok + " ", (x, y), color, font_mini)
            move_token_rects.append((r.inflate(4,4), pos_after))
            x = r.right
            end_pos = pos_after
        line_rect = pygame.Rect(view.x+6, y-2, view.width-12, line_h)
        moves_line_rects.append((line_rect, end_pos))
        y += line_h

    for b in controls: b.draw(screen)
    return move_token_rects, moves_line_rects, hand_rect_map, controls, view, max_lines

# ============================== TIME SELECT DRAW/LOGIC ========================
def open_time_choice(): switch_scene("time_choice")

def draw_time_choice():
    bg_fill()
    draw_title("시간대 선택",(WIDTH//2,110))
    btn_default = Button((WIDTH//2-180,220,360,64),"기본값 사용 (3m + 2s)",
                         bg=(230,245,230), fg=BLACK, on_click=lambda:start_game_default())
    btn_custom  = Button((WIDTH//2-180,304,360,64),"Custom",
                         bg=(230,235,250), fg=BLACK, on_click=lambda:open_time_custom())
    btn_lobby   = Button((WIDTH//2-120,HEIGHT-100,240,48),"로비", fg=BLACK, on_click=lambda:switch_scene("lobby"))
    for b in (btn_default, btn_custom, btn_lobby): b.draw(screen)
    return [btn_default, btn_custom, btn_lobby]

def start_game_default():
    game.set_time_control(DEFAULT_BASE_TIME, DEFAULT_INCREMENT,
                          DEFAULT_BASE_TIME, DEFAULT_INCREMENT)
    go_play(reset=True)

def open_time_custom(): switch_scene("time_custom")

def draw_time_custom():
    bg_fill()
    # 카드 위치는 현재 창 크기에 맞춰 매 프레임 재계산
    cw, ch = 520, 260
    card = pygame.Rect((WIDTH-cw)//2, (HEIGHT-ch)//2, cw, ch)
    pygame.draw.rect(screen, WHITE, card, border_radius=12)
    pygame.draw.rect(screen, GRAY, card, 2, border_radius=12)
    draw_text(screen,"Custom 시간 설정", (card.centerx, card.y+24), BLACK, font_small, center=True)
    draw_text(screen,"Time(초) / Inc(초)", (card.centerx, card.y+44), BLACK, font_mini, center=True)

    draw_text(screen,"BLUE", (card.x+70, card.y+78), BLUE, font_small)
    draw_text(screen,"RED",  (card.x+70, card.y+128), RED,  font_small)
    draw_text(screen,"Time", (card.x+140, card.y+50), BLACK, font_mini)
    draw_text(screen,"Inc",  (card.x+300, card.y+50), BLACK, font_mini)

    TIMESET.ib_blue_time.rect.topleft = (card.x+140, card.y+70)
    TIMESET.ib_blue_inc.rect.topleft  = (card.x+300, card.y+70)
    TIMESET.ib_red_time.rect.topleft  = (card.x+140, card.y+120)
    TIMESET.ib_red_inc.rect.topleft   = (card.x+300, card.y+120)
    for ib in (TIMESET.ib_blue_time, TIMESET.ib_blue_inc, TIMESET.ib_red_time, TIMESET.ib_red_inc): ib.draw(screen)

    btn_start = Button((card.centerx-160, card.bottom-56, 140, 40), "시작",
                       fg=BLACK, bg=(230,245,230), on_click=start_game_custom)
    btn_back  = Button((card.centerx+20,  card.bottom-56, 140, 40), "뒤로",
                       fg=BLACK, on_click=lambda:open_time_choice())
    btn_start.draw(screen); btn_back.draw(screen)

    return [btn_start, btn_back], [TIMESET.ib_blue_time, TIMESET.ib_blue_inc, TIMESET.ib_red_time, TIMESET.ib_red_inc]

def start_game_custom():
    bt = parse_int_safe(TIMESET.ib_blue_time.text, DEFAULT_BASE_TIME)
    bi = parse_int_safe(TIMESET.ib_blue_inc.text,  DEFAULT_INCREMENT)
    rt = parse_int_safe(TIMESET.ib_red_time.text,  DEFAULT_BASE_TIME)
    ri = parse_int_safe(TIMESET.ib_red_inc.text,   DEFAULT_INCREMENT)
    game.set_time_control(blue_time=bt, blue_inc=bi, red_time=rt, red_inc=ri)
    go_play(reset=True)

# ============================ MAIN LOOP & EVENTS ==============================
def switch_scene(name):
    global SCENE, SCENE_CHANGED_AT
    SCENE = name; SCENE_CHANGED_AT = time.time()

def draw_help_overlay():
    """단축키 전체 맵핑"""
    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0,0,0,170))
    screen.blit(ov,(0,0))
    y = 80
    draw_title("단축키 도움말 (F1 또는 ? 로 닫기)", (WIDTH//2, y)); y += 36
    col = (240,240,240)
    def line(txt): 
        nonlocal y
        draw_text(screen, txt, (WIDTH//2, y), col, font_small, center=True); y += 26
    y += 8
    line("공통:  F11 전체화면  •  ESC 뒤로/로비/취소  •  마우스휠 스크롤/슬라이더")
    line("로비:  Enter(버튼 클릭과 동일)")
    line("게임:  마우스 좌클릭(손 선택/공격)  S 분할열기  Enter(분할 적용)  C 기보복사  R(종료 후 재시작)")
    line("분석:  수/사이클 클릭 이동  Ctrl+Z Undo  Del 분기삭제  Enter(분할 적용)")
    line("설정:  테마 클릭 적용  밝기 슬라이더 클릭/휠 조절")
    y += 12
    draw_text(screen, "Tip) Shift+/ 키가 '?' 입니다.", (WIDTH//2, y), (220,220,220), font_mini, center=True)

def main():
    global SCENE, SHOW_HELP
    lobby_btns=[]; settings_btns=[]; settings_content=None
    play_btns=[]; play_log_rect=None
    analysis_btns=[]
    time_choice_btns=[]
    time_custom_btns=[]; time_custom_inputs=[]

    running=True
    while running:
        clock.tick(FPS)
        game.tick(SCENE)

        # ----- DRAW -----
        if SCENE=="lobby":
            lobby_btns = draw_lobby()
        elif SCENE=="settings":
            settings_btns, settings_content = draw_settings()
        elif SCENE=="analysis":
            if ANALYSIS.phase=='menu':
                analysis_btns = draw_analysis_menu()
            elif ANALYSIS.phase=='input':
                analysis_btns = draw_analysis_input()
            elif ANALYSIS.phase=='history':
                analysis_btns = draw_analysis_history()
            elif ANALYSIS.phase=='active':
                move_token_rects, moves_line_rects, hand_rect_map, controls, moves_view, max_lines = draw_analysis_active()
        elif SCENE=="time_choice":
            time_choice_btns = draw_time_choice()
        elif SCENE=="time_custom":
            time_custom_btns, time_custom_inputs = draw_time_custom()
        elif SCENE=="play":
            play_btns, play_log_rect = draw_play(game)

        # ----- HELP OVERLAY (draw last) -----
        if SHOW_HELP:
            draw_help_overlay()

        # ----- EVENTS -----
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: running=False

            # F11 전체화면
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                toggle_fullscreen()

            # 도움말 토글: F1 또는 Shift + /
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_F1:
                    SHOW_HELP = not SHOW_HELP
                elif ev.key == pygame.K_SLASH and (pygame.key.get_mods() & pygame.KMOD_SHIFT):
                    SHOW_HELP = not SHOW_HELP

            # ESC
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                if SHOW_HELP:
                    SHOW_HELP=False; continue
                if SCENE=="play" and game.split_input:
                    game.cancel_split()
                elif SCENE=="analysis" and ANALYSIS.split_input:
                    cancel_analysis_split()
                elif SCENE=="time_custom":
                    open_time_choice()
                else:
                    switch_scene("lobby")

            if SCENE=="lobby":
                for b in lobby_btns: b.handle(ev)

            if SCENE=="settings":
                for b in settings_btns: b.handle(ev)
                if SETTINGS.tab=="brightness":
                    if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                        if settings_content and SETTINGS.slider_rect.collidepoint(ev.pos):
                            rel = (ev.pos[0] - SETTINGS.slider_rect.x) / float(SETTINGS.slider_rect.width)
                            set_brightness(BRIGHTNESS_MIN + max(0.0, min(1.0, rel))*(BRIGHTNESS_MAX-BRIGHTNESS_MIN))
                    if ev.type==pygame.MOUSEWHEEL:
                        mx,my = pygame.mouse.get_pos()
                        if SETTINGS.slider_rect.collidepoint((mx,my)):
                            step = 0.04
                            set_brightness(CURRENT_BRIGHTNESS + (step if ev.y>0 else -step))
                if ev.type == pygame.MOUSEWHEEL:
                    if SETTINGS.tab=="theme":
                        names=list(THEMES.keys())
                        cols=2; bw,bh=320,56
                        inner_h = settings_content.height-48
                        rows=(len(names)+cols-1)//cols
                        vis_rows=max(1, inner_h//(bh+18))
                        max_scroll=max(0, rows - vis_rows)
                        SETTINGS.theme_scroll = min(max_scroll, max(0, SETTINGS.theme_scroll - ev.y))
                    elif SETTINGS.tab=="rules":
                        content = settings_content.inflate(-16,-16)
                        total_h = 5*(36+12+26*3+10) + 12*5
                        max_scroll = max(0, total_h - content.height)
                        SETTINGS.rules_scroll = min(max_scroll, max(0, SETTINGS.rules_scroll - ev.y*24))

            if SCENE=="time_choice":
                for b in time_choice_btns: b.handle(ev)

            if SCENE=="time_custom":
                if ev.type==pygame.KEYDOWN and ev.key==pygame.K_TAB:
                    ibs = time_custom_inputs
                    if ibs:
                        active_idx = -1
                        for i, ib in enumerate(ibs):
                            if ib.active: active_idx = i; break
                        direction = -1 if (pygame.key.get_mods() & pygame.KMOD_SHIFT) else 1
                        next_idx = (active_idx + direction) % len(ibs)
                        for i, ib in enumerate(ibs):
                            ib.active = (i==next_idx)
                            ib.color = ib.color_active if ib.active else ib.color_inactive
                        continue
                for b in time_custom_btns: b.handle(ev)
                for ib in time_custom_inputs: ib.handle(ev)

            if SCENE=="play":
                for b in play_btns: b.handle(ev)

                if game.split_input:
                    sig = game.split_input.handle(ev)
                    if sig=="enter": game.do_split_from_text()
                    elif sig=="esc": game.cancel_split()

                if ev.type==pygame.KEYDOWN:
                    if ev.key == pygame.K_s: game.open_split()
                    if ev.key == pygame.K_RETURN and game.split_input: game.do_split_from_text()
                    if ev.key == pygame.K_c: copy_to_clip(game.full_kifu_text())
                    if ev.key == pygame.K_r and game.outcome is not None:
                        game.reset(); 
                        if hasattr(game, "_ended_once"): delattr(game, "_ended_once")

                if ev.type == pygame.MOUSEWHEEL:
                    lines = len(game.kifu_lines) + (1 if game.curr_moves else 0)
                    max_lines = 11
                    max_scroll = max(0, lines - max_lines)
                    game.kifu_scroll = min(max_scroll, max(0, game.kifu_scroll - ev.y))

                if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                    rects = hand_rects()
                    clicked=None
                    for p in range(4):
                        if not player_alive(game.hands, p): continue
                        rL, rR = rects[p]
                        if rL.collidepoint(ev.pos): clicked=(p,'L'); break
                        if rR.collidepoint(ev.pos): clicked=(p,'R'); break
                    if clicked: game.try_attack_click(clicked)

            if SCENE=="analysis":
                if ANALYSIS.phase=='menu':
                    for b in ANALYSIS.menu_btns: b.handle(ev)
                elif ANALYSIS.phase=='input':
                    for b in ANALYSIS.input_btns: b.handle(ev)
                    sig = ANALYSIS.input_box.handle(ev)
                    if sig=="enter": ANALYSIS.set_from_kifu_text(ANALYSIS.input_box.text)
                elif ANALYSIS.phase=='history':
                    for b in ANALYSIS.history_btns: b.handle(ev)
                    if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                        for r, del_rect, item in list(ANALYSIS.history_items):
                            if del_rect.collidepoint(ev.pos):
                                try: SAVED_KIFUS.remove(item); save_history(SAVED_KIFUS); ANALYSIS.message="삭제됨"
                                except Exception: ANALYSIS.message="삭제 실패"
                                break
                            if r.collidepoint(ev.pos):
                                ANALYSIS.set_from_kifu_text(item["text"]); break
                elif ANALYSIS.phase=='active':
                    for b in controls: b.handle(ev)
                    if ANALYSIS.split_input:
                        sig = ANALYSIS.split_input.handle(ev)
                        if sig=="enter": apply_analysis_split()
                        elif sig=="esc": cancel_analysis_split()
                    if ev.type == pygame.MOUSEWHEEL:
                        total_lines = len(build_cycle_lines_detailed(ANALYSIS.combined_moves()))
                        view_lines = max_lines
                        max_scroll = max(0, total_lines - view_lines)
                        ANALYSIS.moves_scroll = min(max_scroll, max(0, ANALYSIS.moves_scroll - ev.y))
                    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button==1:
                        if 'move_token_rects' in locals():
                            hit=False
                            for r, pos_at in move_token_rects:
                                if r.collidepoint(ev.pos):
                                    ANALYSIS.cursor = pos_at; ANALYSIS.selected_hand=None; hit=True; break
                            if hit: continue
                        if 'moves_line_rects' in locals():
                            for r, pos_at_end in moves_line_rects:
                                if r.collidepoint(ev.pos):
                                    ANALYSIS.cursor = pos_at_end; ANALYSIS.selected_hand=None; break
                        if 'hand_rect_map' in locals():
                            for (p,h,rr) in hand_rect_map:
                                if rr.collidepoint(ev.pos):
                                    ANALYSIS.hand_press[(p,h)] = time.time() + 0.12
                                    combined = ANALYSIS.combined_moves()
                                    pos = min(max(0, ANALYSIS.cursor), len(combined))
                                    hands, turn = ANALYSIS.state_at_pos(pos)
                                    if ANALYSIS.selected_hand is None:
                                        if p!=turn: ANALYSIS.message="자기 차례의 자신의 손을 선택하세요."
                                        else:
                                            val = hands[p][0] if h=='L' else hands[p][1]
                                            if val>0: ANALYSIS.selected_hand=(p,h); ANALYSIS.message=f"P{p+1} {h} 선택 → 타겟 클릭"
                                            else: ANALYSIS.message="죽은 손 선택 불가"
                                    else:
                                        a,ah = ANALYSIS.selected_hand
                                        if p==turn:
                                            val = hands[p][0] if h=='L' else hands[p][1]
                                            if val>0: ANALYSIS.selected_hand=(p,h); ANALYSIS.message=f"P{p+1} {h}로 변경"
                                            else: ANALYSIS.message="죽은 손 선택 불가"
                                        else:
                                            if not legal_attack(hands, a, ah, p, h): ANALYSIS.message="불법 공격"
                                            else:
                                                if pos < ANALYSIS.anchor:
                                                    ANALYSIS.anchor = pos; ANALYSIS.cont_moves = []
                                                else:
                                                    keep = pos - ANALYSIS.anchor
                                                    ANALYSIS.cont_moves = ANALYSIS.cont_moves[:keep]
                                                nh, killed = apply_attack(hands, a, ah, p, h)
                                                mv = attack_notation(a, ah, p, h, killed)
                                                ANALYSIS.cont_moves.append(mv)
                                                ANALYSIS.recompute_cont_states()
                                                ANALYSIS.cursor = ANALYSIS.anchor + len(ANALYSIS.cont_moves)
                                                ANALYSIS.selected_hand=None; ANALYSIS.message="공격 적용"
                    if ev.type==pygame.KEYDOWN and ev.key == pygame.K_z and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                        if ANALYSIS.cont_moves:
                            ANALYSIS.cont_moves.pop(); ANALYSIS.recompute_cont_states()
                            ANALYSIS.cursor = ANALYSIS.anchor + len(ANALYSIS.cont_moves)
                            ANALYSIS.selected_hand=None; ANALYSIS.message="Undo"
                    if ev.type==pygame.KEYDOWN and ev.key == pygame.K_DELETE:
                        if ANALYSIS.cont_moves:
                            ANALYSIS.cont_moves.clear(); ANALYSIS.recompute_cont_states()
                            ANALYSIS.cursor = ANALYSIS.anchor; ANALYSIS.selected_hand=None; ANALYSIS.message="분기 삭제 완료"

        # ----- END SCREEN OVERLAYS -----
        if SCENE=="play" and game.outcome is not None:
            if not hasattr(game, "_ended_once"):
                game._ended_once = True; game.end_copy_and_history()

            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,140))
            screen.blit(overlay, (0,0))

            if game.outcome == "draw_agreed":
                draw_text(screen, "합의에 의한 무승부", (WIDTH//2, HEIGHT//2 - 36), WHITE, font_big, center=True)
                draw_text(screen, "1/2 - 1/2", (WIDTH//2, HEIGHT//2 + 4), WHITE, font_big, center=True)
                draw_text(screen, "R: 재시작 / Esc: 로비", (WIDTH//2, HEIGHT//2 + 42), WHITE, font, center=True)
            else:
                cause = ""; winner = ""
                if game.outcome.startswith("win_team"):
                    tid = int(game.outcome[-1]); cause = "상대 팀 전멸로"; winner = f"{'Blue' if tid==0 else 'Red'} 팀 승리!!"
                elif game.outcome == "draw_repeat":
                    cause = "삼중 반복으로"; winner = "무승부 0.5 - 0.5"
                elif game.outcome == "draw_both_dead":
                    cause = "양측 전멸로"; winner = "무승부 0.5 - 0.5"
                elif game.outcome.startswith("timeout_team"):
                    loser = int(game.outcome[-1]); cause = "시간 초과에 의해"; winner = f"{'Blue' if (1-loser)==0 else 'Red'} 팀 승리!!"
                elif game.outcome.startswith("resign_team"):
                    loser = int(game.outcome[-1]); cause = "기권에 의해"; winner = f"{'Blue' if (1-loser)==0 else 'Red'} 팀 승리!!"

                draw_text(screen, cause, (WIDTH//2, HEIGHT//2 - 58), WHITE, font_big, center=True)
                draw_text(screen, winner, (WIDTH//2, HEIGHT//2 - 14), WHITE, font_big, center=True)
                draw_text(screen, "R: 재시작 / Esc: 로비", (WIDTH//2, HEIGHT//2 + 28), WHITE, font, center=True)

        pygame.display.flip()

    pygame.quit(); sys.exit()

# ----------------------------- ANALYSIS SPLIT HELPERS -------------------------
def open_analysis_split():
    if ANALYSIS.split_input is None:
        ANALYSIS.split_input = InputBox((40+126, HEIGHT-48-48, 220, 36))
        ANALYSIS.split_input.active=True
        ANALYSIS.split_input.color=ANALYSIS.split_input.color_active

def cancel_analysis_split(): ANALYSIS.split_input=None

def apply_analysis_split():
    if ANALYSIS.split_input is None: return
    txt = ANALYSIS.split_input.text
    digits=[int(ch) for ch in txt if ch.isdigit()]
    if len(digits)<2: ANALYSIS.message="예) 20 / 13 / 40"; return
    pos = min(max(0, ANALYSIS.cursor), len(ANALYSIS.combined_moves()))
    hands, turn = ANALYSIS.state_at_pos(pos)
    target=(digits[0],digits[1])
    if not legal_split(hands, turn, target): ANALYSIS.message="불법 분할"; return
    if pos < ANALYSIS.anchor:
        ANALYSIS.anchor = pos; ANALYSIS.cont_moves = []
    else:
        keep = pos - ANALYSIS.anchor
        ANALYSIS.cont_moves = ANALYSIS.cont_moves[:keep]
    ANALYSIS.cont_moves.append(split_notation(turn, target))
    ANALYSIS.recompute_cont_states()
    ANALYSIS.cursor = ANALYSIS.anchor + len(ANALYSIS.cont_moves)
    ANALYSIS.split_input=None
    ANALYSIS.message="분할 적용"

# ------------------------------- ENTRY POINT ----------------------------------
if __name__ == "__main__":
    main()
