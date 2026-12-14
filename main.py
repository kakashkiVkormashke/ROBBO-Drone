# Первый полёт: взлёт на 30 см, зависание 3 секунды, посадка.
import time
from connect import find_drones
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.positioning.motion_commander import MotionCommander


def main():
    drones = find_drones()
    if len(drones) != 1:
        print("Для теста должен быть включён ровно один коптер.")
        print("Найденные устройства:", drones)
        return

    print("Подключаемся:", drones[0])
    with SyncCrazyflie(drones[0], cf=Crazyflie(rw_cache="./cache")) as scf:
        scf.wait_for_params()
        cf = scf.cf

        # Проверяем наличие совместимого датчика оптического потока.
        flow = False
        for name in ("deck.bcFlow", "deck.bcFlow2"):
            try:
                if int(cf.param.get_value(name)) == 1:
                    flow = True
            except (KeyError, ValueError, TypeError):
                pass

        if not flow:
            print("Совместимый Flow deck не обнаружен. Взлёт отменён.")
            print("Для штатного ROBBO Tracker используйте RobboScratch.")
            return

        print("Поставьте заряженный коптер на ровный матовый пол.")
        print("Освободите пространство. Ctrl+C — запрос посадки.")
        while True:
            answer = input("Введите YES для взлёта или NO для отмены: ").strip().upper()
            if answer == "YES":
                break
            if answer == "NO":
                print("Взлёт отменён.")
                return
            print("Введите YES или NO английскими буквами.")

        # Новые версии прошивки требуют разрешения на запуск моторов.
        supervisor = getattr(cf, "supervisor", None)
        if supervisor is not None:
            supervisor.send_arming_request(True)
            time.sleep(1)

        try:
            print("Взлёт")
            with MotionCommander(scf, default_height=0.3):
                print("Зависание")
                time.sleep(3)
                print("Посадка")
        finally:
            if supervisor is not None:
                supervisor.send_arming_request(False)

    print("Тест завершён.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nТест прерван.")
    except Exception as error:
        print("Ошибка:", error)
        raise
