## xmrig-guard v0.1.0

Primera versión para Linux con Python 3.9 o posterior. Incluye detección de sensores hwmon, pausa térmica, reanudación tras enfriamiento sostenido y servicio systemd opcional.

Descargá el archivo y SHA256SUMS en la misma carpeta. Ejecutá:

```sh
sha256sum -c SHA256SUMS
tar -xzf xmrig-guard-v0.1.0.tar.gz
cd xmrig-guard-v0.1.0
./xmrig-guard --check
```

Seguí el README para conectar la API local. Se comprobó la lectura de sensores reales y se probaron los comandos con respuestas HTTP simuladas. Falta validar el ciclo completo con un minero activo.
