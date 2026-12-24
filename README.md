# xmrig-guard

Control térmico para XMRig en Linux. Un ejecutable en Python 3.9+ sin dependencias externas. Lee la temperatura más alta entre los sensores de CPU cada dos segundos y controla la instancia local mediante la [API de XMRig](https://xmrig.com/docs/miner/api).

| Condición predeterminada | Acción |
| --- | --- |
| 75 °C o más | Pausa la instancia completa, incluidas las GPU si están activas. |
| Entre 65 y 75 °C | Mantiene el estado y reinicia el tiempo de enfriamiento. |
| 65 °C o menos durante 30 segundos | Reanuda si el controlador confirmó su propia pausa. |
| Falta un sensor seleccionado o su valor es inválido | Intenta pausar y espera lecturas válidas. |

Los umbrales son ejemplos. Ajustalos a tu CPU y refrigeración. Si la API falla, el controlador registra el error y reintenta, pero **no puede detener la minería**. Mantené activas las protecciones térmicas del equipo.

## Probar los sensores

```sh
./xmrig-guard --check
```

Este comando funciona sin XMRig. Busca dispositivos Linux hwmon con controladores coretemp, k10temp, k8temp, zenpower o cpu_thermal/cpu-thermal. Para elegir entradas manualmente, repetí `--sensor` con archivos en milésimas de grado Celsius. Verificá las etiquetas y rutas después de reiniciar el equipo.

```sh
./xmrig-guard --check --sensor /sys/class/thermal/thermal_zone0/temp
```

## Conectar XMRig

Generá un token privado con `python3 -c 'import secrets; print(secrets.token_hex(32))'`. En el config.json de XMRig, actualizá el bloque [http](https://xmrig.com/docs/miner/config/http) y reemplazá el texto de ejemplo por ese token. Conservá las demás opciones y reiniciá XMRig. El acceso de escritura permite modificar el minero. Usá exclusivamente la interfaz local y protegé los archivos con el token.

```json
{
  "http": {
    "enabled": true,
    "host": "127.0.0.1",
    "port": 18088,
    "access-token": "REEMPLAZAR",
    "restricted": false
  }
}
```

Para ejecutar en primer plano con Bash, ingresá el mismo token cuando se solicite.

```bash
read -rsp 'Token de XMRig: ' XMRIG_TOKEN
export XMRIG_TOKEN
./xmrig-guard --high 75 --low 65 --cooldown 30 --interval 2 --port 18088
```

Usá Ctrl+C para salir. El controlador consulta `GET /2/summary` y envía `pause` o `resume` a `POST /json_rpc`. Al salir deja el minero en su estado actual. Si el controlador se reinicia con el minero pausado, hay que reanudarlo manualmente cuando esté frío. XMRig solo informa un indicador de pausa. Una segunda pausa manual durante una pausa térmica no se distingue de la primera. Para mantener la pausa, detené el controlador antes de pausar manualmente. Evitá combinarlo con otros controles automáticos de pausa.

## Servicio systemd opcional

```sh
sudo install -m 755 xmrig-guard /usr/local/bin/
sudo install -m 644 xmrig-guard.service /etc/systemd/system/
sudo touch /etc/xmrig-guard.env
sudo chmod 600 /etc/xmrig-guard.env
sudoedit /etc/xmrig-guard.env
```

Guardá una línea `XMRIG_TOKEN=tu_token_real`. Para cambiar los umbrales, editá ExecStart en la unidad instalada antes de iniciarla.

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now xmrig-guard
journalctl -u xmrig-guard -f
```

Para desactivar el servicio, ejecutá `sudo systemctl disable --now xmrig-guard`.

## Desarrollo

Ejecutá `python3 -m unittest -v` para probar la lógica térmica, la lectura de hwmon y el protocolo con respuestas HTTP simuladas. Las pruebas no requieren un minero en ejecución.
