# Поиск квадрокоптера без запуска двигателей.
import cflib.crtp


def find_drones():
    cflib.crtp.init_drivers()
    return [uri for uri, _ in cflib.crtp.scan_interfaces()
            if uri.startswith("radio://")]


if __name__ == "__main__":
    drones = find_drones()
    if not drones:
        print("Коптер не найден. Проверьте питание и USB-драйвер.")
    for uri in drones:
        print("Найден:", uri)
