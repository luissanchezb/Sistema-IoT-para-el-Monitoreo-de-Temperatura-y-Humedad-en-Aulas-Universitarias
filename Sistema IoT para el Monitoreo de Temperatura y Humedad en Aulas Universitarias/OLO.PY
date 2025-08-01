def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("🔌 Conectando a WiFi...")
        wlan.connect("CNT_FRANKSL", "MARTHITA08X")
        timeout = 10  # segundos
        while not wlan.isconnected() and timeout > 0:
            time.sleep(1)
            timeout -= 1
    if wlan.isconnected():
        print("✅ Conectado a WiFi:", wlan.ifconfig())
    else:
        print("❌ No se pudo conectar a WiFi")
