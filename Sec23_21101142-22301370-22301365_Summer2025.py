

SNAKE_CODE = '''

#Abdullah Al Shakib

import random
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
GRID_N = 20
CELL = 2.0
ARENA_HALF = GRID_N // 2

# ---------- Camera / View ----------
cam_yaw   = 45.0
cam_pitch = 28.0
cam_dist  = 55.0
fov_y     = 70.0

# ---------- Speed / Difficulty ----------
START_FRAMES_PER_STEP  = 36
FRAMES_PER_STEP_MIN    = 2
PRACTICE_SCALE         = 3
frames_per_step_current = START_FRAMES_PER_STEP
frame_accum            = 0

# ---------- Game State ----------
score = 0
high_score = 0

wrap_mode     = False
paused        = False
practice_mode = False
show_minimap  = True

dir_dx, dir_dz = 1, 0
dir_queue = []
snake = [(0,0), (-1,0), (-2,0)]
obstacles = set()

PICKUP_APPLE  = 1
PICKUP_POISON = 2
PICKUP_GOLD   = 3

pickup_pos   = None
pickup_type  = PICKUP_APPLE
pickup_lifetime_steps = 0
gold_timer_steps = 0

# ---------- Random ----------
random.seed(423)  # deterministic seed for reproducibility

# ---------- Rendering Helpers ----------
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, glutGet(GLUT_WINDOW_WIDTH), 0, glutGet(GLUT_WINDOW_HEIGHT))
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glColor3f(1.0, 1.0, 1.0)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)

def draw_cube():
    glutSolidCube(1.0)

def draw_cell_cube(x, z, h=1.0):
    glPushMatrix()
    glTranslatef(x * CELL, h * (CELL*0.5), z * CELL)
    glScalef(CELL, CELL*h, CELL)
    draw_cube()
    glPopMatrix()

def draw_arena():
    glColor3f(0.12, 0.14, 0.17)
    glBegin(GL_QUADS)
    world = CELL * ARENA_HALF
    glVertex3f(-world,0,-world); glVertex3f(world,0,-world)
    glVertex3f(world,0,world);    glVertex3f(-world,0,world)
    glEnd()
    glColor3f(0.20, 0.24, 0.28)
    glBegin(GL_LINES)
    i = -ARENA_HALF
    while i <= ARENA_HALF:
        glVertex3f(i*CELL,0,-world); glVertex3f(i*CELL,0,world)
        glVertex3f(-world,0,i*CELL); glVertex3f(world,0,i*CELL)
        i += 1
    glEnd()

def draw_obstacles():
    glColor3f(0.30, 0.35, 0.95)
    for pos in obstacles:
        draw_cell_cube(pos[0], pos[1], 1.2)

def draw_pickup():
    if pickup_pos is None: return
    px,pz = pickup_pos
    if pickup_type == PICKUP_APPLE:
        glColor3f(0.95, 0.20, 0.20)
        draw_cell_cube(px,pz,0.95)
    elif pickup_type == PICKUP_POISON:
        glColor3f(0.65, 0.00, 0.95)
        draw_cell_cube(px,pz,0.95)
    else:
        glColor3f(0.98, 0.85, 0.18)
        draw_cell_cube(px,pz,1.25)

def draw_snake():
    ln = len(snake)
    idx = 0
    while idx < ln:
        x, z = snake[idx]
        if idx == 0:
            glColor3f(0.25, 0.90, 0.25)
            h = 1.15
        else:
            denom = ln if ln > 1 else 1
            t = idx / denom
            glColor3f(0.18 + 0.5*t, 0.55, 0.18)
            h = 1.0
        draw_cell_cube(x, z, h)
        idx += 1

def draw_minimap():
    if not show_minimap: return
    W = glutGet(GLUT_WINDOW_WIDTH); H = glutGet(GLUT_WINDOW_HEIGHT)
    size = min(200, min(W, H)//3)
    ox = W - size - 14; oy = H - size - 14

    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); gluOrtho2D(0,W,0,H)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()


    glColor4f(0.0, 0.0, 0.0, 0.45)
    glBegin(GL_QUADS)
    glVertex2f(ox,oy); glVertex2f(ox+size,oy); glVertex2f(ox+size,oy+size); glVertex2f(ox,oy+size)
    glEnd()


    glColor3f(0.35, 0.35, 0.40)
    glBegin(GL_LINES)
    i = 0
    while i <= GRID_N:
        x = ox + (i/GRID_N)*size
        z = oy + (i/GRID_N)*size
        glVertex2f(ox,z);       glVertex2f(ox+size,z)
        glVertex2f(x, oy);      glVertex2f(x,      oy+size)
        i += 1
    glEnd()

    glPointSize(4)
    glBegin(GL_POINTS)
    glColor3f(0.30, 0.35, 0.95)
    for pos in obstacles:
        mx = ox + ((pos[0] + ARENA_HALF + 0.5)/GRID_N)*size
        mz = oy + ((pos[1] + ARENA_HALF + 0.5)/GRID_N)*size
        glVertex2f(mx,mz)
    glEnd()

    if pickup_pos is not None:
        px,pz = pickup_pos
        mx = ox + ((px + ARENA_HALF + 0.5)/GRID_N)*size
        mz = oy + ((pz + ARENA_HALF + 0.5)/GRID_N)*size
        glPointSize(6)
        glBegin(GL_POINTS)
        if pickup_type == PICKUP_APPLE:   glColor3f(1.0, 0.0, 0.0)
        elif pickup_type == PICKUP_POISON: glColor3f(0.7, 0.0, 1.0)
        else:                               glColor3f(1.0, 0.9, 0.2)
        glVertex2f(mx,mz)
        glEnd()

    glPointSize(5)
    glBegin(GL_POINTS)
    ln = len(snake); idx = 0
    while idx < ln:
        x, z = snake[idx]
        mx = ox + ((x + ARENA_HALF + 0.5)/GRID_N)*size
        mz = oy + ((z + ARENA_HALF + 0.5)/GRID_N)*size
        if idx == 0: glColor3f(0.25, 0.95, 0.25)
        else:        glColor3f(0.15, 0.65, 0.15)
        glVertex2f(mx,mz)
        idx += 1
    glEnd()

    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)

def hud_draw():
    global high_score
    if score > high_score: high_score = score
    draw_text(10, glutGet(GLUT_WINDOW_HEIGHT)-24, f"Score: {score}  High: {high_score}")
    mode_str = 'WRAP' if wrap_mode else 'SOLID'
    pmode    = 'PRACTICE' if practice_mode else 'NORMAL'
    draw_text(10, glutGet(GLUT_WINDOW_HEIGHT)-45, f"Mode: {mode_str}   FOV: {int(fov_y)}   Zoom: {int(cam_dist)}   Play: {pmode}")
    draw_text(10, 10, "Arrows turn | P pause | M wrap | O practice | R reset | [ ] FOV | -/+ zoom | N minimap")

# ---------- Game Logic ----------
def reset_game():
    global snake, dir_dx, dir_dz, score, pickup_pos, pickup_type
    global gold_timer_steps, obstacles, cam_yaw, cam_pitch, cam_dist
    global dir_queue, frames_per_step_current, frame_accum, pickup_lifetime_steps

    snake[:] = [(0,0), (-1,0), (-2,0)]
    dir_dx, dir_dz = 1, 0
    dir_queue[:] = []
    score = 0
    cam_yaw, cam_pitch, cam_dist = 45.0, 28.0, 55.0
    gold_timer_steps = 0
    frames_per_step_current = START_FRAMES_PER_STEP
    frame_accum = 0
    obstacles = set()

    c = 0
    while c < 20:
        x = random.randint(-ARENA_HALF+1, ARENA_HALF-1)
        z = random.randint(-ARENA_HALF+1, ARENA_HALF-1)
        if abs(x) < 3 and abs(z) < 3: continue
        if (x,z) in obstacles: continue
        obstacles.add((x,z))
        c += 1
    spawn_new_pickup()

def spawn_new_pickup():
    global pickup_pos, pickup_type, gold_timer_steps, pickup_lifetime_steps
    tries = 0
    while tries < 200:
        x = random.randint(-ARENA_HALF+1, ARENA_HALF-1)
        z = random.randint(-ARENA_HALF+1, ARENA_HALF-1)
        free_ok = True
        i = 0; ln = len(snake)
        while i < ln:
            if snake[i][0] == x and snake[i][1] == z:
                free_ok = False; break
            i += 1
        if free_ok and (x,z) not in obstacles:
            pickup_pos = (x,z)
            r = random.randint(0,99)
            if r < 65:
                pickup_type = PICKUP_APPLE;  gold_timer_steps = 0;  pickup_lifetime_steps = 140
            elif r < 85:
                pickup_type = PICKUP_POISON; gold_timer_steps = 0;  pickup_lifetime_steps = 140
            else:
                pickup_type = PICKUP_GOLD;   gold_timer_steps = 45; pickup_lifetime_steps = 60
            return
        tries += 1
    pickup_pos = None

def step_snake():
    global dir_dx, dir_dz, score, frames_per_step_current, gold_timer_steps, pickup_lifetime_steps

    if len(dir_queue) > 0:
        ndx, ndz = dir_queue.pop(0)
        if not (ndx == -dir_dx and ndz == -dir_dz): dir_dx, dir_dz = ndx, ndz

    hx,hz = snake[0]
    nx, nz = hx + dir_dx, hz + dir_dz

    if wrap_mode:
        if nx < -ARENA_HALF: nx = ARENA_HALF - 1
        if nx >= ARENA_HALF: nx = -ARENA_HALF + 1
        if nz < -ARENA_HALF: nz = ARENA_HALF - 1
        if nz >= ARENA_HALF: nz = -ARENA_HALF + 1
    else:
        if nx <= -ARENA_HALF or nx >= ARENA_HALF or nz <= -ARENA_HALF or nz >= ARENA_HALF:
            reset_game(); return

    i = 0; ln = len(snake)
    while i < ln:
        if snake[i][0] == nx and snake[i][1] == nz:
            reset_game(); return
        i += 1
    if (nx,nz) in obstacles:
        reset_game(); return

    snake.insert(0,(nx,nz))
    grew = False
    if pickup_pos is not None and nx == pickup_pos[0] and nz == pickup_pos[1]:
        if pickup_type == PICKUP_APPLE:
            score += 10; grew = True
        elif pickup_type == PICKUP_POISON:
            if score > 0: score -= 5
        else:
            score += 30; grew = True
            if frames_per_step_current > FRAMES_PER_STEP_MIN:
                frames_per_step_current -= 1
        spawn_new_pickup()
    if not grew: snake.pop()

    if pickup_pos is not None:
        pickup_lifetime_steps -= 1
        if pickup_lifetime_steps <= 0:
            spawn_new_pickup()

# ---------- Callbacks ----------
def setup_camera_and_projection():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    aspect = max(1.0, glutGet(GLUT_WINDOW_WIDTH) / max(1.0, float(glutGet(GLUT_WINDOW_HEIGHT))))
    gluPerspective(fov_y, aspect, 0.1, 1000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glTranslatef(0.0, -10.0, -cam_dist)
    glRotatef(cam_pitch, 1,0,0)
    glRotatef(cam_yaw,   0,1,0)

def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_camera_and_projection()
    draw_arena()
    draw_obstacles()
    draw_pickup()
    draw_snake()
    hud_draw()
    draw_minimap()
    glutSwapBuffers()

def keyboardListener(key, x, y):
    global paused, wrap_mode, practice_mode, fov_y, cam_dist, show_minimap
    if key == b'\x1b':
        glutLeaveMainLoop(); return
    k = key.lower() if isinstance(key, bytes) else key
    if k == b'p': paused = not paused
    elif k == b'm': wrap_mode = not wrap_mode
    elif k == b'o': practice_mode = not practice_mode
    elif k == b'[': fov_y = max(25.0, fov_y - 3.0)
    elif k == b']': fov_y = min(120.0, fov_y + 3.0)
    elif k == b'-': cam_dist = min(120.0, cam_dist + 2.5)
    elif k == b'=' or k == b'+': cam_dist = max(15.0, cam_dist - 2.5)
    elif k == b'n': show_minimap = not show_minimap
    elif k == b'r': reset_game()
    glutPostRedisplay()

def specialKeyListener(key, x, y):
    if key == GLUT_KEY_RIGHT: dir_queue.append((0, 1))
    elif key == GLUT_KEY_LEFT: dir_queue.append((0, -1))
    elif key == GLUT_KEY_UP:   dir_queue.append((1, 0))
    elif key == GLUT_KEY_DOWN: dir_queue.append((-1, 0))

def mouseListener(button, state, x, y):
    global cam_yaw
    if state == GLUT_DOWN:
        if button == GLUT_LEFT_BUTTON:  cam_yaw += 7.0
        if button == GLUT_RIGHT_BUTTON: cam_yaw -= 7.0

def idle():
    global frame_accum
    if not paused:
        frame_accum += 1
        delay_frames = frames_per_step_current * (PRACTICE_SCALE if practice_mode else 1)
        if frame_accum >= delay_frames:
            frame_accum = 0
            step_snake()
    glutPostRedisplay()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"3D Snake")
    reset_game()
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__ == "__main__":
    main()
1
'''
#Shamima Khatun
RUNNER_CODE = '''



from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random

# =====================================================
# 3D Endless Runner
# =====================================================

LANES_X = [-6.0, 0.0, 6.0]
PLAYER_Y = 2.0
GROUND_Z_SPAN = 120.0

# ---------- Random ----------
random.seed(123456789)  # fixed seed for reproducibility; change/remove for variety

# Player state
player_lane = 1
player_x = LANES_X[player_lane]
player_z = 0.0
player_y = PLAYER_Y

lane_switch_speed = 30.0
is_jumping = False
is_sliding = False
jump_vel = 0.0
gravity = -150.0
jump_impulse = 90.0

# Fixed-step
FPS = 60.0
DT = 1.0 / FPS
SLIDE_FRAMES = int(0.45 * FPS)
slide_frames_remaining = 0

# Camera
cam_yaw = 0.0
cam_pitch = 20.0
cam_dist = 50.0
fov_y = 75.0

# Pace & scoring
BASE_SPEED_START = 40.0
base_speed = BASE_SPEED_START
OBSTACLE_SPEED = base_speed
speed = base_speed
distance = 0.0
coins_collected = 0
multiplier = 1
streak = 0
paused = False
needs_reset = False
max_speed = 95.0

# Entity speed scaling
entity_speed_stage  = 0
entity_speed_factor = 0.25
distance_gate       = 800.0

# Entities
OB_LOW   = 1
OB_HIGH  = 2
OB_BLOCK = 3
OB_TRAIN = 4

obstacles = []
coins = []
PU_MAGNET = 1
PU_SHIELD = 2
PU_DOUBLE = 3
PU_SPEED  = 4
powerups = []

magnet_frames = 0
shield_frames = 0
double_frames = 0
boost_frames  = 0
magnet_radius = 8.0

spawn_z = -80.0
despawn_z = 30.0
segment_length = 30.0
next_segment_at = -80.0


def draw_cube():
    glutSolidCube(1.0)

def draw_box(wx, wy, wz):
    glPushMatrix()
    glScalef(wx, wy, wz)
    draw_cube()
    glPopMatrix()

def draw_ring(outer_r, inner_r, y, segments=48):
    
    step = 2.0 * math.pi / float(segments)
    glBegin(GL_QUADS)
    i = 0
    while i < segments:
        ang0 = i * step
        ang1 = (i + 1) * step
        ca0, sa0 = math.cos(ang0), math.sin(ang0)
        ca1, sa1 = math.cos(ang1), math.sin(ang1)
        # Quad for this segment: outer0 -> inner0 -> inner1 -> outer1
        glVertex3f(outer_r * ca0, y, outer_r * sa0)
        glVertex3f(inner_r * ca0, y, inner_r * sa0)
        glVertex3f(inner_r * ca1, y, inner_r * sa1)
        glVertex3f(outer_r * ca1, y, outer_r * sa1)
        i += 1
    glEnd()

def ambient_color():
    cycle = int(distance) % 600
    if cycle < 300:
        t = cycle / 300.0
        return (0.2 + 0.4*t, 0.5 + 0.2*t, 0.8 - 0.2*t, 1.0)
    else:
        t = (cycle - 300) / 300.0
        return (0.6 - 0.4*t, 0.7 - 0.3*t, 0.6 - 0.4*t, 1.0)

# -----------------------------
# HUD / Text
# -----------------------------
def draw_text(x, y, s, font=GLUT_BITMAP_HELVETICA_18):
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, glutGet(GLUT_WINDOW_WIDTH), 0, glutGet(GLUT_WINDOW_HEIGHT))
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glColor3f(1.0, 1.0, 1.0)
    glRasterPos2f(x, y)
    for ch in s:
        glutBitmapCharacter(font, ord(ch))
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)

def hud():
    line1 = f"Dist: {int(distance)}   Coins: {coins_collected}   x{multiplier}"
    line2 = "Power-ups: "
    if magnet_frames>0: line2 += f"[Magnet {int(magnet_frames/FPS)}s] "
    if shield_frames>0: line2 += f"[Shield {int(shield_frames/FPS)}s] "
    if double_frames>0: line2 += f"[Double {int(double_frames/FPS)}s] "
    if boost_frames>0:  line2 += f"[Boost {int(boost_frames/FPS)}s] "
    draw_text(10, glutGet(GLUT_WINDOW_HEIGHT)-24, line1)
    draw_text(10, glutGet(GLUT_WINDOW_HEIGHT)-46, line2)
    if paused: draw_text(10, 20, "PAUSED (P)")
    draw_text(glutGet(GLUT_WINDOW_WIDTH)-260, 10,
              "Controls: A/D or \u2190/\u2192 lanes | Up/Space jump | Down slide | [ ] FOV | +/- zoom | R restart | P pause")

# -----------------------------
# Spawning (uses 'random')
# -----------------------------
def spawn_segment(z_end):
    global next_segment_at
    z = next_segment_at
    while z > z_end:
        lane_choice = random.randint(0, 2)
        kind_roll = random.randint(0, 99)
        if kind_roll < 35:
            obstacles.append({'kind': OB_LOW,  'lane': lane_choice, 'z': z, 'length': 4.0})
        elif kind_roll < 65:
            obstacles.append({'kind': OB_HIGH, 'lane': lane_choice, 'z': z, 'length': 4.0})
        elif kind_roll < 85:
            obstacles.append({'kind': OB_BLOCK,'lane': lane_choice, 'z': z, 'length': 5.0})
        else:
            obstacles.append({'kind': OB_TRAIN,'lane': lane_choice, 'z': z, 'length': 12.0})

        # coin rows
        lane = 0
        while lane < 3:
            if random.randint(0, 100) < 50:
                coins.append({'lane': lane, 'z': z - random.randint(2, 8), 'taken': False})
            lane += 1

        # power-up chance
        if random.randint(0, 100) < 25:
            pk = random.randint(1,4)
            powerups.append({'kind': pk, 'lane': random.randint(0,2), 'z': z - random.randint(3, 10), 'taken': False})
        z -= segment_length
    next_segment_at = z

# -----------------------------
# Collision / Helpers
# -----------------------------
def lane_x(lane): return LANES_X[lane]

def aabb_overlap(px, pz, ax, az, aw, al):
    half_w = aw*0.5
    half_l = al*0.5
    return (px >= ax - half_w and px <= ax + half_w and
            pz >= az - half_l and pz <= az + half_l)

def handle_collisions():
    global needs_reset, coins_collected, streak, multiplier, shield_frames
    px = player_x; pz = player_z

    # obstacles
    i = 0
    ln = len(obstacles)
    while i < ln:
        ob = obstacles[i]
        ox = lane_x(ob['lane']); oz = ob['z']
        if aabb_overlap(px, pz, ox, oz, 4.0, ob['length']):
            ok = False
            if ob['kind'] == OB_LOW and is_jumping: ok = True
            elif ob['kind'] == OB_HIGH and is_sliding: ok = True
            elif ob['kind'] in (OB_BLOCK, OB_TRAIN): ok = False
            if not ok:
                if shield_frames > 0:
                    shield_frames = 0
                    return
                needs_reset = True
                return
        i += 1
    #Md. Shoyeb Islam  
    # coins
    i = 0
    ln = len(coins)
    while i < ln:
        c = coins[i]
        if not c['taken']:
            if magnet_frames > 0:
                cx = lane_x(c['lane']); cz = c['z']
                dx = px - cx; dz = pz - cz
                if dx*dx + dz*dz <= magnet_radius*magnet_radius:
                    c['taken'] = True
            if (not c['taken']) and aabb_overlap(px, pz, lane_x(c['lane']), c['z'], 2.5, 2.5):
                c['taken'] = True
                take_coin()
        i += 1

    # powerups
    i = 0
    ln = len(powerups)
    while i < ln:
        p = powerups[i]
        if (not p['taken']) and aabb_overlap(px, pz, lane_x(p['lane']), p['z'], 3.0, 3.0):
            p['taken'] = True
            activate_powerup(p['kind'])
        i += 1

def take_coin():
    global coins_collected, streak, multiplier
    gain = 1
    if double_frames > 0: gain *= 2
    coins_collected += gain
    streak += 1
    if (streak % 10) == 0 and multiplier < 10:
        multiplier += 1

def activate_powerup(kind):
    global magnet_frames, shield_frames, double_frames, boost_frames
    if kind == PU_MAGNET: magnet_frames = int(10 * FPS)
    elif kind == PU_SHIELD: shield_frames = int(8 * FPS)
    elif kind == PU_DOUBLE: double_frames = int(8 * FPS)
    elif kind == PU_SPEED:  boost_frames  = int(5 * FPS)

# -----------------------------
# Reset
# -----------------------------
def reset_game():
    global player_lane, player_x, player_z, player_y
    global is_jumping, jump_vel, is_sliding, slide_frames_remaining
    global speed, distance, coins_collected, multiplier, streak
    global obstacles, coins, powerups, next_segment_at
    global magnet_frames, shield_frames, double_frames, boost_frames, paused, needs_reset
    global base_speed, OBSTACLE_SPEED
    global entity_speed_stage, entity_speed_factor, distance_gate

    player_lane = 1
    player_x = LANES_X[player_lane]
    player_z = 0.0
    player_y = PLAYER_Y
    is_jumping = False
    jump_vel = 0.0
    is_sliding = False
    slide_frames_remaining = 0

    base_speed = BASE_SPEED_START
    OBSTACLE_SPEED = base_speed
    speed = base_speed
    distance = 0.0
    coins_collected = 0
    multiplier = 1
    streak = 0

    obstacles = []
    coins = []
    powerups = []
    next_segment_at = spawn_z

    # reset power-ups
    magnet_frames = 0
    shield_frames = 0
    double_frames = 0
    boost_frames  = 0

    paused = False
    needs_reset = False

    # reset entity speed scaling
    entity_speed_stage  = 0
    entity_speed_factor = 0.25
    distance_gate       = 800.0

    spawn_segment(spawn_z - 300.0)

# -----------------------------
# Rendering
# -----------------------------
def setup_camera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    aspect = max(1.0, glutGet(GLUT_WINDOW_WIDTH) / max(1.0, float(glutGet(GLUT_WINDOW_HEIGHT))))
    gluPerspective(fov_y, aspect, 0.1, 2000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glTranslatef(0, -12.0, -cam_dist)
    glRotatef(cam_pitch, 1,0,0)
    glRotatef(cam_yaw,   0,1,0)

def draw_ground():
    r,g,b,a = ambient_color()
    glColor3f(r*0.5, g*0.5, b*0.5)
    glBegin(GL_QUADS)
    z0 = -GROUND_Z_SPAN; z1 = GROUND_Z_SPAN
    xL = LANES_X[0] - 10.0; xR = LANES_X[2] + 10.0
    glVertex3f(xL, 0, z0); glVertex3f(xR, 0, z0); glVertex3f(xR, 0, z1); glVertex3f(xL, 0, z1)
    glEnd()

def draw_player():
    glPushMatrix()
    glTranslatef(player_x, player_y, player_z)
    if shield_frames>0: glColor3f(0.2, 0.8, 1.0)   # cyan
    else:               glColor3f(0.2, 0.8, 0.2)   # green
    draw_box(2.5, 4.0 if not is_sliding else 2.0, 2.0)

    if magnet_frames>0:
        glColor3f(1.0, 0.9, 0.2)
        draw_ring(magnet_radius, magnet_radius * 0.75, 0.5)

    glPopMatrix()

def draw_obstacle(ob):
    glPushMatrix()
    glTranslatef(lane_x(ob['lane']), 2.0, ob['z'])
    k = ob['kind']
    if k == OB_LOW:
        glColor3f(0.9, 0.3, 0.1); draw_box(4.0, 2.5, ob['length'])
    elif k == OB_HIGH:
        glColor3f(0.8, 0.2, 0.8); draw_box(4.0, 6.0, ob['length'])
    elif k == OB_BLOCK:
        glColor3f(0.5, 0.5, 0.5); draw_box(4.5, 5.0, ob['length'])
    elif k == OB_TRAIN:
        glColor3f(0.25, 0.25, 0.7); draw_box(4.5, 6.0, ob['length'])
    glPopMatrix()

def draw_coin(c):
    if c['taken']: return
    glPushMatrix()
    glTranslatef(lane_x(c['lane']), 2.5, c['z'])
    glColor3f(1.0, 0.85, 0.2)  # gold
    draw_box(1.5, 1.5, 0.5)
    glPopMatrix()

def draw_powerup(p):
    if p['taken']: return
    glPushMatrix()
    glTranslatef(lane_x(p['lane']), 3.0, p['z'])
    if p['kind']==PU_MAGNET: glColor3f(1.0,0.9,0.3)
    elif p['kind']==PU_SHIELD: glColor3f(0.2,0.9,1.0)
    elif p['kind']==PU_DOUBLE: glColor3f(0.5,1.0,0.5)
    elif p['kind']==PU_SPEED:  glColor3f(1.0,0.4,0.4)
    draw_box(2.0, 2.0, 2.0)
    glPopMatrix()

# -----------------------------
# Update / Idle (fixed step)
# -----------------------------
def idle():
    global speed, distance, next_segment_at, base_speed
    global is_jumping, jump_vel, player_y, is_sliding, slide_frames_remaining
    global magnet_frames, shield_frames, double_frames, boost_frames, paused, needs_reset
    global player_x
    global entity_speed_stage, entity_speed_factor, distance_gate

    if paused:
        glutPostRedisplay(); return

    # Smoothly evolve world speed (player forward motion proxy)
    target_speed = base_speed + 0.03 * distance + 2.0 * (multiplier - 1)
    if boost_frames > 0: target_speed += 20.0
    if target_speed > max_speed: target_speed = max_speed
    speed += (target_speed - speed) * 0.1

    dt = DT
    dz = speed * dt

    # --- World advance for entities (scaled) ---
    f = entity_speed_factor  # starts 0.25, doubles per 800 distance
    i = 0
    while i < len(obstacles):
        obstacles[i]['z'] += dz * f; i += 1
    i = 0
    while i < len(coins):
        coins[i]['z'] += dz * f; i += 1
    i = 0
    while i < len(powerups):
        powerups[i]['z'] += dz * f; i += 1

    # Spawn world ahead
    while next_segment_at > (-600.0 - distance*10.0):
        spawn_segment(next_segment_at - 200.0)

    # Despawn past camera
    i = 0
    while i < len(obstacles):
        if obstacles[i]['z'] > despawn_z: obstacles.pop(i)
        else: i += 1
    i = 0
    while i < len(coins):
        if coins[i]['z'] > despawn_z: coins.pop(i)
        else: i += 1
    i = 0
    while i < len(powerups):
        if powerups[i]['z'] > despawn_z: powerups.pop(i)
        else: i += 1

    # Jump / slide
    if is_jumping:
        jump_vel += gravity * dt
        player_y = player_y + jump_vel * dt
        if player_y <= PLAYER_Y:
            player_y = PLAYER_Y
            is_jumping = False
            jump_vel = 0.0

    if is_sliding:
        slide_frames_remaining -= 1
        if slide_frames_remaining <= 0:
            is_sliding = False

    # Smooth lane movement
    target_x = LANES_X[player_lane]
    if player_x < target_x:
        inc = lane_switch_speed * dt
        if player_x + inc > target_x: inc = target_x - player_x
        player_x = player_x + inc
    elif player_x > target_x:
        inc = lane_switch_speed * dt
        if player_x - inc < target_x: inc = player_x - target_x
        player_x = player_x - inc

    handle_collisions()

    # Update score distance
    distance = distance + dz * 0.2

    # gate checks — double entity speed factor every +800 distance
    while distance >= distance_gate:
        entity_speed_stage += 1
        entity_speed_factor = 0.25 * (2 ** entity_speed_stage)
        distance_gate += 800.0

    # Power-up timers
    if magnet_frames>0: magnet_frames -= 1
    if shield_frames>0: shield_frames -= 1
    if double_frames>0: double_frames -= 1
    if boost_frames>0:  boost_frames  -= 1

    if needs_reset: reset_game()
    glutPostRedisplay()

# -----------------------------
# Input
# -----------------------------
def keyboardListener(key, x, y):
    global paused, fov_y, cam_dist
    k = key.lower() if isinstance(key, bytes) else key
    if k == b'\x1b':
        glutLeaveMainLoop(); return
    elif k == b'p':
        paused = not paused
    elif k in (b'a', b'h'): lane_left()
    elif k in (b'd', b'l'): lane_right()
    elif k in (b' ', b'w', b'k'): jump()
    elif k in (b's', b'j'):      slide()
    elif k == b'[':  fov_y = max(30.0, fov_y - 2.5)
    elif k == b']':  fov_y = min(110.0, fov_y + 2.5)
    elif k == b'-':  cam_dist = min(120.0, cam_dist + 3.0)
    elif k in (b'=', b'+'): cam_dist = max(25.0, cam_dist - 3.0)
    elif k == b'r':  reset_game()

def specialKeyListener(key, x, y):
    if key == GLUT_KEY_LEFT:  lane_left()
    elif key == GLUT_KEY_RIGHT: lane_right()
    elif key == GLUT_KEY_UP:    jump()
    elif key == GLUT_KEY_DOWN:  slide()

def mouseListener(button, state, x, y):
    global cam_yaw
    if state == GLUT_DOWN:
        if button == GLUT_LEFT_BUTTON:  cam_yaw += 4.0
        if button == GLUT_RIGHT_BUTTON: cam_yaw -= 4.0

def lane_left():
    global player_lane, streak
    if player_lane > 0:
        player_lane -= 1
        streak = 0

def lane_right():
    global player_lane, streak
    if player_lane < 2:
        player_lane += 1
        streak = 0

def jump():
    global is_jumping, is_sliding, jump_vel
    if not is_jumping and not is_sliding:
        is_jumping = True
        jump_vel = jump_impulse

def slide():
    global is_sliding, is_jumping, slide_frames_remaining
    if not is_sliding and not is_jumping:
        is_sliding = True
        slide_frames_remaining = SLIDE_FRAMES

# -----------------------------
# Display
# -----------------------------
def showScreen():

    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_camera()
    draw_ground()
    # Draw entities
    i = 0
    while i < len(obstacles):
        draw_obstacle(obstacles[i]); i += 1
    i = 0
    while i < len(coins):
        draw_coin(coins[i]); i += 1
    i = 0
    while i < len(powerups):
        draw_powerup(powerups[i]); i += 1
    draw_player()
    hud()
    glutSwapBuffers()

# -----------------------------
# Entry
# -----------------------------
def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"3D Endless Runner")
    reset_game()
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__ == "__main__":
    main()

'''

def run_code(code_str):
    # Run the chosen game in an isolated global namespace with __name__='__main__'
    exec(compile(code_str, "<embedded>", "exec"), {"__name__": "__main__"})

print("Press 1 to play snake game.")
print("Press 2 to play endless run game.")
choice = input("Your choice: ").strip()

if choice == "1":
    run_code(SNAKE_CODE)
elif choice == "2":
    run_code(RUNNER_CODE)
else:
    print("Invalid choice. Please run again and press 1 or 2.")
