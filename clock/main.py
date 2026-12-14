from main_radio_class import *
from framebuf import FrameBuffer, RGB565
from ST7735 import TFT
import json
import time
import sys

keypad = {i: AppButton(i) for i in "123456789*0#"}
screen_buttons = [AppButton2() for i in range(6)]
shift = AppButton2()

months = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Aug",
    9: "Sep",
    10: "Oct",
    11: "Nov",
    12: "Dec"
}

def print_fb(text, y, fb, color = TFT.WHITE):
    fb.text(text, 64 - 4*len(text), y, color)

def pretty_time(tim):
    min = str(tim.min)
    if len(min) == 1:
        min = "0" + min

    sec = str(tim.sec)
    if len(sec) == 1:
        sec = "0" + sec
    
    new_time = f"{tim.hour}:{min}:{sec}"
    new_date = f"{months[tim.mon]} {tim.day}, {tim.year}"

    return [new_time, new_date]

def pretty_timer_text(text):
    return text[:2] + ":" + text[2:4] + ":" + text[4:]

def pretty_alarm_text(text):
    return text[:2] + ":" + text[2:]

def pretty_stopwatch(hours, mins, secs):
    hours = str(hours)
    mins = str(mins)
    secs = str(round(secs, 2))
    if len(hours) == 1: hours = '0' + hours
    if len(mins) == 1: mins = '0' + mins
    
    if '.' not in secs:
        if len(secs) == 1:
            secs = '0' + secs
        secs += ".00"
    else:
        if len(secs[:secs.find('.')]) == 1:
            secs = '0' + secs
        if len(secs[3:]) == 1: secs = secs[:3] + '0' + secs[3:]
    
    return hours + ':' + mins + ':' + secs

class Timer:
    def __init__(self, text):
        hours = int(text[:2])
        mins = int(text[2:4])
        secs = int(text[4:])
        self.length = (hours, mins, secs)
        self.sec_len = 3600 * hours + 60 * mins + secs
        self.run_start = None
        self.buzz_start = None
        self.elapsed = 0
        self.paused = False
        self.going = False
        
    def start(self):
        self.run_start = time.ticks_ms()
        self.going = True

    def left(self):
        if self.run_start is not None:
            secs_elapsed = time.ticks_diff(time.ticks_ms(), self.run_start) / 1000
            secs_elapsed += self.elapsed
            secs_left = self.sec_len - secs_elapsed

            hours = int(secs_left // 3600)
            secs_left = secs_left % 3600

            mins = int(secs_left // 60)
            secs = int(secs_left % 60)

            return (hours, mins, secs)

        secs_left = self.sec_len - self.elapsed
        
        hours = int(secs_left // 3600)
        secs_left = secs_left % 3600

        mins = int(secs_left // 60)
        secs = int(secs_left % 60)

        return (hours, mins, secs)

    def done(self):
        if self.run_start is not None:
            secs_elapsed = time.ticks_diff(time.ticks_ms(), self.run_start) / 1000
            secs_elapsed += self.elapsed
            secs_left = self.sec_len - secs_elapsed
            
            if secs_left <= 0:
                self.buzz_start = time.ticks_ms()
                self.run_start = None
                self.going = False
                
                return True

            return False

    def buzz(self):
        if self.buzz_start is not None:
            elapsed = time.ticks_diff(time.ticks_ms(), self.buzz_start) / 1000

            if round(elapsed) % 2 == 0:
                return False
            
            return True

        return False

    def reset(self):
        self.run_start = None
        self.buzz_start = None
        self.elapsed = 0
        self.paused = False
        self.going = False
    
    def pause(self):
        self.paused = True
        self.elapsed += round(time.ticks_diff(time.ticks_ms(), self.run_start) / 1000)
        self.run_start = None
    
    def unpause(self):
        self.paused = False
        self.run_start = time.ticks_ms()
    
    @property
    def buzzing(self):
        if self.buzz_start is not None:
            return True
        
        else:
            return False

def organize_timers(timers):
    organized = []

    for index, value in enumerate(timers):
        y = 30 * index + 30
        
        if value.buzzing:
            colour = color(255, 0, 0)
        else:
            colour = TFT.WHITE
        
        organized.append([f"Timer {str(index + 1)}", y, colour])
        
        lefts = [str(i) for i in value.left()]
        
        for index1, value1 in enumerate(lefts):
            if len(value1) == 1:
                lefts[index1] = "0" + value1
        
        organized.append([":".join(lefts), y + 10, colour])

    y = 30 * len(timers) + 30

    return [organized, y]

def organize_alarms(alarms):
    organized = []

    for index, value in enumerate(alarms):
        y = 30 * index + 30
        
        
        if value.buzzing:
            colour = color(255, 0, 0)
        elif value.enabled:
            colour = TFT.WHITE
        else:
            colour = TFT.GRAY
            
        organized.append([f"Alarm {str(index + 1)}", y, colour])
        
        rings = [str(i) for i in value.ring]
        
        for index1, value1 in enumerate(rings):
            if len(value1) == 1:
                rings[index1] = "0" + value1
        
        organized.append([":".join(rings), y + 10, colour])

    y = 30 * len(alarms) + 30

    return [organized, y]



def translate_button(button):
    translate = [0, 1, None, 2, 3, None]
    
    return translate[button]

class Alarm:
    def __init__(self, text):
        hour = int(text[:2])
        minute = int(text[2:])
        self.ring = (hour, minute)
        self.enabled = False
        self.cooldown = None
        self.buzz_start = None
    
    def enable(self):
        self.enabled = True
    
    def disable(self):
        self.enabled = False
    
    def stop_buzz(self):
        self.buzz_start = None
    
    def done(self, tim):
        if self.ring == (tim.hour, tim.min) and self.enabled and self.cooldown is None:
            self.buzz_start = time.ticks_ms()
            self.cooldown = time.ticks_ms()
        
        if self.cooldown is not None:
            elapsed = time.ticks_diff(time.ticks_ms(), self.cooldown) / 1000
            if elapsed > 120:
                self.cooldown = None
            
    
    def buzz(self):
        if self.buzz_start is not None:
            elapsed = time.ticks_diff(time.ticks_ms(), self.buzz_start) / 1000

            if round(elapsed) % 2 == 0:
                return False
            
            return True

        return False
    
    @property
    def buzzing(self):
        if self.buzz_start is not None:
            return True
        
        else:
            return False

class Stopwatch:
    def __init__(self):
        self.start_time = None
        self.elapsed = 0
        self.paused = True
    
    def pause(self):
        elapsed = round(time.ticks_diff(time.ticks_ms(), self.start_time) / 1000, 2)
        self.elapsed += elapsed
        self.start_time = None
        self.paused = True
    
    def unpause(self):
        self.start_time = time.ticks_ms()
        self.paused = False
    
    def reset(self):
        self.start_time = None
        self.elapsed = 0
        self.paused = True
    
    def amount(self):
        if self.paused:
            elapsed = 0
        
        else:
            elapsed = round(time.ticks_diff(time.ticks_ms(), self.start_time) / 1000, 2)
            
        elapsed = elapsed + self.elapsed
        hours = int(elapsed // 3600)
        elapsed = elapsed % 3600

        mins = int(elapsed // 60)
        secs = elapsed % 60

        return (hours, mins, secs)

        
        
            
option = None
selected_timer = None
selected_alarm = None
alarms = []
timers = []
timer_text = "000000"
alarm_text = "0000"
stopwatch = Stopwatch()

class Clock:
    name = "clock"
    icon = FrameBuffer(bytearray(30*30*2), 30, 30, RGB565)
    icon.rect(0, 0, 30, 30, color(255, 255, 2555))
    icon.fill_rect(1, 1, 28, 28, color(255, 255, 0))
    
    def begin():
        pass
    
    def notif(messages, tim):
        notifs = []
        return notifs
    
    def main(buttons, fb, tim):
        global option
        global timer_text
        global selected_timer
        global selected_alarm
        global alarm_text
        
        [i.update(buttons.pressed_keys) for i in keypad.values()]
        pk = [key for key, value in keypad.items() if value.pressed]
        shift.update(not buttons.shift.value())
        [screen_buttons[i].update(not buttons.screen_buttons[i].value()) for i in range(6)]
        pb = [index for index, value in enumerate(screen_buttons) if value.pressed]
        messages = []
        buzz = (0, 2000)
        
        pressed = []
        for key, value in keypad.items():
            if value.pressed:
                pressed.append(key)

        fb.fill(TFT.BLACK)
        print_fb("Clock", 10, fb)
        
        [i.done() for i in timers]
        [i.done(tim) for i in alarms]
        
        if any([i.buzz() for i in timers + alarms]):
            buzz = (65535, 2000)

        if option is None:
            if keypad["1"].pressed:
                option = "timer"
    
            elif keypad["2"].pressed:
                option = "alarm"
            
            elif keypad["3"].pressed:
                option = "stopwatch"
            
            new_time, new_date = pretty_time(tim)
            print_fb(new_time, 30, fb)
            print_fb(new_date, 40, fb)

            print_fb("1: Timer", 60, fb)
            
            print_fb("2: Alarm", 80, fb)

            print_fb("3: Stopwatch", 100, fb)
            
            print_fb("Shift: Home", 120, fb)
            
            selected_timer = None
            selected_alarm = None

        elif option == "timer":
            if selected_timer is None:
                if pk:
                    if len(timers) < 4:
                        if "#" in pk:
                            timers.append(Timer(timer_text))
                            timer_text = "000000"
        
                        elif "*" in pk:
                            timer_text = "0" + timer_text[:5]
        
                        else:
                            timer_text = timer_text[1:] + pk[0]
                
                if pb:
                    try:
                        selected_timer = timers[translate_button(pb[0])]
                    
                    except Exception as e:
                        sys.print_exception(e)
                
                if shift.pressed:
                    option = None
            
            else:
                index = timers.index(selected_timer)
                start = [30, 30 * index + 28]
                width = 68
                height = 24
                fb.rect(start[0], start[1], width, height, TFT.WHITE)
                
                if pb:
                    button = pb[0]
                    if button == 0:
                        if selected_timer.going:
                            if selected_timer.paused:
                                selected_timer.unpause()
                            else:
                                selected_timer.pause()
                        else:
                            selected_timer.start()
                    
                    elif button == 1:
                        selected_timer.reset()
                    
                    elif button == 2:
                        timers.remove(selected_timer)
                        selected_timer = None
                
                if shift.pressed:
                    selected_timer = None

            organized, y = organize_timers(timers)

            for chars, y_cord, colour in organized:
                print_fb(chars, y_cord, fb, colour)

            if len(timers) < 4:
                print_fb("New timer:", y, fb)
                print_fb(pretty_timer_text(timer_text), y + 10, fb)
        
        elif option == "alarm":
            if selected_alarm is None:
                if pk:
                    if len(alarms) < 4:
                        if "#" in pk:
                            alarms.append(Alarm(alarm_text))
                            alarm_text = "0000"
        
                        elif "*" in pk:
                            alarm_text = "0" + alarm_text[:3]
        
                        else:
                            alarm_text = alarm_text[1:] + pk[0]
                
                if pb:
                    try:
                        selected_alarm = alarms[translate_button(pb[0])]
                    
                    except Exception as e:
                        sys.print_exception(e)
                
                if shift.pressed:
                    option = None
            
            else:
                index = alarms.index(selected_alarm)
                start = [30, 30 * index + 28]
                width = 68
                height = 24
                fb.rect(start[0], start[1], width, height, TFT.WHITE)
                
                if pb:
                    button = pb[0]
                    if button == 0:
                        if selected_alarm.enabled:
                            selected_alarm.disable()
                        else:
                            selected_alarm.enable()
                    
                    elif button == 1:
                        selected_alarm.stop_buzz()
                    
                    elif button == 2:
                        alarms.remove(selected_alarm)
                        selected_alarm = None
                
                if shift.pressed:
                    selected_alarm = None

            organized, y = organize_alarms(alarms)

            for chars, y_cord, colour in organized:
                print_fb(chars, y_cord, fb, colour)

            if len(alarms) < 4:
                print_fb("New alarm:", y, fb)
                print_fb(pretty_alarm_text(alarm_text), y + 10, fb)
        
        elif option == "stopwatch":
            if shift.pressed:
                option = None
            if pb:
                button = pb[0]
                if button == 0:
                    if stopwatch.paused:
                        stopwatch.unpause()
                    else:
                        stopwatch.pause()
                
                elif button == 1:
                    stopwatch.reset()
            
            print_fb("Stopwatch:", 30, fb)
            print_fb(pretty_stopwatch(*stopwatch.amount()), 40, fb)
        
        return AppReturn(fb, messages, buzz)
    
    def end():
        pass

def get_class():
    return Clock




