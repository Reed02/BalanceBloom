# Lab 2: Dual EMG Coactivation Biofeedback Game
# Group: Rose, Cooper, Olivia, Gabo, Forrest
# Target Demographic: Older adults (>55) for balance training and fall risk reduction

import pygame
import serial
import threading
import time
import random
import sys

# --- CONFIGURATION ---
SERIAL_PORT = 'COM7'
BAUD_RATE = 115200
SIMULATE_DATA = False  # Set to False when connected to the Arduino

EMG_SCALE_FACTOR = 25


# --- GLOBAL VARIABLES ---
current_activation = 0.0
running = True
target_center = 0.5  # Position from 0.0 to 1.0
target_width = 0.2   # Size of the target zone
level = 1
game_state = "PLAYING" # Can be "PLAYING" or "GAME_OVER"

def generate_new_target():
    global target_center, target_width, level
    # Make the target smaller and randomly positioned as levels increase
    target_width = max(0.05, 0.25 - (level * 0.03)) 
    min_center = target_width / 2
    max_center = 1.0 - (target_width / 2)
    target_center = random.uniform(min_center, max_center)

def draw_text(surface, text, font, color, x, y, align="left"):
    text_obj = font.render(text, True, color)
    text_rect = text_obj.get_rect()
    if align == "center":
        text_rect.center = (x, y)
    elif align == "right":
        text_rect.topright = (x, y)
    else:
        text_rect.topleft = (x, y)
    surface.blit(text_obj, text_rect)

def reset_game():
    global score, level, start_time, current_hold_time, success_message_timer, game_state
    score = 0
    level = 1
    start_time = time.time()
    current_hold_time = 0.0
    success_message_timer = 0
    generate_new_target()
    game_state = "PLAYING"

# --- SERIAL DATA THREAD ---
def read_serial():
    global current_activation, running, target_center

    if SIMULATE_DATA:
        # Simulates a user trying to reach the target with some "muscle tremor"
        while running:
            # Smoothly move towards the target center
            diff = target_center - current_activation
            current_activation += diff * 0.05
            
            # Add random noise to simulate EMG signal jitter
            noise = random.uniform(-0.03, 0.03)
            current_activation = max(0.0, min(1.0, current_activation + noise))
            
            time.sleep(0.05)
        return

###############################################################################################################################

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        labels = None
        while running:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if not line or line.startswith('#'):
                continue

            parts = line.split(',')
            if labels is None:
                try:
                    [float(p) for p in parts]
                    labels = ['baseline', 'norm'] # Default assumption
                except ValueError:
                    labels = [p.strip() for p in parts]
                    continue

            try:
                data = {label: float(val) for label, val in zip(labels, parts)}
                #raw value
                raw_norm = data.get('norm', 0)
                
                #scale by variable
                scaled_norm = raw_norm * EMG_SCALE_FACTOR
                
                #bound within bar bounds
                current_activation = min(max(scaled_norm, 0.0), 1.0)
            except ValueError:  
                pass
    except (OSError, serial.SerialException) as e:
        print(f"[Serial Error] {e}. \nTip: Set SIMULATE_DATA = True to test the GUI without hardware.")

###############################################################################################################################


# Start the serial reading thread
data_thread = threading.Thread(target=read_serial, daemon=True)
data_thread.start()

# --- PYGAME SETUP ---
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Coactivation Biofeedback Trainer")
clock = pygame.time.Clock()

# Colors (High contrast for older adult accessibility)
BG_COLOR = (240, 248, 255)       # Alice Blue
BAR_BG_COLOR = (200, 200, 200)   # Light Gray
BAR_FILL_COLOR = (70, 130, 180)  # Steel Blue
TARGET_COLOR = (255, 215, 0)     # Gold/Yellow
SUCCESS_COLOR = (50, 205, 50)    # Lime Green
TEXT_COLOR = (47, 79, 79)        # Dark Slate Gray
BUTTON_COLOR = (220, 20, 60)     # Crimson
BUTTON_HOVER = (178, 34, 34)     # Firebrick

# Fonts
font_large = pygame.font.SysFont('arial', 48, bold=True)
font_medium = pygame.font.SysFont('arial', 32, bold=True)
font_small = pygame.font.SysFont('arial', 24)

# --- GAME STATE SETUP ---
score = 0
start_time = time.time()
hold_time_required = 1.5  # Seconds user must hold the signal in the target zone
current_hold_time = 0.0
success_message_timer = 0
MAX_TIME = 60 # 60 seconds (1 minute) maximum playtime

# --- LAYOUT CONSTANTS ---
BAR_X = WIDTH // 2 - 75
BAR_Y = 150
BAR_W = 150
BAR_H = 350

# --- MAIN GAME LOOP ---
while running:
    dt = clock.tick(60) / 1000.0  # Delta time in seconds
    
    # 1. Handle Events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_x, mouse_y = event.pos
            
            if game_state == "PLAYING":
                # End Session Button Logic
                if 600 <= mouse_x <= 780 and 520 <= mouse_y <= 580:
                    game_state = "GAME_OVER"
            
            elif game_state == "GAME_OVER":
                # Replay Button Logic
                if 250 <= mouse_x <= 390 and 420 <= mouse_y <= 480:
                    reset_game()
                # Quit Game Button Logic
                elif 410 <= mouse_x <= 550 and 420 <= mouse_y <= 480:
                    running = False

    # ----------------------------------------
    # STATE: PLAYING
    # ----------------------------------------
    if game_state == "PLAYING":
        # 2. Game Logic
        elapsed_time = int(time.time() - start_time)
        time_left = max(0, MAX_TIME - elapsed_time)
        
        # Check timer limit
        if time_left == 0:
            game_state = "GAME_OVER"

        target_min = target_center - (target_width / 2)
        target_max = target_center + (target_width / 2)
        
        # Check if current activation is within the target zone
        if target_min <= current_activation <= target_max:
            current_hold_time += dt
            if current_hold_time >= hold_time_required:
                # Level Up! Success!
                score += 100 * level
                level += 1
                success_message_timer = 2.0  # Show success checkmark for 2 seconds
                current_hold_time = 0.0
                generate_new_target()
        else:
            # Lose progress if they fall out of the zone
            current_hold_time = max(0.0, current_hold_time - dt * 2)

        if success_message_timer > 0:
            success_message_timer -= dt

        # 3. Drawing - PLAYING
        screen.fill(BG_COLOR)

        # Top Bar Info (Score, Level, Time)
        draw_text(screen, f"Score: {score}", font_medium, TEXT_COLOR, 20, 20)
        draw_text(screen, f"Level: {level}", font_medium, TEXT_COLOR, WIDTH // 2, 35, align="center")
        draw_text(screen, f"Time Left: {time_left}s", font_medium, TEXT_COLOR, WIDTH - 20, 20, align="right")

        # Instructions
        instruction = "Move the bar into the yellow zone and hold."
        draw_text(screen, instruction, font_small, TEXT_COLOR, WIDTH // 2, 90, align="center")

        # Muscle Activation Bar Background
        pygame.draw.rect(screen, BAR_BG_COLOR, (BAR_X, BAR_Y, BAR_W, BAR_H), border_radius=10)

        # Target Zone Marker
        target_y = BAR_Y + BAR_H - int((target_max) * BAR_H)
        target_h_pixels = int(target_width * BAR_H)
        pygame.draw.rect(screen, TARGET_COLOR, (BAR_X - 10, target_y, BAR_W + 20, target_h_pixels), border_radius=5)
        
        # Dynamic Fill Bar (Moves based on sensor input)
        fill_h = int(current_activation * BAR_H)
        fill_y = BAR_Y + BAR_H - fill_h
        # Change color to green if holding inside the target
        current_bar_color = SUCCESS_COLOR if current_hold_time > 0 else BAR_FILL_COLOR
        pygame.draw.rect(screen, current_bar_color, (BAR_X, fill_y, BAR_W, fill_h), border_radius=10)

        # Hold Progress Bar (Visual feedback on how long they've held it)
        if current_hold_time > 0:
            progress_ratio = current_hold_time / hold_time_required
            prog_w = int(BAR_W * progress_ratio)
            pygame.draw.rect(screen, SUCCESS_COLOR, (BAR_X, BAR_Y + BAR_H + 20, prog_w, 10))
            pygame.draw.rect(screen, TEXT_COLOR, (BAR_X, BAR_Y + BAR_H + 20, BAR_W, 10), 2)

        # Success Indicator (Green Checkmark substitute)
        if success_message_timer > 0:
            draw_text(screen, "Great! Next level", font_medium, TEXT_COLOR, WIDTH // 2, BAR_Y + BAR_H + 60, align="center")

        # End Session Button
        mouse_pos = pygame.mouse.get_pos()
        btn_color = BUTTON_HOVER if (600 <= mouse_pos[0] <= 780 and 520 <= mouse_pos[1] <= 580) else BUTTON_COLOR
        pygame.draw.rect(screen, btn_color, (600, 520, 180, 60), border_radius=8)
        draw_text(screen, "End Session", font_small, (255, 255, 255), 690, 550, align="center")


    # ----------------------------------------
    # STATE: GAME OVER (SCORE SUMMARY)
    # ----------------------------------------
    elif game_state == "GAME_OVER":
        screen.fill(BG_COLOR)
        
        # Summary Texts
        draw_text(screen, "Session Complete!", font_large, TEXT_COLOR, WIDTH // 2, 150, align="center")
        draw_text(screen, f"Final Score: {score}", font_medium, BAR_FILL_COLOR, WIDTH // 2, 250, align="center")
        draw_text(screen, f"Levels Conquered: {level - 1}", font_medium, SUCCESS_COLOR, WIDTH // 2, 310, align="center")
        
        mouse_pos = pygame.mouse.get_pos()

        # Replay Button
        replay_color = SUCCESS_COLOR if (250 <= mouse_pos[0] <= 390 and 420 <= mouse_pos[1] <= 480) else BAR_FILL_COLOR
        pygame.draw.rect(screen, replay_color, (250, 420, 140, 60), border_radius=8)
        draw_text(screen, "Replay", font_medium, (255, 255, 255), 320, 450, align="center")

        # Quit Button
        quit_color = BUTTON_HOVER if (410 <= mouse_pos[0] <= 550 and 420 <= mouse_pos[1] <= 480) else BUTTON_COLOR
        pygame.draw.rect(screen, quit_color, (410, 420, 140, 60), border_radius=8)
        draw_text(screen, "Quit", font_medium, (255, 255, 255), 480, 450, align="center")

    # 4. Update Display
    pygame.display.flip()

# --- CLEANUP ---
running = False
pygame.quit()
sys.exit()