# Incidentes del servidor Zabbix (2026)

Dos incidentes reales durante la cursada. En los dos, la carga que tiró abajo el sistema la generó la propia práctica de los alumnos, y en los dos la detección funcionó pero nadie se enteró a tiempo.

---

## 1. Configuration cache lleno: 4 días caído (31/08 al 04/09)

### Qué pasó
En la práctica del 31/08, unos 30 alumnos crearon hosts, templates y reglas de LLD sobre el servidor compartido. A las 21:26 se disparó el trigger *"More than 75% used in the configuration cache"* (severidad Average). Nadie lo vio. Poco después el cache llegó al 100%: 28,6 MB en 310.445 chunks, 0 libres.

### Cómo falló
1. El proceso *configuration syncer* empezó a morir con `__zbx_shmem_realloc(): out of memory`.
2. Zabbix baja **todo** el server si muere uno de sus procesos hijos (*"One child process died… Exiting"*).
3. systemd lo relanzaba cada 10 segundos, y así entró en un **loop de crash y restart durante 4 días**.
4. El único síntoma visible era el banner "Zabbix server is not running" en el frontend.

### Causa raíz
`CacheSize` nunca se había configurado: la línea estaba comentada (`# CacheSize=32M`), así que regía el valor por defecto de 32 MB, pensado para instalaciones chicas.

### Arreglo (04/09, 22:56)
`CacheSize=256M` en `/etc/zabbix/zabbix_server.conf`, con backup previo, y restart. El server arrancó limpio y volvió a recolectar. **Se perdieron los datos del 31/08 al 04/09.**

### Agravante, por diseño del lab
En la Actividad 2, cada alumno crea su host `Alumno_XX-Server` apuntando **al propio servidor Zabbix**, porque era la única máquina disponible para monitorear. Con ~35 alumnos, el servidor se consultaba a sí mismo ~35 veces en paralelo (281 items de "Load average" en unos 90 hosts, todos con los mismos valores), y cada copia del template sumaba items al configuration cache. El monitoreo generaba la carga que después tenía que monitorear. No fue un error de los alumnos: es un costo del diseño que hay que dimensionar, o evitar dándole a cada alumno un objetivo propio.

### Lecciones
- **Hubo indicador temprano y se ignoró:** el trigger del 75% avisó antes de la caída.
- **Falla en cascada por diseño:** un solo proceso que muere baja todo el server.
- **Monitorear al monitor:** si el que se cae es el sistema de monitoreo, ¿quién avisa? El trigger quedó congelado en PROBLEM, porque sin server no llegan datos nuevos.
- **El loop de systemd tapaba la falla:** el servicio parecía estar "levantando".

---

## 2. Disco lleno: dos problemas a la vez (20/09)

### Síntoma
`/var` al 100% y `/srv` al 96%. Parecían un solo problema, pero eran dos distintos.

### Problema A: `/var` lleno por un log que nadie veía
- `/var/log/zabbix` ocupaba 1,8 GB de los 2,5 GB de la partición.
- **Causa raíz:** `LogFileSize=0` hace que Zabbix abra el log una sola vez y delegue la rotación a logrotate. Pero el logrotate de Debian rota con `create`, sin `postrotate` ni `copytruncate`, así que Zabbix **nunca reabrió el archivo**.
- Resultado: `zabbix_server.log` quedó en **0 bytes** mientras el server escribía 1,8 GB en `zabbix_server.log.1`, más un **inodo fantasma** de 153 MB (`.log.1 (deleted)`, visible con `lsof +L1`). Durante una semana, mirar el log mostraba un archivo vacío: parecía que no había errores.
- **Qué llenaba el log:** los hosts Proxmox de los alumnos (máquinas de casa, apagadas o inaccesibles desde la facultad). Ese template usa items **HTTP agent**, que no tienen la lógica de "host no disponible": cada item reintenta por su cuenta, con timeout de 3 segundos, para siempre. Eran unas 100.000 líneas por hora.
- **Arreglo:** `LogFileSize=10` (Zabbix rota solo, con un tope de unos 20 MB), limpieza de logs viejos, `journalctl --vacuum-size=50M`, `apt-get clean`, y un restart de `zabbix-server` para liberar el inodo fantasma. `/var` quedó al 10%.

### Problema B: `/srv` lleno por la base
- 27 GB de 30 en `/srv/mysql/zabbix`, casi todo en `history` (12 GB) y `history_uint` (10,5 GB).
- **Crecimiento lineal de ~3% por día** desde el 26/08. No había nada misterioso: ~27 hosts Proxmox × ~660 items a 1 minuto dan ~17.800 items, unos 300 valores por segundo, **~1 GB por día**. La cuenta se podía hacer el primer día.
- El housekeeping estaba en los valores de cada template (31 días de history, 365 de trends), sin override global.
- `OPTIMIZE TABLE` quedó descartado, porque necesita tanto espacio libre como lo que ocupa la tabla. Con `innodb_file_per_table=ON`, un `TRUNCATE` de las tablas `history*` devuelve el disco al instante:

```bash
sudo systemctl stop zabbix-server
sudo mysql zabbix -e "TRUNCATE TABLE history; TRUNCATE TABLE history_uint;
                      TRUNCATE TABLE history_str; TRUNCATE TABLE history_text;"
sudo systemctl start zabbix-server
```

Antes de truncar, decidí si querés conservar los `trends`: ocupan poco y sirven para un ejercicio de capacity planning.

### Detalles que costó descubrir
- En Zabbix 7.0, el estado de los items vive en la tabla `item_rtdata`, no en `items`.
- La columna "Latest data" del listado de hosts muestra la **cantidad** de items, no si hay datos frescos.
- La columna **Availability queda vacía** para hosts con items HTTP agent: la disponibilidad depende del transporte (el agente pasivo), no del host.
- Apagar los hosts muertos baja el ruido en el log, pero **casi no frena el crecimiento de `/srv`**, porque los items unsupported no escriben historial. Para frenar la base sirve subir los intervalos o filtrar la LLD. Son dos remedios para dos enfermedades distintas.

### Lecciones
- **Un sistema sin retención no tiene capacidad, tiene fecha de vencimiento.**
- **El monitor puede parecer sano mientras escribe en un archivo que ya no existe.**
- **La cuenta de capacidad (hosts × items ÷ intervalo) se hace antes de abrir el aula.**
- Otra vez, el trigger de `/srv` cruzó el 80% y el 90% días antes, y no avisó a nadie.
