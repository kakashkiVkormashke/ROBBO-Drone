# Управление РОББО Коптер с клавиатуры (Windows).
import ctypes
import math
import time
import tkinter as tk

from connect import find_drones
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.positioning.motion_commander import MotionCommander

SPEED = 0.18
TURN = 45
HEIGHT = 0.30
MAX_TIME = 45
RADIUS = 0.25
CIRCLE_SPEED = 0.15
CIRCLE_TIME = 2 * math.pi * RADIUS / CIRCLE_SPEED

# Физические клавиши Windows: работают независимо от раскладки.
VK = {key: ord(key) for key in "WASDQERFT1234"}
VK.update({"space": 0x20, "escape": 0x1B,
           "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27})
MANUAL = set("WASDQERF") | {"up", "down", "left", "right"}


def keys_down():
    return {key for key, vk in VK.items()
            if ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000}


def has_flow(cf):
    for name in ("deck.bcFlow", "deck.bcFlow2"):
        try:
            if int(cf.param.get_value(name)) == 1:
                return True
        except (KeyError, ValueError, TypeError):
            pass
    return False


def control(scf):
    root = tk.Tk()
    root.title("ROBBO Drone — управление")
    root.geometry("590x390")
    root.configure(bg="#18212b")
    root.resizable(False, False)
    state = tk.StringVar(value="На земле. Нажмите T для взлёта")
    tk.Label(root, text="ROBBO DRONE", font=("Arial", 23, "bold"),
             fg="#72e4a4", bg="#18212b").pack(pady=12)
    tk.Label(root, textvariable=state, font=("Arial", 14),
             fg="white", bg="#18212b").pack(pady=8)
    tk.Label(root, text="T — взлёт     ESC — посадка\n"
             "WASD / стрелки — движение\n"
             "Q / E — поворот     R / F — высота\n"
             "Пробел — зависание и отмена трюка\n\n"
             "1 — квадрат      2 — разворот 360°\n"
             "3 — восьмёрка   4 — круг\n\n"
             "При потере фокуса — посадка. Полёт до 45 сек.",
             justify="center", font=("Arial", 13),
             fg="#dce8f4", bg="#18212b").pack(pady=8)

    closing = False

    def close():
        nonlocal closing
        closing = True

    root.protocol("WM_DELETE_WINDOW", close)
    root.bind("<Button-1>", lambda event: root.focus_set())
    root.update()
    root.focus_force()

    mc = MotionCommander(scf, default_height=HEIGHT)
    supervisor = getattr(scf.cf, "supervisor", None)
    flying = False
    armed = False
    previous = keys_down()
    height = HEIGHT
    queue = []
    step_until = 0
    auto_active = False
    start = 0
    last = time.monotonic()
    command = None
    blocked = False

    # Каждый элемент фигуры: длительность и неблокирующая команда.
    def linear(x, y, z=0):
        return lambda: mc.start_linear_motion(x, y, z)

    figures = {
        "1": [(2, linear(SPEED, 0)), (2, linear(0, SPEED)),
              (2, linear(-SPEED, 0)), (2, linear(0, -SPEED))],
        "2": [(360 / TURN, lambda: mc.start_turn_left(TURN))],
        "3": [(CIRCLE_TIME, lambda: mc.start_circle_left(RADIUS, CIRCLE_SPEED)),
              (CIRCLE_TIME, lambda: mc.start_circle_right(RADIUS, CIRCLE_SPEED))],
        "4": [(CIRCLE_TIME, lambda: mc.start_circle_left(RADIUS, CIRCLE_SPEED))]
    }

    try:
        while not closing:
            root.update()
            now = time.monotonic()
            dt = min(now - last, 0.15)
            last = now
            focused = root.focus_displayof() is not None
            held = keys_down()
            pressed = held - previous
            previous = held

            if closing or "escape" in pressed:
                break

            if not flying:
                if focused and "T" in pressed:
                    state.set("Взлёт...")
                    root.update()
                    if closing or root.focus_displayof() is None:
                        break
                    if supervisor is not None:
                        supervisor.send_arming_request(True)
                        armed = True
                        time.sleep(1)
                    # Помечаем попытку взлёта заранее для finally.
                    flying = True
                    mc.take_off()
                    start = time.monotonic()
                    last = start
                    state.set("В воздухе. WASD / 1–4")
                    previous = keys_down()
                time.sleep(0.03)
                continue

            if not focused or now - start >= MAX_TIME:
                break

            if "space" in held:
                queue.clear()
                auto_active = False
                mc.stop()
                command = None
                blocked = True
                state.set("Зависание")
                time.sleep(0.03)
                continue

            # После пробела отпустите все клавиши движения.
            if blocked:
                if held & MANUAL:
                    time.sleep(0.03)
                    continue
                blocked = False

            # Ручная команда отменяет любую фигуру.
            if held & MANUAL and auto_active:
                queue.clear()
                auto_active = False
                mc.stop()
                command = None

            for key in "1234":
                if key in pressed and not held & MANUAL:
                    mc.stop()
                    queue = list(figures[key])
                    step_until = now
                    auto_active = True
                    command = None
                    state.set("Фигура " + key + " — пробел для отмены")
                    break

            if auto_active:
                if now >= step_until:
                    if queue:
                        duration, action = queue.pop(0)
                        action()
                        step_until = now + duration
                    else:
                        mc.stop()
                        auto_active = False
                        state.set("Фигура завершена. Зависание")
                time.sleep(0.03)
                continue

            x = SPEED * (int("W" in held or "up" in held)
                         - int("S" in held or "down" in held))
            y = SPEED * (int("A" in held or "left" in held)
                         - int("D" in held or "right" in held))
            if x and y:
                x /= math.sqrt(2)
                y /= math.sqrt(2)
            z = 0.12 * (int("R" in held) - int("F" in held))
            # Ограничение командной высоты, не измерение фактической высоты.
            if (z > 0 and height >= 0.6) or (z < 0 and height <= 0.25):
                z = 0
            height += z * dt
            turn = TURN * (int("Q" in held) - int("E" in held))
            new_command = (x, y, z, turn)
            if new_command != command:
                if not any(new_command):
                    mc.stop()
                    state.set("Зависание")
                elif turn and not (x or y or z):
                    if turn > 0:
                        mc.start_turn_left(turn)
                    else:
                        mc.start_turn_right(-turn)
                    state.set("Поворот")
                else:
                    # Для простоты поворот выполняется отдельно от движения.
                    mc.start_linear_motion(x, y, z)
                    state.set("Ручное управление")
                command = new_command
            time.sleep(0.03)
    finally:
        try:
            if flying:
                print("Посадка...")
                mc.land()
        finally:
            try:
                if armed:
                    supervisor.send_arming_request(False)
            finally:
                root.destroy()


def main():
    drones = find_drones()
    if len(drones) != 1:
        print("Включите ровно один коптер. Найдено:", drones)
        return
    print("Подключаемся:", drones[0])
    with SyncCrazyflie(drones[0], cf=Crazyflie(rw_cache="./cache")) as scf:
        scf.wait_for_params()
        if not has_flow(scf.cf):
            print("Flow deck не обнаружен. Полёт отменён.")
            return
        print("Освободите помещение, поставьте коптер на ровный пол.")
        control(scf)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Программа остановлена.")
    except Exception as error:
        print("Ошибка:", error)
        raise
