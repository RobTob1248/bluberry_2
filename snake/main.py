from main_radio_class import *
from framebuf import FrameBuffer, RGB565
import json
import sys
import random
from ST7735 import TFT
import time

sys.path.append("/apps/")
import snake_icons as icons

playing = False
apple = [5, 4]
snake = [[0, 4], [1, 4], [2, 4]]
start_time = None
current_dir = [1, 0]
directions = {"2": [0, -1], "4": [-1, 0], "5": [0, 1], "6": [1, 0], "8": [0, 1]}
score = 0

INTERVAL = .5

def rand_cord():
    while True:
        cord = [random.randint(0, 7), random.randint(0, 7)]
        if cord not in snake:
            break
    
    return cord

def eat(new_pos):
    global apple
    
    snake.append(new_pos)
    apple = rand_cord()

def move(new_pos):
    snake.append(new_pos)
    snake.pop(0)

def head_dir():
    dist = [snake[-1][0] - snake[-2][0], snake[-1][1] - snake[-2][1]]
    
    if dist == [0, -1]: return icons.head_from_down
    if dist == [-1, 0]: return icons.head_from_right
    if dist == [0, 1]: return icons.head_from_up
    if dist == [1, 0]: return icons.head_from_left

def show(fb):
    for x in range(8):
        for y in range(8):
            if (x + y) % 2 == 0:
                colour = color(100, 255, 100)
            else:
                colour = color(0, 255, 0)
            
            fb.fill_rect(x*16, y*16 + 20, 16, 16, colour)
    
    fb.blit(icons.apple(*apple), apple[0]*16, apple[1]*16 + 20)
    
    for i in snake[:-1]:
        fb.blit(icons.body, i[0]*16, i[1]*16 + 20)
    
    fb.blit(head_dir(), snake[-1][0]*16, snake[-1][1]*16 + 20)

def check_eat():
    if apple in snake:
        return True
    
    return False

def check_hit():
    for i in snake:
        if snake.count(i) > 1:
            return True
    
        if not (0 <= i[0] < 8 and 0 <= i[1] < 8):
            return True
    
    return False

def print_fb(text, y, fb, color = TFT.WHITE):
    fb.text(text, 64 - 4*len(text), y, color)

class Snake:
    name = "snake"
    icon = FrameBuffer(bytearray(30*30*2), 30, 30, RGB565)
    #icon.fill_rect(0, 0, 30, 30, TFT.WHITE)
    icon.fill(TFT.BLACK)
    icon.blit(icons.head_from_up, 7, 7)
    
    def begin():
        global playing
        global apple
        global snake
        global start_time
        global current_dir
        
        playing = False
        apple = [5, 4]
        snake = [[0, 4], [1, 4], [2, 4]]
        start_time = None
        current_dir = [1, 0]
    
    def notif(messages, time):
        return []
    
    @classmethod
    def main(cls, buttons, fb, tim):
        global playing
        global apple
        global snake
        global start_time
        global current_dir
        global score
        
        pk = buttons.pressed_keys
        fb.fill(TFT.BLACK)
        
        if not playing:
            cls.begin()
            if "#" in pk:
                playing = True
                start_time = time.ticks_ms()
                score = 0
        else:
            pk = [i for i in pk if i in "24568"]
            if pk:
                new_dir = directions[pk[0]]
                if new_dir[0] != -current_dir[0] and new_dir[1] != -current_dir[1]:
                    current_dir = new_dir
                    start_time = time.ticks_ms()
                
    #                 if check_hit():
    #                     playing = False
    #                     cls.begin()
    #                     print_fb(f"Score: {score}", 11, fb)
    #                     show(fb)
    #                     return AppReturn(fb, [], (0, 200))
                    
                    if check_eat():
                        eat([x + y for x, y in zip(snake[-1], current_dir)])
                        score += 1
                    
                    else:
                        move([x + y for x, y in zip(snake[-1], current_dir)])
                    
                    if check_hit():
                        playing = False
                        cls.begin()
                        print_fb(f"Score: {score}", 11, fb)
                        show(fb)
                        return AppReturn(fb, [], (0, 200))
                
            
            if time.ticks_diff(time.ticks_ms(), start_time) / 1000 >= INTERVAL:
                start_time = time.ticks_ms()
                
#                 if check_hit():
#                     playing = False
#                     cls.begin()
#                     print_fb(f"Score: {score}", 11, fb)
#                     show(fb)
#                     return AppReturn(fb, [], (0, 200))
                
                if check_eat():
                    eat([x + y for x, y in zip(snake[-1], current_dir)])
                    score += 1
                
                else:
                    move([x + y for x, y in zip(snake[-1], current_dir)])
                
                if check_hit():
                    playing = False
                    cls.begin()
                    print_fb(f"Score: {score}", 11, fb)
                    show(fb)
                    return AppReturn(fb, [], (0, 200))
        
        print_fb(f"Score: {score}", 11, fb)
        show(fb)
        return AppReturn(fb, [], (0, 200))
    
    def end():
        pass


def get_class():
    return Snake

